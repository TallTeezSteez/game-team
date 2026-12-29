using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Net.Security;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Threading.Tasks;

/// A credential for this Windows user. The public launcher ID and server/lobby codes never unlock downloads.
static class GameAccess
{
    static readonly string Site = Environment.GetEnvironmentVariable("LAUNCHER_LIBRARY") ?? Brand.Service + "/library/"; // the other one is only for checks
    static readonly HttpClient Client = new HttpClient(new HttpClientHandler { AllowAutoRedirect = false })
        { Timeout = TimeSpan.FromSeconds(25) };
    static readonly Lazy<string> Device = new Lazy<string>(Load);
    static string Load()
    {
        Directory.CreateDirectory(Library.Root);
#if LAUNCHER_INVITE
        string path = Path.Combine(Library.Root, "invited-device.dat");
#else
        string path = Path.Combine(Library.Root, "library.dat");
#endif
        if (!File.Exists(path))
        {
            byte[] random = new byte[32];
            using (var rng = RandomNumberGenerator.Create()) rng.GetBytes(random);
            var bytes = ProtectedData.Protect(random, null, DataProtectionScope.CurrentUser);
            using (var output = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                output.Write(bytes, 0, bytes.Length);
        }
        byte[] token = ProtectedData.Unprotect(File.ReadAllBytes(path), null, DataProtectionScope.CurrentUser);
        if (token.Length != 32) throw new InvalidDataException("The library sign-in could not be read.");
        return BitConverter.ToString(token).Replace("-", "").ToLowerInvariant();
    }

    internal sealed class Pass
    {
        public string id, label, status, person, game, fingerprint;
        public int officialMask, testMask, officialLimit, testLimit;
        public bool paid, itch;
        public bool official, test;
    }
    /// What the server says about the games that are sold on itch.io. status: "" nobody signed in, linked, denied, unavailable, and after a sign-in also missing, move, different.
    /// linked: this PC is signed in, as far as the server knows
    internal sealed class Shop
    {
        public string client = "", status = "", token = "";
        public bool linked;
        public Dictionary<string, string> pages = new Dictionary<string, string>(); // game, and its page there
        public List<string> buy = new List<string>();
    }
    internal sealed class Reply
    {
        public bool play, sandbox;
        public string code, url, ticket, game;
        public bool official, test;
        public List<Pass> people, players;
        public bool registered;
        public Dictionary<string, Dictionary<string, int>> supported; // game, then official or test: the ways to play that version has
        public List<Library.Entry> games, tests;
        public List<string> buy, paid;
        public Shop itch; // null when no game is sold there
        public Dictionary<string, Library.Cost> prices; // what each Official game costs today
    }

    internal static void Identify(Action<string, string> set, Library.Keys owner)
    {
        if (owner != null)
        {
            string key = string.IsNullOrEmpty(owner.libraryKey) ? owner.key : owner.libraryKey;
            if (string.IsNullOrEmpty(key)) throw new IOException("Missing library owner credential.");
            set(Brand.Header("Owner"), key);
        }
        else set("Authorization", "Bearer " + Device.Value);
    }

    // Only the separate invited-player build reads a private connection profile.
    // The profile never supplies an owner credential.
#if LAUNCHER_INVITE
    static readonly Lazy<Library.Keys> InviteProfile = new Lazy<Library.Keys>(() => {
        var pair = Library.Json.Deserialize<Library.Keys>(File.ReadAllText(Path.Combine(Library.Root, "invitation.json")));
        return new Library.Keys { privateLibrary = pair.privateLibrary, libraryPin = pair.libraryPin };
    });
#endif
    static Library.Keys Profile(Library.Keys owner)
    {
#if LAUNCHER_INVITE
        if (owner != null) throw new IOException("Player connection required.");
        return InviteProfile.Value;
#else
        return owner;
#endif
    }

    // The player gateway refuses administrative headers. Never fall back to it for owner requests.
    internal static string Endpoint(Library.Keys owner)
    {
        owner = Profile(owner);
        if (owner == null) return Site;
        Uri url;
        if (string.IsNullOrEmpty(owner.privateLibrary) && Uri.TryCreate(Site, UriKind.Absolute, out url) && Here(url)) return Site; // trying it out: both doors are one
        if (!Uri.TryCreate(owner.privateLibrary, UriKind.Absolute, out url) ||
            !(url.Scheme == Uri.UriSchemeHttps && url.HostNameType == UriHostNameType.Dns || Here(url)) || url.UserInfo.Length != 0 ||
            url.Query.Length != 0 || url.Fragment.Length != 0 || url.AbsolutePath != "/library/")
            throw new IOException("The private library connection is not set up.");
        return url.AbsoluteUri;
    }

    /// Where a private server is, for the game's own start check: it was built for the public one. The game believes it only with the right certificate.
    internal static string Door(Library.Keys owner)
    {
        if (Profile(owner) == null) return "";
        var url = new Uri(Endpoint(owner));
        return Here(url) ? "" : url.Host.ToLowerInvariant() + ":" + url.Port;
    }

    /// Only for trying out on the PC the server itself runs on: nothing leaves it, so it needs no certificate.
    static bool Here(Uri url) { return url.Scheme == Uri.UriSchemeHttp && url.Host == "127.0.0.1"; }

    static bool Trusted(Uri request, string endpoint, string pin, X509Certificate leaf, SslPolicyErrors errors)
    {
        if (leaf == null || request == null || !new Uri(new Uri(endpoint), "/").IsBaseOf(request) ||
            (errors & ~SslPolicyErrors.RemoteCertificateChainErrors) != 0) return false;
        using (var cert = new X509Certificate2(leaf))
            return cert.NotBefore <= DateTime.Now && DateTime.Now < cert.NotAfter &&
                Pieces.Digest(cert.RawData, 0, cert.RawData.Length) == pin;
    }

    static readonly object Sync = new object();
    static HttpClient pairedClient;
    static string pairedSite, pairedPin;
    static HttpClient Connection(Library.Keys owner)
    {
        var pair = Profile(owner);
        if (pair == null) return Client;
        string endpoint = Endpoint(owner), pin = pair.libraryPin;
        if (string.IsNullOrEmpty(pin) && !Here(new Uri(endpoint))) throw new IOException("Missing library certificate.");
        lock (Sync)
        {
            if (pairedClient == null || pairedSite != endpoint || pairedPin != pin)
            {
                var handler = new HttpClientHandler { UseProxy = false, AllowAutoRedirect = false };
                handler.ServerCertificateCustomValidationCallback = (r,c,chain,errors) => Trusted(r.RequestUri,endpoint,pin,c,errors);
                pairedClient = new HttpClient(handler) { Timeout = TimeSpan.FromSeconds(25) };
                pairedSite = endpoint;
                pairedPin = pin;
            }
            return pairedClient;
        }
    }

    internal static void Secure(HttpWebRequest request, Library.Keys owner)
    {
        var pair = Profile(owner);
        if (pair == null) return;
        string endpoint = Endpoint(owner), pin = pair.libraryPin;
        request.Proxy = null;
        request.ServerCertificateValidationCallback = (s,c,chain,errors) => Trusted(request.RequestUri,endpoint,pin,c,errors);
    }

    /// The owner's other questions: who plays, who may join a server, what they wrote. They take the private way as well.
    internal static async Task<Net.Reply> Desk(HttpMethod how, string door, string json, Library.Keys owner)
    {
        string site = Environment.GetEnvironmentVariable("LAUNCHER_SITE"); // only for checks
        using (var ask = new HttpRequestMessage(how, site != null ? site + door : new Uri(new Uri(Endpoint(owner)), "/api/" + door).AbsoluteUri))
        {
            ask.Headers.Add(Brand.Header("Owner"), owner.key);
            if (json != null) ask.Content = new StringContent(json, Encoding.UTF8, "application/json");
            using (var response = await (site != null ? Client : Connection(owner)).SendAsync(ask).ConfigureAwait(false))
                return new Net.Reply { Status = (int)response.StatusCode, Text = await response.Content.ReadAsStringAsync().ConfigureAwait(false) };
        }
    }

    internal static async Task<Reply> Ask(object request, Library.Keys owner)
    {
        using (var ask = new HttpRequestMessage(HttpMethod.Post, Endpoint(owner) + "access"))
        {
            Identify((key, value) => ask.Headers.Add(key, value), owner);
            ask.Content = new StringContent(Library.Json.Serialize(request), Encoding.UTF8, "application/json");
            using (var response = await Connection(owner).SendAsync(ask).ConfigureAwait(false))
            {
                if (!response.IsSuccessStatusCode) throw new IOException("The library did not approve that request.");
                return Library.Json.Deserialize<Reply>(await response.Content.ReadAsStringAsync().ConfigureAwait(false));
            }
        }
    }

    /// Puts what this PC may have into the public list, and gives back its Test versions, or null without any. A game that has only a Test version
    /// isn't on the public list at all. It still shows, because this PC was invited to it.
    internal static Library Merge(Library open, Reply mine)
    {
        foreach (Library.Entry offer in mine.games)
        {
            offer.Granted = true;
            int at = open.games.FindIndex(one => one.id == offer.id);
            offer.server = at < 0 ? null : open.games[at].server;
            if (at < 0) open.games.Add(offer); // it came out a moment ago, and the list on this PC is older
            else open.games[at] = offer;
        }
        if (mine.tests.Count == 0) return null;
        var tests = new Library { format = 1 };
        foreach (Library.Entry test in mine.tests)
        {
            test.Tests = test.Preview = test.Granted = true;
            test.server = null;
            test.before = "";
            test.saves = "";
            tests.games.Add(test);
        }
        return tests;
    }

    internal static string Track(Library.Entry game) { return game.Tests ? "test" : "official"; }

    internal static string FileUrl(Library.Entry game, string file, Library.Keys owner = null)
    {
        string prefix = "private/" + Track(game) + "/" + game.id + "/" + game.build + "/";
        if (!file.StartsWith(prefix, StringComparison.Ordinal) ||
            !System.Text.RegularExpressions.Regex.IsMatch(file.Substring(prefix.Length), @"\A(files\.txt|pack-[1-9][0-9]*\.bin)\z"))
            throw new InvalidDataException("The package does not belong to this version.");
        return Endpoint(owner) + "files/" + file.Substring("private/".Length);
    }

    internal static async Task<string> Manifest(Library.Entry game, Library.Keys owner)
    {
        using (var ask = new HttpRequestMessage(HttpMethod.Get, FileUrl(game, game.files, owner)))
        {
            Identify((key, value) => ask.Headers.Add(key, value), owner);
            using (var response = await Connection(owner).SendAsync(ask).ConfigureAwait(false))
            {
                response.EnsureSuccessStatusCode();
                return await response.Content.ReadAsStringAsync().ConfigureAwait(false);
            }
        }
    }

    internal static async Task<string> Ticket(Library.Entry game, Library.Keys owner, Install.Way way)
    {
        if (!game.Granted) throw new IOException("This version is locked.");
        string mode = way == Install.Way.Join ? "server" : way == Install.Way.Invite ? "invite" :
            way == Install.Way.Host ? "host" : "solo";
        var reply = await Ask(new { action = "start", game = game.id, track = Track(game), build = game.build, mode }, owner);
        if (reply == null || !System.Text.RegularExpressions.Regex.IsMatch(reply.ticket ?? "", @"\A[a-f0-9]{64}\z"))
            throw new IOException("Check your invitation or purchase before starting this game.");
        return reply.ticket;
    }

    internal static async Task<bool> CanPlay(Library.Entry game, Library.Keys owner)
    {
        if (!game.Granted) return false;
        return (await Ask(new { action = "play", game = game.id, track = Track(game), build = game.build }, owner)).play;
    }
}
