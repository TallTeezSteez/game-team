using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

/// What there is to play. It comes from one small file on the internet, and the last one read is kept for days without it.
sealed class Library
{
    /// Only for checks: everything comes from another address, and lives in another folder.
    internal static string From = Environment.GetEnvironmentVariable("LAUNCHER_FROM") ?? Brand.List;
    internal static string Root = Environment.GetEnvironmentVariable("LAUNCHER_HOME") ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), Brand.Word);

    internal sealed class Note { public string build = "", number = "", date = ""; public List<string[]> lines = new List<string[]>(); }
    internal sealed class Server { public string name = "", address = "", asking = ""; }
    /// These have no cents: 500 is 500 JPY. The same ones as WHOLE in definition.py.
    static readonly string[] Whole = "bif clp djf gnf jpy kmf krw mga pyg rwf vnd vuv xaf xof xpf".Split(' ');
    internal sealed class Cost { public int amount; public string currency = "usd"; internal string Words { get { return Array.IndexOf(Whole, currency) >= 0 ? amount + " " + currency.ToUpperInvariant() : (currency == "usd" ? "$" : "") + (amount % 100 == 0 ? (amount / 100).ToString() : (amount / 100m).ToString("0.00", System.Globalization.CultureInfo.InvariantCulture)) + " " + currency.ToUpperInvariant(); } } }
    internal sealed class Entry
    {
        public string id = "", name = "", line = "", about = "", accent = "#8C6CF5", face = "Segoe UI";
        public string build = "", number = "", date = "", files = "", sha256 = "", exe = "", play = "", join = "";
        public string open = ""; // what is added to "play" to go straight into one of its saves, with {slot} for its name
        public string host = "", invite = ""; // how it starts to host a private game, and to join one whose code lies in servers\<game>-invite.txt. Both empty: it has none yet
        public string letter = "", pipe = ""; // the letter of its private codes. Pipe: the launcher makes the code and hands the key over this way, see Session.cs
        public Cost price;
        public string picture = "", logo = ""; // for a game that is newer than this launcher. Logo: the small mark in the list on the left
        public string saves = "", before = ""; // folders beside this PC's other programs. Saves: for a test version, which keeps the ones it always had, and for a game that can't be told where to put them. Before: where an older launcher kept them
        public List<string> parts = new List<string>(); // what the game itself puts into that folder: names, or endings like "*.json". Unreal's own "Saved" needs no mention
        public long size, download;
        public int accessMask = 15;
        public Server server;
        public List<Note> notes = new List<Note>();
        public List<string> story = new List<string>(); // a few paragraphs for somebody who doesn't know the game yet. Nothing about how anything turns out
        internal bool Shared; // a Test version from an older launcher.py that would write into the saves of Official. It doesn't start before it has a folder of its own
        internal bool Tests, Preview, Granted, HomeOfficial; // Never read access flags from a public catalog.
        public List<string> has = new List<string>(); // what this version can do already. "codes": its server knows each friend by a code of their own, an older one only the code for everybody
        internal bool Codes { get { return has != null && has.Contains("codes"); } }
        internal bool Private { get { return !string.IsNullOrWhiteSpace(host) && !string.IsNullOrWhiteSpace(invite); } }
        internal bool Dedicated { get { return !string.IsNullOrWhiteSpace(join) && server != null && !string.IsNullOrWhiteSpace(server.address); } }
        internal bool Offered { get { return build != "" && files != ""; } }
        internal string Place { get { return Tests ? id + (Preview ? "-preview" : "-test") : id; } }
        internal string Saves
        {
            get
            {
                string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                return Plain(saves) && saves != "" ? Path.Combine(local, saves) : Path.Combine(Root, "Saves", Place);
            }
        }
        internal string Before { get { return before != "" && Plain(before) ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), before) : ""; } }
        static bool Plain(string name) { return name.All(letter => char.IsLetterOrDigit(letter) || letter == '-'); }
    }
    /// How the owner made the whole launcher look. It comes with the list, so nobody needs a new launcher for it. launcher.py look checks it before it goes out.
    internal sealed class Link { public string name = "", url = ""; }
    internal sealed class Style
    {
        public string background = "", behind = "empty", accent = "", title = "", message = "";
        public bool one;
        public List<Link> links = new List<Link>();
        internal bool Colored { get { return System.Text.RegularExpressions.Regex.IsMatch(accent ?? "", "^#[0-9A-Fa-f]{6}$"); } }
        /// Only websites. A list that was tampered with never starts a program.
        internal IEnumerable<Link> Safe { get { Uri there; return (links ?? new List<Link>()).Where(one => one != null && !string.IsNullOrWhiteSpace(one.name) && Uri.TryCreate(one.url ?? "", UriKind.Absolute, out there) && there.Scheme == "https").Take(4); } }
        /// The picture lies in another place for the owner than for everybody, under the same name.
        internal string Same { get { return Json.Serialize(new object[] { (background ?? "").Split('/').Last(), behind, accent, title, message, one, links }); } }
    }
    internal sealed class Own { public string version = "", url = "", sha256 = ""; }

    public int format = 0;
    public Own launcher = new Own();
    public Style look = new Style();
    public List<Entry> games = new List<Entry>();
    /// A lock for the friends' code: it opens only with the right one, and nobody can read the code out of it.
    public string salt = "", locked = "";
    /// Where a player can say thank you. Empty: the launcher doesn't speak of it.
    public string donate = "";
    internal bool Thanks { get { Uri there; return Uri.TryCreate(donate ?? "", UriKind.Absolute, out there) && there.Scheme == "https"; } }

    internal static readonly JavaScriptSerializer Json = new JavaScriptSerializer { MaxJsonLength = 1 << 26 };
    static string Kept(bool tests) { return Path.Combine(Root, tests ? "index-test.json" : "index.json"); }

    /// The folder at home where test versions lie. Its name stands in a file of the owner's PCs; friends have none, and never hear of test versions.
    internal static string Share
    {
        get
        {
#if LAUNCHER_PLAYER
            return "";
#else
            string note = Environment.GetEnvironmentVariable("LAUNCHER_SHARE") ?? "";
            if (note != "") return note;
            try { return Path.Combine(File.ReadAllText(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".game-builds")).Trim(), Brand.Word); }
            catch (IOException) { return ""; }
            catch (UnauthorizedAccessException) { return ""; }
#endif
        }
    }

    internal static Library Read(string text)
    {
        var made = Json.Deserialize<Library>(text);
        if (made == null || made.format < 1 || made.games == null) throw new InvalidDataException("The list of games can't be read");
        foreach (Entry one in made.games)
            if (!one.id.All(letter => letter == '-' || (letter >= 'a' && letter <= 'z') || (letter >= '0' && letter <= '9')) || one.id == "" || !one.build.All(letter => letter == '-' || letter == '.' || char.IsLetterOrDigit(letter)) || (one.exe != "" && !Manifest.Safe(one.exe)))
                throw new InvalidDataException("The list of games can't be read");
            else { one.story = one.story ?? new List<string>(); one.notes = one.notes ?? new List<Note>(); one.parts = one.parts ?? new List<string>(); one.logo = one.logo ?? ""; }
        made.look = made.look ?? new Style();
        return made;
    }

    /// The last one that was read. When there is none, the one this launcher was made with, so the window is never empty.
    internal static Library Last(string inside)
    {
        try { return Read(File.ReadAllText(Kept(false))); }
        catch (Exception) { return Read(inside); }
    }

    /// The test versions as they were known the last time. Nothing on a friend's PC.
    internal static Library LastTests()
    {
        try { return Share == "" ? null : Tested(Read(File.ReadAllText(Kept(true)))); }
        catch (Exception) { return null; }
    }

    static Library Tested(Library made) { foreach (Entry one in made.games) one.Tests = true; return made; }

    internal static async Task<Library> Ask()
    {
        string text = await Net.Text(From);
        Library made = Read(text);
        Directory.CreateDirectory(Root);
        File.WriteAllText(Kept(false), text);
        return made;
    }

    /// What only the owner has, next to the test versions: the key to who may play and who played, the code everybody shared, and their own.
    internal sealed class Keys
    {
        public string key = "", code = "", me = "", privateLibrary = "", libraryPin = "", libraryKey = "";
        public Dictionary<string, TestServer> testServers = new Dictionary<string, TestServer>(); // launcher.py server --test puts them here. Never on the public list
        internal Library originals;
        /// The dedicated server of a game's Test version, for the owner alone. It is another world than the Official one, with a code of its own. None: null
        internal TestServer Tester(string game)
        {
            TestServer one;
            if (testServers == null || !testServers.TryGetValue(game, out one) || one == null) return null;
            return new[] { one.address, one.asking }.All(s => System.Text.RegularExpressions.Regex.IsMatch(s ?? "", @"\A[a-zA-Z0-9.-]+:[0-9]{1,5}\z")) &&
                System.Text.RegularExpressions.Regex.IsMatch(one.code ?? "", @"\A[a-z0-9-]{14,80}\z") && one.code != code && one.code != me ? one : null;
        }
    }
    internal sealed class TestServer { public string name = "", address = "", asking = "", code = ""; internal Server Server { get { return new Server { name = name, address = address, asking = asking }; } } }
    internal static Keys Owner()
    {
#if LAUNCHER_OWNER
        return ReadOwner(Share);
#else
        return null;
#endif
    }

