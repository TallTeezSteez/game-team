using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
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
        string path = Path.Combine(Library.Root, "library.dat");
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
        public string id, label, status;
        public bool official, test;
    }
    internal sealed class Reply
    {
        public bool play, sandbox;
        public string code, url, ticket;
        public List<Pass> people;
        public List<Library.Entry> games, tests;
        public List<string> buy, paid;
    }

    internal static void Identify(Action<string, string> set, Library.Keys owner)
    {
        if (owner != null && !string.IsNullOrEmpty(owner.key)) set(Brand.Header("Owner"), owner.key);
        else set("Authorization", "Bearer " + Device.Value);
    }

    internal static async Task<Reply> Ask(object request, Library.Keys owner)
    {
        using (var ask = new HttpRequestMessage(HttpMethod.Post, Site + "access"))
        {
            Identify((key, value) => ask.Headers.Add(key, value), owner);
            ask.Content = new StringContent(Library.Json.Serialize(request), Encoding.UTF8, "application/json");
            using (var response = await Client.SendAsync(ask).ConfigureAwait(false))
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

    internal static string FileUrl(Library.Entry game, string file)
    {
        string prefix = "private/" + Track(game) + "/" + game.id + "/" + game.build + "/";
        if (!file.StartsWith(prefix, StringComparison.Ordinal) ||
            !System.Text.RegularExpressions.Regex.IsMatch(file.Substring(prefix.Length), @"\A(files\.txt|pack-[1-9][0-9]*\.bin)\z"))
            throw new InvalidDataException("The package does not belong to this version.");
        return Site + "files/" + file.Substring("private/".Length);
    }

    internal static async Task<string> Manifest(Library.Entry game, Library.Keys owner)
    {
        using (var ask = new HttpRequestMessage(HttpMethod.Get, FileUrl(game, game.files)))
        {
            Identify((key, value) => ask.Headers.Add(key, value), owner);
            using (var response = await Client.SendAsync(ask).ConfigureAwait(false))
            {
                response.EnsureSuccessStatusCode();
                return await response.Content.ReadAsStringAsync().ConfigureAwait(false);
            }
        }
    }

    internal static async Task<string> Ticket(Library.Entry game, Library.Keys owner)
    {
        if (!game.Granted) throw new IOException("This version is locked.");
        var reply = await Ask(new { action = "start", game = game.id, track = Track(game), build = game.build }, owner);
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
