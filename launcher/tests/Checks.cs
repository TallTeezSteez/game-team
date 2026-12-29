using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using System.Threading;

/// Tries to break the updater, with small made-up games in a folder of its own and a download place inside this very program.
/// Checks <folder> <port> [updates | stops | wrong | mends | rest | friends]: without a part it does all of them. Tests/check.ps1 runs the parts side by side.
static class Checks
{
    static string root, web;
    static int bad, all, sent;
    static readonly Dictionary<string, KeyValuePair<int, string>> says = new Dictionary<string, KeyValuePair<int, string>>(); // what the pretend website answers
    static string heard = "";
    static int cutAfter = -1, damage = -1, refuse = 0; // what goes wrong on the way
    static Func<bool> hold = () => false; // as long as this says so, the download place sends nothing more

    static readonly System.Diagnostics.Stopwatch clock = System.Diagnostics.Stopwatch.StartNew();
    static void Is(string what, bool good) { ++all; if (!good) ++bad; Console.WriteLine("{0} {1,5:0.0} s  {2}", good ? "ok  " : "FAIL", clock.Elapsed.TotalSeconds, what); }

    static void Serve(HttpListener place)
    {
        while (place.IsListening)
        {
            HttpListenerContext one;
            try { one = place.GetContext(); } catch (Exception) { return; }
            ThreadPool.QueueUserWorkItem(nothing =>
            {
                try
                {
                    KeyValuePair<int, string> say;
                    if (says.TryGetValue(one.Request.Url.AbsolutePath.TrimStart('/'), out say))
                    {
                        using (var letter = new StreamReader(one.Request.InputStream)) heard = letter.ReadToEnd();
                        byte[] reply = Encoding.UTF8.GetBytes(say.Value);
                        one.Response.StatusCode = say.Key; one.Response.OutputStream.Write(reply, 0, reply.Length); one.Response.Close(); return;
                    }
                    string file = Path.Combine(web, Uri.UnescapeDataString(one.Request.Url.AbsolutePath.TrimStart('/')).Replace('/', '\\'));
                    if (Interlocked.Decrement(ref refuse) >= 0) { one.Response.StatusCode = 503; one.Response.Close(); return; }
                    if (!File.Exists(file)) { one.Response.StatusCode = 404; one.Response.Close(); return; }
                    int size = (int)new FileInfo(file).Length;
                    string range = one.Request.Headers["Range"];
                    int from = 0, count = size;
                    if (range != null)
                    {
                        string[] part = range.Substring(6).Split('-');
                        from = int.Parse(part[0]); count = Math.Min(size - 1, int.Parse(part[1])) - from + 1;
                        one.Response.StatusCode = 206;
                    }
                    var piece = new byte[count];
                    using (var stream = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.ReadWrite)) { stream.Position = from; for (int have = 0; have < count;) have += stream.Read(piece, have, count - have); }
                    if (range != null && Interlocked.Decrement(ref damage) == 0) piece[piece.Length / 2] ^= 255;
                    one.Response.ContentLength64 = count;
                    if (range != null) Interlocked.Add(ref sent, count);
                    if (range != null && Interlocked.Decrement(ref cutAfter) == 0) { one.Response.OutputStream.Write(piece, 0, piece.Length / 2); one.Response.Abort(); return; }
                    for (int gone = 0; gone < piece.Length; gone += 1 << 16)
                    {
                        while (hold()) Thread.Sleep(1);
                        one.Response.OutputStream.Write(piece, gone, Math.Min(1 << 16, piece.Length - gone));
                    }
                    one.Response.Close();
                }
                catch (Exception) { }
            });
        }
    }

    /// Stops a download when that many bytes came. The rest waits for it, so a fast PC can't be done before somebody says stop.
    static string Stopped(Install game, Library.Entry one, int after)
    {
        hold = () => game.Came >= after && !game.Stop;
        var timer = new Thread(() => { while (game.Came < after) Thread.Sleep(1); game.Stop = true; }); timer.Start();
        try { return Fails(() => game.Get(one)); }
        finally { timer.Join(); hold = () => false; }
    }

    /// itch.io with a pretend browser that brings back "answer", or nothing at all. Strangers: others knock on the same door first.
    static string SignedIn(string answer, bool strangers)
    {
        string sent = null; Thread browser = null;
        Action<string> open = address =>
        {
            var asked = System.Web.HttpUtility.ParseQueryString(new Uri(address).Query);
            int door = new Uri(asked["redirect_uri"]).Port;
            if (!address.StartsWith("https://itch.io/user/oauth?") || asked["code_challenge_method"] != "S256" || asked["scope"] != "profile:me game:view:ownership" || asked["client_id"] != "river") return;
            Func<string, string, string> knock = (path, host) =>
            {
                using (var line = new System.Net.Sockets.TcpClient("127.0.0.1", door))
                {
                    byte[] words = Encoding.ASCII.GetBytes("GET " + path + " HTTP/1.1\r\nHost: " + host + "\r\n\r\n");
                    line.GetStream().Write(words, 0, words.Length);
                    try { return new StreamReader(line.GetStream()).ReadToEnd(); } catch (IOException) { return ""; }
                }
            };
            browser = new Thread(() =>
            {
                string mine = "127.0.0.1:" + door;
                if (strangers && (knock("/callback?state=wrong&code=stolen", mine) + knock("/callback?state=" + asked["state"] + "&code=stolen", "evil.example.com") + knock("/favicon.ico", mine)) != "") sent = "a stranger was heard";
                if (answer != null) knock("/callback?" + answer + "&state=" + asked["state"], mine);
            }); browser.Start();
        };
        try
        {
            var found = Itch.SignIn("river", false, open, ask =>
            {
                sent = sent ?? Library.Json.Serialize(ask);
                return System.Threading.Tasks.Task.FromResult(new GameAccess.Reply { itch = new GameAccess.Shop { status = "linked", token = "kept" } });
            }, answer == null ? 1 : 30).Result;
            browser.Join();
            return found.status + " " + sent;
        }
        catch (AggregateException problem) { return problem.InnerException.GetType().Name; }
    }

    static string Saves { get { return new Library.Entry { id = "game" }.Saves; } }
    static byte[] Made(int seed, int size) { var bytes = new byte[size]; new Random(seed).NextBytes(bytes); return bytes; }
    static void Put(string folder, string path, byte[] bytes) { string to = Path.Combine(folder, path); Directory.CreateDirectory(Path.GetDirectoryName(to)); File.WriteAllBytes(to, bytes); }

    static bool Same(string one, string other)
    {
        Func<string, string[]> list = folder => Directory.GetFiles(folder, "*", SearchOption.AllDirectories).Select(file => file.Substring(folder.Length + 1)).Where(file => !file.StartsWith(Brand.Word.ToLowerInvariant() + "-")).OrderBy(file => file).ToArray();
        string[] a = list(one), b = list(other);
        return a.SequenceEqual(b) && a.All(file => new FileInfo(Path.Combine(one, file)).Length == new FileInfo(Path.Combine(other, file)).Length && Pieces.Digest(Path.Combine(one, file)) == Pieces.Digest(Path.Combine(other, file)));
    }

    static Library.Entry Pack(string folder, string build, string before, string address)
    {
        string to = Path.Combine(web, build);
        var how = new System.Diagnostics.ProcessStartInfo(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Packer.exe"), string.Format("\"{0}\" game {1} {2}/{1} \"{3}\"{4}", folder, build, address, to, before == null ? "" : " \"" + Path.Combine(web, before, "files.txt") + "\"")) { UseShellExecute = false, RedirectStandardOutput = true };
        using (var run = System.Diagnostics.Process.Start(how)) { run.StandardOutput.ReadToEnd(); run.WaitForExit(); if (run.ExitCode != 0) throw new Exception("The packer failed"); }
        return new Library.Entry { id = "game", build = build, files = address + "/" + build + "/files.txt", sha256 = Pieces.Digest(Path.Combine(to, "files.txt")), exe = "Game/Game.exe" };
    }

    static string Fails(Action work) { try { work(); return null; } catch (Exception problem) { return problem is AggregateException ? problem.InnerException.Message : problem.Message == "" ? problem.GetType().Name : problem.Message; } }

    static int Main(string[] words)
    {
        root = Path.GetFullPath(words[0]);
        if (Directory.Exists(root)) { Console.Error.WriteLine("Name a folder that doesn't exist yet"); return 2; }
        web = Path.Combine(root, "web");
        Directory.CreateDirectory(web);
        Library.Root = Path.Combine(root, "home"); Environment.SetEnvironmentVariable("LAUNCHER_SHARE", web); Install.Rest = 8;
        string address = "http://127.0.0.1:" + words[1];
        var place = new HttpListener(); place.Prefixes.Add(address + "/"); place.Start();
        new Thread(() => Serve(place)) { IsBackground = true }.Start();
        Func<string, bool> part = name => words.Length < 3 || words[2] == name;
        try
        {
            string first = Path.Combine(root, "first"), second = Path.Combine(root, "second");
            bool small = words.Length > 2 && words[2] == "friends"; // that part needs no game to download
            byte[] big = Made(1, small ? 1 << 20 : 30 << 20), words1 = Encoding.UTF8.GetBytes(string.Concat(Enumerable.Repeat("the same words again and again ", 200000)));
            Put(first, "Game/Game.exe", Made(2, 5 << 20)); Put(first, "Game/big.pak", big); Put(first, "Game/words.txt", words1); Put(first, "empty.txt", new byte[0]); Put(first, "same.txt", Made(3, 900)); Put(first, "gone.txt", Made(4, 900));
            byte[] middle = small ? big : big.Take(12 << 20).Concat(Made(5, 40000)).Concat(big.Skip(12 << 20)).ToArray(); // something put into the middle
            Put(second, "Game/Game.exe", Made(6, 5 << 20)); Put(second, "Game/big.pak", middle); Put(second, "Game/words.txt", words1); Put(second, "empty.txt", new byte[0]); Put(second, "same.txt", Made(3, 900)); Put(second, "Deep/er/new.txt", Made(7, 5000));
            Library.Entry one = small ? null : Pack(first, "one", null, address), two = small ? null : Pack(second, "two", "one", address);
            Install.Programs["game"] = "Game.exe";
            var game = new Install("game", Saves);

            if (part("updates")) {
            Is("not there yet", !game.Ready && game.Build == "");
            game.Get(one);
            Is("the first version is whole", game.Ready && game.Build == "one" && Same(first, game.Folder));
            Is("words travel packed", game.Came < (36 << 20));
            Put(Saves, @"Saved\SaveGames\mine.json", Made(8, 100));

            sent = 0; game.Get(two);
            Is("the second version is whole", game.Build == "two" && Same(second, game.Folder));
            Is("only what changed was fetched: " + (sent >> 20) + " of 40 MB", sent < (14 << 20));
            Is("the saves were copied first", File.Exists(Path.Combine(Saves, @"Before updates\one\mine.json")));
            Is("nothing is left lying about", Directory.GetDirectories(Settings.Now.Games).Length == 1);
            game.Get(one); Is("back to the first", game.Build == "one" && Same(first, game.Folder));

            damage = 1; game.Get(two); Is("a damaged part is fetched again", game.Build == "two" && Same(second, game.Folder));
            game.Get(one); cutAfter = 1; game.Get(two); Is("a broken line is mended", game.Build == "two" && Same(second, game.Folder));
            game.Get(one); refuse = 2; game.Get(two); Is("a busy download place is asked again", game.Build == "two");

            }
            if (part("stops")) {
            // stopped in the middle, and carried on by a new launcher
            if (!game.Ready) { game.Get(one); Put(Saves, @"Saved\SaveGames\mine.json", Made(8, 100)); }
            game.Remove(); sent = 0; Is("taken away, the saves stay", !game.Ready && File.Exists(Path.Combine(Saves, @"Saved\SaveGames\mine.json")));
            game = new Install("game", Saves);
            string why = Stopped(game, one, 13 << 20);
            long before = Interlocked.Exchange(ref sent, 0);
            Is("stopping stops", why != null && !game.Ready);
            game = new Install("game", Saves); game.Get(one);
            Is("it goes on where it was: " + (sent >> 20) + " MB more after " + (before >> 20), Same(first, game.Folder) && sent < (36 << 20) - (5 << 20));

            // bytes that were promised but never reached the disk
            game.Remove(); game = new Install("game", Saves);
            Stopped(game, one, 20 << 20);
            string half = game.Folder + @".next\Game\big.pak";
            using (var stream = new FileStream(half, FileMode.Open)) stream.Write(new byte[6 << 20], 0, 6 << 20);
            game = new Install("game", Saves); game.Get(one); Is("lost bytes are noticed", Same(first, game.Folder));

            }
            if (part("wrong")) {
            // the wrong thing, or nothing, on the other side
            if (!game.Ready) game.Get(one);
            string good = two.sha256; two.sha256 = one.sha256;
            Is("a list that isn't the promised one is refused: " + Fails(() => game.Get(two)), Same(first, game.Folder)); two.sha256 = good;
            string files = two.files; two.files = address + "/nowhere.txt";
            Is("nothing there: " + Fails(() => game.Get(two)), game.Build == "one"); two.files = files;
            File.Move(Path.Combine(web, @"two\pack-1.bin"), Path.Combine(web, "away.bin"));
            Is("a pack is missing: " + Fails(() => game.Get(two)), game.Build == "one" && Same(first, game.Folder));
            File.Move(Path.Combine(web, "away.bin"), Path.Combine(web, @"two\pack-1.bin"));

            // the last step cut off
            Directory.Move(game.Folder, game.Folder + ".before"); game = new Install("game", Saves); game.Repair(); Is("the old version comes back", Same(first, game.Folder));
            Directory.CreateDirectory(game.Folder + ".next"); File.WriteAllText(game.Folder + @".next\rubbish.txt", "x"); game.Get(two); Is("rubbish beside it doesn't matter", Same(second, game.Folder));

            }
            if (part("mends")) {
            string picker = Path.Combine(root, "save-picker"), folder = Path.Combine(picker, @"Saved\SaveGames");
            Directory.CreateDirectory(folder);
            string orchard = "{\n\t\"format\": 1,\n\t\"home\": \"orchard\",\n\t\"title\": \"Orchard\"\n}";
            foreach (string slot in new[] { "orchard", "auto-1", "auto-before-f10", "orchard-kept-1", "other" }) File.WriteAllText(Path.Combine(folder, slot + ".json"), orchard);
            File.WriteAllText(Path.Combine(folder, "auto-1.jpg"), "image"); File.WriteAllText(Path.Combine(folder, "orchard.json.old"), orchard);
            var selected = global::Saves.In(picker).Single(c => c.Home == "orchard");
            string heldSave = Path.Combine(folder, "orchard.json.new"); File.WriteAllText(heldSave, orchard);
            Is("a changed save requires a new confirmation", Fails(() => global::Saves.Archive(picker, selected)) != null);
            selected = global::Saves.In(picker).Single(c => c.Home == "orchard");
            using (File.Open(heldSave, FileMode.Open, FileAccess.Read, FileShare.Read))
                Is("a locked file rolls back the move", Fails(() => global::Saves.Archive(picker, selected)) != null && selected.Files.All(f => File.Exists(f.FullName)));
            string archive = global::Saves.Archive(picker, selected);
            Is("only the selected save, its autosaves, picture and sidecars moved into recovery", Directory.GetFiles(archive).Length == 5 && Directory.GetFiles(folder).Length == 3 &&
                selected.Files.All(f => File.Exists(Path.Combine(archive, f.Name))) && global::Saves.In(picker).Single().Home == "other");

            // a file that is open, damaged, longer, or gone
            game.Get(two);
            using (var held = new FileStream(Path.Combine(game.Folder, @"Game\big.pak"), FileMode.Open, FileAccess.Read, FileShare.Read)) { string held1 = Fails(() => game.Get(one)); Is("a file is held open: " + held1, held1 != null && Same(second, game.Folder)); }
            game.Get(one);
            using (var stream = new FileStream(Path.Combine(game.Folder, @"Game\big.pak"), FileMode.Open)) { stream.Position = 9 << 20; stream.WriteByte(1); stream.WriteByte(2); stream.WriteByte(3); }
            File.Delete(Path.Combine(game.Folder, "same.txt")); File.AppendAllText(Path.Combine(game.Folder, "gone.txt"), "more"); sent = 0;
            game.Check(share => { }); Is("checking mends the files with " + (sent >> 10) + " KB", Same(first, game.Folder) && sent < (18 << 20));
            game.Get(two); Is("and the next version still fits", Same(second, game.Folder));

            }
            if (part("rest")) {
            // uninstalled, with and without the saves. The folder of a test version may hold other programs' things
            string own = Path.Combine(root, "own"); var away = new Install("game", own); away.Get(one);
            Put(own, @"Saved\SaveGames\mine.json", Made(8, 100)); Put(own, "other program.txt", Made(9, 10)); File.WriteAllText(Path.Combine(own, "Before updates"), ""); File.Delete(Path.Combine(own, "Before updates")); Put(own, @"Before updates\one\mine.json", Made(8, 100));
            away.Remove(); Is("uninstalled, nothing of the game is left and the saves are", !away.Any && Directory.GetDirectories(Settings.Now.Games).Length == 0 && File.Exists(Path.Combine(own, @"Saved\SaveGames\mine.json")));
            away.Forget(); Is("the saves go too when asked, and nothing else", !Directory.Exists(Path.Combine(own, "Before updates")) && Directory.GetFiles(own, "*", SearchOption.AllDirectories).Length == 1);
            // a game that puts its saves where it likes, among other programs' folders
            string wild = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Launcher-check");
            Put(wild, "Progress/world.dat", Made(8, 100)); Put(wild, "Keys.json", Made(8, 100)); Put(wild, "compiled/tool.bin", Made(8, 100)); Put(wild, "holder.txt", Made(8, 100));
            var free = new Install(new Library.Entry { id = "game", saves = "Launcher-check", parts = new List<string> { "Progress", "*.json", "..", "*", "Nothing" } });
            free.Get(one); free.Get(two);
            Is("its saves are copied before an update", File.Exists(Path.Combine(wild, @"Before updates\one\Progress\world.dat")) && File.Exists(Path.Combine(wild, @"Before updates\one\Keys.json")) && !Directory.Exists(Path.Combine(wild, @"Before updates\one\compiled")));
            free.Remove(); free.Forget();
            Is("only its own files go", !Directory.Exists(Path.Combine(wild, "Progress")) && !File.Exists(Path.Combine(wild, "Keys.json")) && !Directory.Exists(Path.Combine(wild, "Before updates")) && File.Exists(Path.Combine(wild, @"compiled\tool.bin")) && File.Exists(Path.Combine(wild, "holder.txt")));
            Directory.Delete(wild, true);
            game.Get(two);

            // a test version, out of a folder at home
            var test = new Library.Entry { id = "game", build = "two", Tests = true, saves = "Launcher-check", files = "{home}/two/files.txt", sha256 = two.sha256 };
            Is("a test version has a place and saves of its own", test.Place == "game-test" && test.Saves.EndsWith(@"Local\Launcher-check") && new Library.Entry { id = "game" }.Saves == Saves && new Library.Entry { id = "game", Tests = true, saves = "..\\x" }.Saves.StartsWith(Library.Root));
            File.WriteAllText(Path.Combine(web, @"two\files.txt"), File.ReadAllText(Path.Combine(web, @"two\files.txt")).Replace(address, "{home}"));
            test.sha256 = Pieces.Digest(Path.Combine(web, @"two\files.txt"));
            var tested = new Install("game-test", Path.Combine(root, "test saves")); sent = 0; tested.Get(test);
            Is("it comes from there and not from the internet", sent == 0 && Same(second, tested.Folder) && Same(second, game.Folder));

            // the list named another folder for its saves meanwhile: the program itself has to hear of that one
            string say = Path.Combine(tested.Folder, "say.exe"), heard = Path.Combine(tested.Folder, "heard.txt"), fresh0 = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Launcher-check");
            File.Copy(Path.Combine(Environment.SystemDirectory, "cmd.exe"), say);
            using (var ran = tested.Start(new Library.Entry { id = "game", Tests = true, saves = "Launcher-check", exe = "say.exe", play = "/c echo {saves}>heard.txt" }, Install.Way.Play)) ran.WaitForExit(10000);
            string told0 = File.ReadAllText(heard).Trim();
            Is("the game gets the save folder the list names now: " + told0, told0 == fresh0.Replace('\\', '/') && !tested.Follow(new Library.Entry { id = "game", Tests = true, saves = "Launcher-check" }));
            File.Delete(say); File.Delete(heard); Directory.Delete(fresh0);

            // names that would leave the folder
            foreach (string name in new[] { "../out.txt", "a/../../out.txt", "/out.txt", "C:/out.txt", "a\\b", "a//b", "a/.", "", "aux /x " })
                Is("not a safe name: " + name, !Manifest.Safe(name));
            Is("a safe name", Manifest.Safe("Engine/Extras/Redist/en-us/vc_redist.x64.exe"));

            // how long a game was played
            string told = Path.Combine(root, "told"), post = Round.Outbox;
            Func<string[]> waiting = () => Directory.Exists(post) ? Directory.GetFiles(post, "*.json") : new string[0];
            Func<Dictionary<string, object>> last = () => (Dictionary<string, object>)Library.Json.DeserializeObject(File.ReadAllText(waiting().OrderBy(File.GetLastWriteTimeUtc).Last()));
            Round round = Round.Begin("game", "two", "1 1", false);
            for (int step = 0; step < 100; ++step) round.Step(1, step < 90);
            round.Step(4000, true); // the PC slept
            round = Round.Begin("game", "two", "1 1", false);
            Is("a round goes on when the launcher was away", round.open >= 60 && round.open <= 100);
            for (int step = 0; step < 200; ++step) round.Step(1, true);
            Put(told, @"Saved\played.txt", Encoding.UTF8.GetBytes("Day = 14\r\nserver = yes\r\nnonsense\r\n = x\r\n" + new string('x', 60) + " = y\r\n"));
            round.End("closed", told);
            Is("it says how long, where, and what the game says", waiting().Length == 1 && (int)last()["minutes"] >= 4 && (int)last()["minutes"] <= 5 && (bool)last()["server"] && ((Dictionary<string, object>)last()["did"]).Count == 1 && Directory.GetFiles(Path.GetDirectoryName(post), "now-*").Length == 0);
            File.Delete(waiting()[0]);
            round = Round.Begin("game", "two", "2 2", false); round.Step(1, true); round.End("closed", told); Is("opened and closed again is no round", waiting().Length == 0);
            round = Round.Begin("game", "two", "3 3", false); round.Step(1, true); round.End("crashed", ""); Is("but a crash is always told", waiting().Length == 1 && (string)last()["end"] == "crashed"); File.Delete(waiting()[0]);
            File.SetLastWriteTimeUtc(Path.Combine(told, @"Saved\played.txt"), DateTime.UtcNow.AddHours(-1));
            round = Round.Begin("game", "two", "4 4", false); for (int step = 0; step < 100; ++step) round.Step(1, false); round.End("closed", told);
            Is("words from an earlier round don't count, nor does time behind other windows", (int)last()["minutes"] == 0 && (int)last()["open"] == 2 && ((Dictionary<string, object>)last()["did"]).Count == 0); File.Delete(waiting()[0]);
            round = Round.Begin("game", "two", "5 5", false); for (int step = 0; step < 100; ++step) round.Step(1, true);
            Round.Gather(place1 => true); Is("a round that still runs is left alone", waiting().Length == 0);
            Round.Gather(place1 => false); Is("one that was cut off goes out as far as it is known", waiting().Length == 1 && (string)last()["end"] == "unknown");
            Round.Clear(); Is("switched off, everything about it is gone", !Directory.Exists(Path.GetDirectoryName(post)));

            List<Person> people = Person.Read("{\"people\":[{\"who\":\"a\",\"name\":\"\",\"played\":[],\"letters\":[]},{\"who\":\"b\",\"name\":\"=Sam\",\"played\":[{\"game\":\"river-town\",\"start\":\"2026-12-27T20:00:00.000Z\",\"minutes\":90,\"open\":95,\"server\":true,\"end\":\"crashed\",\"did\":{\"Day\":\"14\"}},{\"game\":\"river-town\",\"start\":\"2026-12-26T20:00:00.000Z\",\"minutes\":30,\"open\":30,\"end\":\"closed\"}]}]}");
            Is("the owner's list: " + people[0].Lines(id => id).First(), people[0].Lines(id => id).Single() == "river-town, 2.0 hours in 2 rounds, 1 of them on the server. It crashed once." && people[1].Name == "No name yet" && people[1].Last == DateTime.MinValue);
            string table = Person.Table(people, id => id);
            Is("and as a table, where a name is never a formula", table.Split('\n').Length == 4 && table.Contains("\"'=Sam\",\"river-town\",") && table.Contains("90,95,Server,Crashed,\"Day: 14\""));

            Is("a list from tomorrow, with things in it this launcher never heard of, still opens", Library.Read("{\"format\":1,\"tomorrow\":{\"a\":[1]},\"games\":[{\"id\":\"game\",\"name\":\"Game\",\"someday\":[{\"b\":2}],\"story\":null}]}").games.Single().name == "Game");
            Is("a thank you goes to a website or nowhere", new Library { donate = "https://ko-fi.com/x" }.Thanks && !new Library { donate = "" }.Thanks && !new Library { donate = null }.Thanks && !new Library { donate = "C:/Windows/notepad.exe" }.Thanks && !new Library { donate = "file:///c:/x.exe" }.Thanks);
            }
            if (part("friends")) {
            // the code everybody shared, and one of their own
            var all1 = new Library { salt = Convert.ToBase64String(Made(9, 16)) }; all1.locked = Library.Lock("Long Pond 27", all1.salt);
            Is("the shared code opens, however it is typed", all1.Opens(" long-pond-27") && !all1.Opens("long-pond-28") && !all1.Opens(""));
            var mine = new Settings { who = new string('a', 32) }; string site = address + "/api/";
            Action<string, int, string> say = (door, status, text) => { lock (says) says["api/" + door] = new KeyValuePair<int, string>(status, text); };
            Library locks = all1;
            Func<string, string> knock = typed => Access.Knock(site, mine, locks, Library.Tidy(typed)).Result;
            heard = ""; say("code", 200, "{\"right\":false}");
            Is("it needs no website", knock("long pond 27") == "" && mine.code == "long-pond-27" && !mine.own && heard == "");
            Is("a wrong one changes nothing: " + knock("nope"), mine.code == "long-pond-27" && !mine.own && heard.Contains("\"nope\"") && heard.Contains(mine.who));
            locks = new Library(); // no shared code any more, and the lock takes its time
            say("code", 429, "{\"right\":false}"); Is("too many: " + knock("nope"), knock("nope").StartsWith("Too many"));
            say("code", 502, "{\"right\":false}"); Is("the website is ill: " + knock("nope"), knock("nope").StartsWith("The internet"));
            say("code", 200, "<html>"); Is("something else answers", knock("nope").StartsWith("That isn't") && mine.code == "long-pond-27");
            say("code", 200, "{\"right\":true,\"games\":{\"river-town\":true},\"own\":true,\"shared\":{\"river-town\":false}}");
            Is("one of their own is kept", knock("Acorn  Bell-Cat dog eel 1234") == "" && mine.own && mine.code == "acorn-bell-cat-dog-eel-1234" && !Access.Refused(mine, "river-town") && !Access.Shared(mine, "river-town") && Access.Shared(mine, "bell-game"));
            // what the website says every ten minutes
            Func<string, bool> hears = text => { say("may", 200, text); return Access.Ask(site, mine, locks).Result; };
            Is("taken out of one game", hears("{\"games\":{\"river-town\":false},\"own\":true}") && Access.Refused(mine, "river-town") && !Access.Refused(mine, "bell-game") && mine.own);
            Is("only the number goes out", heard == "{\"who\":\"" + mine.who + "\"}");
            say("may", 502, "{\"games\":{}}"); Is("no answer, and everything stays", !Access.Ask(site, mine, locks).Result && Access.Refused(mine, "river-town"));
            say("may", 200, "null"); Is("nonsense, and everything stays", !Access.Ask(site, mine, locks).Result && Access.Refused(mine, "river-town"));
            Is("nobody there, and everything stays", Fails(() => Access.Ask("http://127.0.0.1:9/", mine, locks).Wait()) != null && Access.Refused(mine, "river-town") && mine.own);
            Is("let back in", hears("{\"games\":{\"river-town\":true},\"own\":true}") && !Access.Refused(mine, "river-town"));
            DateTime at = DateTime.UtcNow; var ended = new Access.Answer { games = new Dictionary<string, bool>() };
            Access.Hear(mine, ended, at, locks); bool still = mine.own && mine.code != ""; Access.Hear(mine, ended, at.AddMinutes(1), locks); still &= mine.own;
            Is("a code that ended is forgotten, but not at the first word of it", still && Access.Hear(mine, ended, at.AddMinutes(10), locks) && !mine.own && mine.code == "long-pond-27" && mine.ended);
            mine.own = true; mine.code = "x"; mine.doubt = 0; Access.Hear(mine, ended, at, locks); ended.own = true; Access.Hear(mine, ended, at.AddMinutes(10), locks); ended.own = false; Access.Hear(mine, ended, at.AddMinutes(20), locks);
            Is("one good word ends the doubt", mine.own);
            mine = Library.Json.Deserialize<Settings>("{\"name\":\"Sam\",\"code\":\"long-pond-27\"}"); Is("settings of an older launcher still read", mine.code == "long-pond-27" && !mine.own && mine.may.Count == 0 && Access.Shared(mine, "river-town"));

            // the changeover: a server on an older version knows only the code for everybody, so it stays beside their own
            mine = new Settings { code = "long-pond-27" }; Func<string, bool> old27 = typed => typed == "long-pond-27";
            const string acorn = "acorn-bell-cat-dog-eel-1234";
            string was = Access.For(mine, "river-town", false, old27); say("code", 200, "{\"right\":true,\"games\":{},\"own\":true,\"shared\":{\"river-town\":true}}");
            Is("their own code comes, and the one for everybody stays for a version that knows no other", knock(acorn) == "" && was == "long-pond-27" && mine.own && mine.common == "long-pond-27" && Access.For(mine, "river-town", false, old27) == "long-pond-27");
            Is("a version that knows it gets their own first, also while the one for everybody still counts", Access.For(mine, "river-town", true, old27) == acorn);
            Is("but not where the server doesn't ask who may come in yet", Access.For(mine, "bell-game", true, old27) == "long-pond-27");
            var none = new Settings { code = "long-pond-27" }; none.shared["river-town"] = true; string before1 = Access.For(none, "river-town", true, old27); none.shared["river-town"] = false;
            Is("somebody without one of their own goes on with the one for everybody, until it is switched off", before1 == "long-pond-27" && Access.For(none, "river-town", true, old27) == "" && Access.For(none, "river-town", false, old27) == "");
            Is("the owner's own comes first as well", Access.Pick(mine, "river-town", true, "me", "all") == "me" && Access.Pick(mine, "river-town", false, "me", "all") == "all" && Access.Pick(mine, "river-town", true, null, "all") == "all" && Access.Pick(none, "river-town", false, "me", "all") == "me" && Access.Pick(none, "river-town", true, null, "all") == "");
            hears("{\"games\":{},\"own\":true,\"shared\":{\"river-town\":false}}");
            Is("switched off, and nothing changes for them", Access.For(mine, "river-town", true, old27) == acorn && Access.For(mine, "river-town", false, old27) == acorn && Access.For(mine, "bell-game", false, old27) == "long-pond-27" && Access.For(mine, "bell-game", false, typed => false) == acorn);
            mine.may["river-town"] = false; mine.shared["river-town"] = true;
            Is("taken out, and there is no code for them at all", Access.For(mine, "river-town", true, old27) == "" && Access.For(mine, "river-town", false, old27) == "" && Access.For(mine, "bell-game", true, old27) != "");
            mine.may.Clear();
            Func<string, bool, Settings> forgot = (code1, salted) => { var one2 = Library.Json.Deserialize<Settings>("{\"code\":\"" + code1 + "\"}"); Access.Hear(one2, new Access.Answer { games = new Dictionary<string, bool>(), own = true }, DateTime.UtcNow, salted ? all1 : new Library()); return one2; };
            Is("a launcher of before was here and forgot whose code it is: the website knows", forgot(acorn, true).own && forgot(acorn, true).code == acorn && forgot(acorn, false).own && !forgot("long-pond-27", true).own && !forgot("", true).own);
            var late = new Settings { code = "acorn-bell-cat-dog-eel-1234", own = true }; locks = all1;
            Is("the one for everybody never pushes their own out", Access.Knock(site, late, locks, "long-pond-27").Result == "" && late.own && late.code.StartsWith("acorn") && late.common == "long-pond-27");
            Access.Hear(mine, ended, at, locks); Access.Hear(mine, ended, at.AddMinutes(10), locks);
            Is("their own ended, and what they had before is left", !mine.own && mine.ended && mine.code == "long-pond-27" && mine.common == "" && Access.For(new Settings(), "river-town", false, old27) == "");
            mine = Library.Json.Deserialize<Settings>("{\"name\":\"Sam\",\"code\":\"long-pond-27\"}");

            // what the games are told
            var town = new Library.Entry { id = "river-town", play = "-UserDir=\"{saves}/\"", join = "-UserDir=\"{saves}/\" -JoinServer -Who={who}", open = " -Open=\"{slot}\"", server = new Library.Server { name = "Long Pond", address = "x:1", asking = "x:2" } };
            string kept = town.Saves.Replace('\\', '/');
            Is("a server hears who comes, and only then", Install.How(town, Install.Way.Join, "", "abc") == "-UserDir=\"" + kept + "/\" -JoinServer -Who=abc" && Install.How(town, Install.Way.Play, "one", "abc") == "-UserDir=\"" + kept + "/\" -Open=\"one\"");
            town.host = "-UserDir=\"{saves}/\" -HostPrivate"; bool half = town.Private; town.invite = "-UserDir=\"{saves}/\" -JoinInvite -Who={who}";
            Is("a private game, hosted or joined", !half && town.Private && Install.How(town, Install.Way.Host, "", "abc") == "-UserDir=\"" + kept + "/\" -HostPrivate" && Install.How(town, Install.Way.Invite, "", "abc") == "-UserDir=\"" + kept + "/\" -JoinInvite -Who=abc");
            string slip = Path.Combine(Library.Root, @"servers\river-town-invite.txt"); Invite.Hand("river-town", " accwdm xbwcy8 2c3gmw gv4 "); string onIt = File.ReadAllText(slip); Invite.Forget("river-town"); Invite.Forget("river-town");
            Is("the invite goes in a file, as TOGETHER.md says, and is gone afterwards", onIt == "code = ACC-WDM-XBW-CY8-2C3-GMW-GV4\r\n" && !File.Exists(slip));
            var list = new Library(); list.games.Add(town); mine.Tell(list); string told1 = File.ReadAllText(Path.Combine(Library.Root, @"servers\river-town.txt"));
            mine.Tell(list, game1 => "my-own"); string told2 = File.ReadAllText(Path.Combine(Library.Root, @"servers\river-town.txt"));
            Is("each game gets the code that opens its server", told1.Contains("code = long-pond-27") && told2.Contains("code = my-own") && !told2.Contains("long-pond"));
            mine.may["river-town"] = false; mine.Tell(list, game1 => Access.For(mine, game1, false, old27)); string told3 = File.ReadAllText(Path.Combine(Library.Root, @"servers\river-town.txt")); mine.may.Clear();
            Is("and somebody who was taken out finds none in it", told3.Contains("name = Long Pond") && !told3.Contains("code =") && !told3.Contains("long-pond-27"));

            // an own server: what this PC may have, on top of what everybody may see
            Func<string, string, Library.Entry> game2 = (id2, build2) => new Library.Entry { id = id2, name = id2, build = build2, files = "private/x" };
            var open2 = new Library { format = 1 }; open2.games.Add(game2("river-town", "1")); open2.games[0].server = town.server;
            var may2 = new GameAccess.Reply { games = new List<Library.Entry> { game2("river-town", "1"), game2("just-out", "1") }, tests = new List<Library.Entry> { game2("river-town", "2"), game2("not-out-yet", "2") } };
            Library tests2 = GameAccess.Merge(open2, may2);
            Is("invited to test a game that isn't out yet, and it shows", tests2.games.Count == 2 && tests2.games.All(one2 => one2.Tests && one2.Preview && one2.Granted) && tests2.games[1].id == "not-out-yet" && !open2.games.Any(one2 => one2.id == "not-out-yet"));
            Is("what they own is theirs, with its server", open2.games.Count == 2 && open2.games.All(one2 => one2.Granted && !one2.Tests) && open2.games[0].server == town.server && open2.games[1].server == null);
            Is("no invitation, no Test", GameAccess.Merge(new Library(), new GameAccess.Reply { games = new List<Library.Entry>(), tests = new List<Library.Entry>() }) == null);

            // an old download, opened once more
            Func<string, string> numbered = number => { string made = Path.Combine(root, "launcher-" + number + ".exe"); using (var maker = new Microsoft.CSharp.CSharpCodeProvider()) maker.CompileAssemblyFromSource(new System.CodeDom.Compiler.CompilerParameters { GenerateExecutable = true, OutputAssembly = made }, "[assembly: System.Reflection.AssemblyVersion(\"" + number + "\")] class A { static void Main() { } }"); return made; };
            string older = numbered("1.9.2.0"), newer = numbered("1.10.0.0"), broken = Path.Combine(root, "launcher-broken.exe"); File.WriteAllText(broken, "MZ");
            Is("a newer launcher is never replaced by an older one", File.Exists(older) && Library.Later(newer, older));
            Is("but an older one, the same one, a broken one and none are", !Library.Later(older, newer) && !Library.Later(newer, newer) && !Library.Later(broken, older) && !Library.Later(Path.Combine(root, "nobody.exe"), older));

            // what a new game needs from the list, and nothing else
            var fresh1 = Library.Read("{\"format\":1,\"games\":[{\"id\":\"new-game\",\"name\":\"New Game\",\"letter\":\"N\",\"price\":{\"amount\":500,\"currency\":\"usd\"},\"picture\":\"{home}/pictures/new-game-1.jpg\"}]}").games.Single();
            Is("a game this launcher never heard of brings all it needs: " + fresh1.price.Words, fresh1.price.Words == "$5 USD" && new Library.Cost { amount = 1250, currency = "eur" }.Words == "12.50 EUR" && new Library.Cost { amount = 500, currency = "jpy" }.Words == "500 JPY" && new Library.Cost { amount = 50000, currency = "isk" }.Words == "500 ISK" && fresh1.letter == "N" && fresh1.pipe == "" && !fresh1.Private && !fresh1.Offered);
            Is("the names come from the owner's file", Brand.Name != "" && Brand.Header("Owner") == "X-" + Brand.Word + "-Owner" && Brand.Ticket == Brand.Word.ToUpperInvariant() + "_LAUNCH");

            // the owner's page: who somebody is on all of their PCs, and what they may do
            string sample = "{\"people\":[{\"who\":\"a\",\"name\":\"Maxi\",\"played\":[{\"game\":\"river-town\",\"start\":\"2026-12-26T18:00:00Z\",\"minutes\":30}]},{\"who\":\"b\",\"name\":\"\",\"played\":[{\"game\":\"river-town-test\",\"start\":\"2026-12-27T18:00:00Z\",\"minutes\":5}]},{\"who\":\"c\",\"name\":\"Pat\",\"played\":[{\"game\":\"bell-game\",\"start\":\"2026-12-25T18:00:00Z\",\"minutes\":5}]}],"
                + "\"access\":{\"games\":{\"river-town\":{\"open\":false,\"shared\":true}},\"servers\":{\"river-town\":true},\"people\":[{\"id\":\"1\",\"name\":\"Uncle Max\",\"who\":[\"a\",\"b\"],\"games\":{\"river-town\":\"in\",\"bell-game\":\"out\"},\"own\":true,\"used\":{\"a\":\"2026-12-26T17:00:00Z\",\"b\":\"2026-12-27T17:00:00Z\"}},{\"id\":\"2\",\"name\":\"Rose\",\"someday\":1}]}}";
            Rules rules = Rules.Read(sample); List<Friend> friends = Friend.All(Person.Read(sample), rules);
            Friend joe = friends.Single(each => each.Name == "Uncle Max"), rose = friends.Single(each => each.Name == "Rose"), pat = friends.Single(each => each.Name == "Pat");
            Is("two PCs are one person", friends.Count == 3 && joe.Called == "Maxi" && joe.Rounds("river-town").Sum(each => each.minutes) == 35 && joe.Codes == 2);
            Is("who may play what", joe.At("river-town", rules) == Friend.Door.In && joe.At("bell-game", rules) == Friend.Door.Out && joe.At("sea-game", rules) == Friend.Door.Open && rose.At("river-town", rules) == Friend.Door.Shut && !pat.May("river-town", rules) && pat.May("bell-game", rules));
            Is("each game shows who has to do with it", joe.Here("bell-game", rules) && !rose.Here("river-town", rules) && pat.Here("bell-game", rules) && !pat.Here("river-town", rules));
            Is("an older website knows no such list", Rules.Read("{\"people\":[]}") == null && Friend.All(Person.Read(sample), null).Count == 3 && pat.At("river-town", null) == Friend.Door.Open);
            Is("a game nobody decided about is open, its shared code is not", rules.For("sea-game").open && !rules.For("sea-game").shared && rules.Reads("river-town") && !rules.Reads("bell-game"));
            var knows = new Library.Entry { id = "river-town", server = new Library.Server { name = "Long Pond", address = "x:1" } }; Func<bool, bool, bool, bool> old = (codes, reads, shared) => { knows.has = codes ? new List<string> { "codes" } : new List<string>(); var one3 = new Rules(); one3.games["river-town"] = new Rules.Rule { shared = shared }; if (reads) one3.servers["river-town"] = true; return one3.Old(knows); };
            Is("somebody who was taken out still gets in with the code for everybody: while it is on, while no version knows another, while the server doesn't read the list", old(true, true, true) && old(false, true, true) && old(false, true, false) && old(true, false, false) && !old(true, true, false));
            knows.has = new List<string>(); bool locks1 = Rules.Locks(knows); knows.has.Add("codes"); bool locks2 = Rules.Locks(knows);
            Is("only people who were let in: not while that would lock out everybody", locks1 && !locks2 && !Rules.Locks(new Library.Entry { id = "bell-game" }));

            // each game brings its letter along in the list
            Invite.Learn(new[] { new Library.Entry { id = "river-town", letter = "C" }, new Library.Entry { id = "bell-game", letter = "B" }, new Library.Entry { id = "sea-game", letter = "P" }, new Library.Entry { id = "solo" } });
            Is("letters come from the list", Invite.Games.Count == 3 && Invite.Games['B'] == "bell-game");
            // the invite code of a private game: the examples from TOGETHER.md, which the games test against as well
            Func<string, byte[]> hex = text => Enumerable.Range(0, text.Length / 2).Select(at1 => Convert.ToByte(text.Substring(at1 * 2, 2), 16)).ToArray();
            string page = File.ReadAllText(Environment.GetEnvironmentVariable("TOGETHER")); // check.ps1 says where it is
            foreach (string line in new[] { "C 203.0.113.7 7777 0123456789 ACC-WDM-XBW-CY8-2C3-GMW-GV4", "B 198.51.100.23 7779 c0ffee4711 ABC-NEA-8AY-UMC-25Z-VDU-CN6", "P 192.0.2.200 50123 ffffffffff APC-B4T-Z63-BNR-CB9-EDG-G2H", "C 0.0.0.0 7777 5eed5eed5e AC2-222-222-CFF-A6H-M8D-4M2" })
            {
                string[] one1 = line.Split(' ');
                Invite.Read read = Invite.From(" " + one1[4].ToLowerInvariant().Replace('-', ' ') + "\r\n");
                Is("invite " + one1[4], Invite.Write(one1[0][0], one1[1].Split('.').Select(byte.Parse).ToArray(), int.Parse(one1[2]), hex(one1[3])) == one1[4] && read.Wrong == "" && read.Game == Invite.Games[one1[0][0]] && read.Address == one1[1] && read.Port == int.Parse(one1[2]) && read.Secret.SequenceEqual(hex(one1[3])) && page.Contains("`" + one1[4] + "`") && page.Contains(one1[1] + ", " + one1[2]) && page.Contains("`" + one1[3] + "`"));
            }
            string code = Invite.Tidy("ACC-WDM-XBW-CY8-2C3-GMW-GV4"); int missed = 0;
            for (int at1 = 0; at1 < code.Length; ++at1)
            {
                foreach (char other in Invite.Symbols) if (other != code[at1] && Invite.From(code.Substring(0, at1) + other + code.Substring(at1 + 1)).Wrong == "") ++missed;
                for (int at2 = at1 + 1; at2 < code.Length; ++at2) if (code[at1] != code[at2]) { char[] swapped = code.ToCharArray(); swapped[at1] = code[at2]; swapped[at2] = code[at1]; if (Invite.From(new string(swapped)).Wrong == "") ++missed; }
            }
            Is("any one wrong symbol, and any two that changed places, are noticed", missed == 0);
            Is("a code that isn't one says so: " + Invite.From("maple-river-42").Wrong, new[] { "", null, "A", "ACC-WDM", "ACC-WDM-XBW-CY8-2C3-GMW", "maple-river-42", "0OI1L", code + "2" }.All(text => Invite.From(text).Wrong == Invite.Mistake));
            Is("one from a later version: " + Invite.From("BCC-WDM-XBW-CY8-2C3-GMW-GV5").Wrong, Invite.From("BCC-WDM-XBW-CY8-2C3-GMW-GV5").Wrong.Contains("newer version") && page.Contains("`BCC-WDM-XBW-CY8-2C3-GMW-GV5`") && Invite.From("ACC-WDM-XBW-CY8-2C3-GMW-GV5").Wrong == Invite.Mistake);
            var random = new Random(5); bool all2 = true;
            for (int turn = 0; turn < 2000; ++turn)
            {
                byte[] where = new byte[4], secret = new byte[5]; random.NextBytes(where); random.NextBytes(secret); int port = random.Next(1, 65536);
                Invite.Read read = Invite.From(Invite.Write("CBP"[turn % 3], where, port, secret));
                all2 &= read.Wrong == "" && read.Address == string.Join(".", where) && read.Port == port && read.Secret.SequenceEqual(secret);
            }
            Is("two thousand made at random come back as they were", all2);

            // signing in with itch.io
            string whole = SignedIn("code=once%2B1", true);
            Is("itch.io: the code goes to the owner's server, and nobody else is heard", whole.StartsWith("linked ") && whole.Contains("\"code\":\"once+1\"") && whole.Contains("\"action\":\"itch-login\"") && whole.Contains("\"move\":false"));
            Is("itch.io: a no asks nobody, and silence ends by itself", SignedIn("error=access_denied", false) == "cancelled " && SignedIn(null, false) == "TimeoutException");
            Is("itch.io: only its own pages open", Itch.Page("https://river.itch.io/river-town") && !new[] { "http://river.itch.io/x", "https://itch.io.example.com/x", "https://river.itch.io.example.com/", "https://a@river.itch.io/x", "file:///c:/x", "", null }.Any(Itch.Page));
            Itch.Save("first"); Itch.Save("second"); string held = Itch.Load(); bool plain = File.ReadAllText(Path.Combine(Library.Root, "itch.dat")).Contains("second"); Itch.Save(null);
            Is("itch.io: the sign-in is kept for this user only, and gone after a sign-out", held == "second" && !plain && Itch.Load() == null);

            // how a server stands
            const string Old = "20261226-000000-aaaaaaa", New = "20261227-000000-aaaaaaa";
            DateTime noon = new DateTime(2026, 12, 27, 12, 0, 0);
            Func<string, Server.State> reply = text => { var state = new Server.State { Asked = true }; Server.Hear(text, "AB", state, "river-town"); return state; };
            Func<Server.State, double, string, string> stands = (state, ago, had) => Server.Say(state, New, noon.AddMinutes(-ago), had, noon, false, true).Word;
            Is("open", stands(reply("river-town open|AB|a|b|" + New + "|c|2|d|e"), 0, New) == "Open, 2 playing" && stands(reply("river-town open|AB|a|b|" + New + "|c|0|d|e"), 0, New) == "Open, nobody there yet");
            Is("full, once a server says how many fit", stands(reply("river-town open|AB|a|b|" + New + "|c|8|d|e|8"), 0, New) == "Full, 8 playing" && stands(reply("river-town open|AB|a|b|" + New + "|c|7|d|e|8"), 0, New) == "Open, 7 playing");
            Is("updating, before and while it is away", stands(reply("river-town open|AB|a|b|" + Old + "|c|2|d|e"), 0, Old) == "Updating" && stands(new Server.State { Asked = true }, 3, Old) == "Updating" && stands(new Server.State { Asked = true }, 30, Old) == "Closed");
            Is("different version", Server.Say(reply("river-town open|AB|a|b|" + New + "|c|2|d|e"), Old, noon, New, noon, false, true).Word == "Different version");
            Is("starting, closed, looking", stands(new Server.State { Asked = true }, 1, New) == "Starting" && stands(new Server.State { Asked = true }, 5, New) == "Closed" && Server.Say(new Server.State(), New, DateTime.MinValue, "", noon, false, true).Word == "Looking");
            Is("not let in comes first, and without internet nobody blames the server", Server.Say(reply("river-town open|AB|a|b|" + New + "|c|2|d|e"), New, noon, New, noon, true, true).Word == "Not let in" && Server.Say(new Server.State { Asked = true }, New, noon, New, noon, false, false).Word == "No internet");
            string party = Invite.Write('B', new byte[] { 192, 168, 5, 6 }, 32222, new byte[] { 1, 2, 3, 4, 5 });
            var hostInfo = new System.Diagnostics.ProcessStartInfo { Arguments = "-MULTIHOME={interface} -Port={port}" };
            var guestInfo = new System.Diagnostics.ProcessStartInfo { Arguments = "{friend}" };
            var bell = new Library.Entry { id = "bell-game", name = "Bell Game", pipe = "JOIN1", build = New };
            string hostKey = Session.Prepare(hostInfo, bell, Install.Way.Host, party);
            string guestKey = Session.Prepare(guestInfo, bell, Install.Way.Invite, party.ToLowerInvariant());
            Is("a game with a pipe shares the session only through a pipe", hostKey == guestKey && guestKey.Length == 70 &&
                hostInfo.RedirectStandardInput && guestInfo.RedirectStandardInput && hostInfo.Arguments == "-MULTIHOME=192.168.5.6 -Port=32222" &&
                guestInfo.Arguments == "192.168.5.6:32222");
            bell.Tests = true;
            Is("different channels cannot meet", guestKey != Session.Prepare(guestInfo, bell, Install.Way.Invite, party));
            Is("no public or loopback address for it", !Session.PrivateAddress(System.Net.IPAddress.Loopback, false) &&
                !Session.PrivateAddress(System.Net.IPAddress.Parse("203.0.113.5"), true));
            var otherGame = new Server.State();
            Is("each server answers only its game", !Server.Hear("river-town open|AB|a|b|1|c|2|d|e", "AB", otherGame, "bell-game")
                && Server.Hear("bell-game open|AB|a|b|1|c|2|d|e|6", "AB", otherGame, "bell-game") && otherGame.Most == 6);
            var entry = new Library.Entry { server = new Library.Server { address = "test" } };
            bool missing = entry.Dedicated;
            entry.join = "-JoinServer";
            Is("server and game must both support joining", !missing && entry.Dedicated && !entry.Private);
            Is("somebody else's answer doesn't count", !reply("river-town open|CD|a|b|" + New + "|c|2|d|e").Open && !reply("hello").Open);
            }
        }
        finally { place.Stop(); }
        Console.WriteLine(bad == 0 ? "All " + all + " passed" : bad + " of " + all + " FAILED");
        return bad == 0 ? 0 : 1;
    }
}