#if LAUNCHER_OWNER
    internal static Keys ReadOwner(string folder)
    {
        try
        {
            var keys = folder == "" ? null : Json.Deserialize<Keys>(File.ReadAllText(Path.Combine(folder, "owner.json")));
            if (keys != null && !string.IsNullOrWhiteSpace(keys.key))
            {
                try
                {
                    var originals = Read(File.ReadAllText(Path.Combine(folder, "owner-official", "index.json")));
                    originals.games.RemoveAll(g => !System.Text.RegularExpressions.Regex.IsMatch(g.build ?? "", @"\A\d{8}-\d{6}-[a-f0-9]{7,40}\z") ||
                        g.files != "{home}/owner-official/" + g.id + "/" + g.build + "/files.txt" ||
                        !File.Exists(Path.Combine(folder, "owner-official", g.id, g.build, "files.txt")));
                    foreach (var g in originals.games) g.HomeOfficial = true;
                    keys.originals = originals;
                }
                catch (Exception) { } // An absent archive must not disable management or Test.
            }
            return keys != null && !string.IsNullOrWhiteSpace(keys.key) ? keys : null;
        }
        catch (ArgumentException) { return null; }
        catch (InvalidOperationException) { return null; }
        catch (Exception) { return null; }
    }
#endif

    internal static DateTime HomeStamp()
    {
        try { return Share == "" ? DateTime.MinValue : File.GetLastWriteTimeUtc(Path.Combine(Share, "index.json")); }
        catch (Exception) { return DateTime.MinValue; }
    }

    internal static Library AskTests()
    {
        if (Share == "") return null;
        string text = File.ReadAllText(Path.Combine(Share, "index.json"));
        Library made = Tested(Read(text));
        Directory.CreateDirectory(Root);
        File.WriteAllText(Kept(true), text);
        return made;
    }

    static readonly Dictionary<string, bool> known = new Dictionary<string, bool>();
    internal bool Opens(string code)
    {
        if (salt == "" || locked == "") return true;
        string asked = salt + locked + Tidy(code);
        lock (known)
        {
            bool right;
            if (!known.TryGetValue(asked, out right)) known[asked] = right = Lock(code, salt) == locked; // it is slow on purpose, so once is enough
            return right;
        }
    }

    /// Is the program at "there" a later version than the one at "here"? One that isn't there, or can't be read, never is.
    internal static bool Later(string there, string here) { return Numbered(there) > Numbered(here); }
    static Version Numbered(string file)
    {
        try { var one = System.Diagnostics.FileVersionInfo.GetVersionInfo(file); return new Version(one.FileMajorPart, one.FileMinorPart, one.FileBuildPart); }
        catch (Exception) { return new Version(0, 0, 0); }
    }

    internal static string Lock(string code, string salt)
    {
        using (var slow = new Rfc2898DeriveBytes(Tidy(code), Convert.FromBase64String(salt), 300000, HashAlgorithmName.SHA256)) return Convert.ToBase64String(slow.GetBytes(24));
    }

    /// Typed any way: capitals, spaces and dashes don't matter, only the letters and numbers.
    internal static string Tidy(string code)
    {
        string plain = new string((code ?? "").ToLowerInvariant().Select(letter => char.IsLetterOrDigit(letter) ? letter : ' ').ToArray());
        return string.Join("-", plain.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries));
    }
}

/// What this player told the launcher, and where their things are.
sealed class Settings
{
    public string name = "", code = "", games = "", last = "";
    public Dictionary<string, bool> tests = new Dictionary<string, bool>(); // where the switch stands, for each game that has one
    public Dictionary<string, string> into = new Dictionary<string, string>(); // the one Play goes into. None: the game's own menu
    public Dictionary<string, string> read = new Dictionary<string, string>(); // the last version whose notes were opened, for each game
    public bool own, ended;             // the code is one of their own. Or: it was, and doesn't work any more
    public string common = "";          // the one for everybody, kept beside their own as long as servers still ask for it
    internal string Common { get { return own ? common ?? "" : code; } }
    public long doubt;                  // since when the website says so
    public Dictionary<string, bool> may = new Dictionary<string, bool>(), shared = new Dictionary<string, bool>(); // for each game: may they open it, and does the code everybody shared still work there. As it was the last time somebody could ask
    public bool met;                    // the welcome page was there
    public bool quiet;                  // they switched counting off
    public string who = "";             // a number made up here, so two rounds of one player can be told from two players. It says nothing about them or their PC
    public string icon = "";            // the one the shortcuts have
    internal string Who { get { if (who.Length != 32) { who = Guid.NewGuid().ToString("N"); Save(); } return who; } }

    static string Kept { get { return Path.Combine(Library.Root, "settings.json"); } }
    internal static readonly Settings Now = Load();

    static Settings Load()
    {
        try { return Library.Json.Deserialize<Settings>(File.ReadAllText(Kept)) ?? new Settings(); }
        catch (Exception) { return new Settings(); }
    }

    internal void Save()
    {
        Directory.CreateDirectory(Library.Root);
        string fresh = Kept + ".new";
        File.WriteAllText(fresh, Library.Json.Serialize(this));
        if (File.Exists(Kept)) File.Replace(fresh, Kept, null); else File.Move(fresh, Kept);
    }

    internal string Games { get { return games == "" ? Path.Combine(Library.Root, "Games") : games; } }
    /// The game reads this file by itself. So its title shows the server, however the game was started.
    internal void Tell(Library all, Func<string, string> which = null)
    {
        string folder = Path.Combine(Library.Root, "servers");
        foreach (Library.Entry game in all.games)
        {
            string file = Path.Combine(folder, game.Place + ".txt");
            if (game.server == null || game.server.address == "") { if (File.Exists(file)) File.Delete(file); continue; }
            var words = new StringBuilder("# Written by " + Brand.Name + ". The game shows this server on its title.\r\n");
            words.AppendFormat("name = {0}\r\naddress = {1}\r\nasking = {2}\r\n", game.server.name, game.server.address, game.server.asking);
            string opens = which == null ? code : which(game.id);
            if (opens != "") words.AppendFormat("code = {0}\r\n", opens);
            if (name != "") words.AppendFormat("you = {0}\r\n", name);
            if (File.Exists(file) && File.ReadAllText(file) == words.ToString()) continue;
            Directory.CreateDirectory(folder);
            File.WriteAllText(file, words.ToString(), new UTF8Encoding(false));
        }
    }
}

/// Asking again wouldn't help.
sealed class GoneException : IOException { internal GoneException() : base("It isn't at the download place any more. Start the launcher again in a few minutes") { } }

static class Net
{
    static readonly HttpClient web = Client();

    static HttpClient Client()
    {
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12 | (SecurityProtocolType)12288; // 1.3 where Windows has it
        ServicePointManager.DefaultConnectionLimit = 12;
        ServicePointManager.Expect100Continue = false;
        var made = new HttpClient(new HttpClientHandler { AutomaticDecompression = DecompressionMethods.GZip | DecompressionMethods.Deflate, AllowAutoRedirect = true }) { Timeout = TimeSpan.FromSeconds(100) };
        made.DefaultRequestHeaders.UserAgent.ParseAdd(Brand.Word + "Launcher/1");
        return made;
    }

    /// Test versions name their place as "{home}/..", which is a folder and not the internet.
    static string Home(string address) { return address.StartsWith("{home}/") && Library.Share != "" ? Path.Combine(Library.Share, address.Substring(7).Replace('/', '\\')) : null; }

    internal static async Task<string> Text(string address)
    {
        string home = Home(address);
        if (home != null) return File.ReadAllText(home);
        using (HttpResponseMessage answer = await web.GetAsync(address).ConfigureAwait(false))
        {
            if (answer.StatusCode == HttpStatusCode.NotFound) throw new GoneException();
            answer.EnsureSuccessStatusCode();
            return await answer.Content.ReadAsStringAsync().ConfigureAwait(false);
        }
    }

    internal static async Task<byte[]> Bytes(string address) { string home = Home(address); return home != null ? File.ReadAllBytes(home) : await web.GetByteArrayAsync(address).ConfigureAwait(false); }

    internal static async Task<bool> Send(string address, string json) { int status = (await Post(address, json).ConfigureAwait(false)).Status; return status >= 200 && status < 300; }

    internal sealed class Reply { internal int Status; internal string Text = ""; }
    internal static async Task<Reply> Post(string address, string json)
    {
        using (var ask = new HttpRequestMessage(HttpMethod.Post, address) { Content = new StringContent(json, Encoding.UTF8, "application/json") })
        using (HttpResponseMessage answer = await web.SendAsync(ask).ConfigureAwait(false)) return new Reply { Status = (int)answer.StatusCode, Text = await answer.Content.ReadAsStringAsync().ConfigureAwait(false) };
    }

    /// A part of a file on the internet: "count" bytes from "from" on. Tells after each bit how many are there, so nothing that has arrived is lost.
    internal static void Part(string address, long from, int count, Action<byte[], int> came, Func<bool> stop, Library.Entry grant = null, Library.Keys owner = null)
    {
        if (grant != null) address = GameAccess.FileUrl(grant, address, owner);
        string home = Home(address);
        if (home != null)
        {
            var part = new byte[count];
            using (var stream = new FileStream(home, FileMode.Open, FileAccess.Read, FileShare.ReadWrite, 4096))
            {
                stream.Position = from;
                for (int have = 0, one; have < count; came(part, have += one))
                {
                    if (stop()) throw new OperationCanceledException();
                    if ((one = stream.Read(part, have, Math.Min(count - have, 1 << 20))) == 0) throw new IOException("The version isn't complete yet");
                }
            }
            return;
        }
        var ask = (HttpWebRequest)WebRequest.Create(address);
        if (grant != null)
        {
            ask.AllowAutoRedirect = false;
            GameAccess.Secure(ask, owner);
            GameAccess.Identify((key, value) => ask.Headers.Add(key, value), owner);
        }
        ask.UserAgent = Brand.Word + "Launcher/1";
        ask.AddRange(from, from + count - 1);
        ask.Timeout = 30000;
        ask.ReadWriteTimeout = 30000;
        var block = new byte[count];
        try
        {
            using (var answer = (HttpWebResponse)ask.GetResponse())
            {
                if (answer.StatusCode != HttpStatusCode.PartialContent && !(from == 0 && answer.ContentLength == count)) throw new IOException("The download place sent something else");
                using (Stream stream = answer.GetResponseStream())
                {
                    for (int have = 0; have < count;)
                    {
                        if (stop()) { ask.Abort(); throw new OperationCanceledException(); }
                        int part = stream.Read(block, have, Math.Min(count - have, 1 << 16));
                        if (part == 0) throw new IOException("The line broke");
                        have += part;
                        came(block, have);
                    }
                }
            }
        }
        catch (WebException problem)
        {
            var answer = problem.Response as HttpWebResponse;
            if (answer != null && answer.StatusCode == HttpStatusCode.NotFound) throw new GoneException();
            throw;
        }
    }
}
