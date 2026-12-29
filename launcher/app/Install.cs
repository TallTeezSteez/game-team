using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;

/// Puts versions on this PC. A new version is built up beside the old one, from what this PC already has and what it has to fetch, and only
/// takes its place when every piece is there and right. Whatever goes wrong on the way, the old version stays and can be played.
sealed class Install
{
    internal readonly string Id;
    string saves; // where the game keeps them
    internal Install(string id, string saves) { Id = id; this.saves = saves; }
    internal Install(Library.Entry game) : this(game.Place, game.Saves) { parts = game.parts ?? parts; }
    List<string> parts = new List<string>();

    /// The list may give a game another folder for its saves while the launcher is open. True: it did.
    internal bool Follow(Library.Entry game)
    {
        bool moved = saves != game.Saves;
        saves = game.Saves;
        parts = game.parts ?? new List<string>();
        return moved;
    }

    /// The files and folders of this game among the saves. The folder may hold other programs' things as well: on a build PC it does.
    IEnumerable<string> Own()
    {
        var all = new List<string>();
        if (!Directory.Exists(saves)) return all;
        foreach (string one in parts)
        {
            if (one.TrimStart('*') == "" || one.Contains("..") || one.IndexOfAny(new[] { '/', '\\', ':', '?' }) >= 0) continue;
            all.AddRange(Directory.GetFileSystemEntries(saves, one));
        }
        return all;
    }

    internal bool Saved { get { return Directory.Exists(Path.Combine(saves, "Saved")) || Own().Any(); } }

    internal string Folder { get { return Path.Combine(Settings.Now.Games, Id); } }
    string Next { get { return Folder + ".next"; } }
    string Before { get { return Folder + ".before"; } }
    static readonly string List = Brand.Word.ToLowerInvariant() + "-files.txt", Journal = Brand.Word.ToLowerInvariant() + "-journal.txt";

    internal bool Ready { get { return File.Exists(Path.Combine(Folder, List)); } }
    internal string Build
    {
        get
        {
            try { foreach (string line in File.ReadLines(Path.Combine(Folder, List)).Take(6)) if (line.StartsWith("build ")) return line.Substring(6); }
            catch (IOException) { }
            return "";
        }
    }

    // ---- how far it is, for the window
    internal string Doing = "";
    internal long Wanted, Came;
    long speedBytes; int speedFrom;
    internal double Speed; // bytes a second
    internal volatile bool Stop;

    void Count(int bytes)
    {
        Interlocked.Add(ref Came, bytes);
        Interlocked.Add(ref speedBytes, bytes);
        int now = Environment.TickCount, since = now - speedFrom;
        if (since > 1500)
        {
            speedFrom = now;
            double fresh = Math.Max(0, Interlocked.Exchange(ref speedBytes, 0)) * 1000.0 / since;
            Speed = Speed <= 0 ? fresh : Speed * 0.6 + fresh * 0.4;
        }
    }

    sealed class Place { internal string File; internal long At; internal int Piece; }

    /// Fetches this version. Goes on where it was cut off the last time.
    Library.Entry grant;
    Library.Keys keys;
    internal void Get(Library.Entry offer, Library.Keys owner = null)
    {
        grant = offer.Granted ? offer : null;
        keys = owner;
        Stop = false; Speed = 0; Came = 0; Wanted = 0; speedFrom = Environment.TickCount; speedBytes = 0;
        Repair();
        Doing = "Looking what is new";
        string text = Again(() => (grant == null ? Net.Text(offer.files) : GameAccess.Manifest(grant, keys)).GetAwaiter().GetResult());
        byte[] raw = System.Text.Encoding.UTF8.GetBytes(text);
        if (Pieces.Digest(raw, 0, raw.Length) != offer.sha256) throw new IOException("The list of files arrived damaged. Try again");
        Manifest wanted = Manifest.Read(new StringReader(text));
        if (wanted.Game != offer.id || wanted.Build != offer.build) throw new IOException("The list of files belongs to something else");
        Manifest have = Ready ? Manifest.Load(Path.Combine(Folder, List)) : new Manifest();
        Fetch(wanted, have);
    }

    /// Looks at every file of the installed version, and fetches what isn't right.
    internal void Check(Action<double> show, Library.Entry access = null, Library.Keys owner = null)
    {
        grant = access;
        keys = owner;
        Stop = false; Speed = 0; Came = 0; Wanted = 0;
        Manifest have = Manifest.Load(Path.Combine(Folder, List));
        Doing = "Checking every file";
        var bad = new List<Place>();
        long done = 0, all = Math.Max(1, have.Total);
        foreach (Manifest.Filed file in have.Files) bad.AddRange(Wrong(have, file, Path.Combine(Folder, file.Path), bytes => show((double)(done += bytes) / all)));
        if (bad.Count == 0) return;
        foreach (var file in bad.GroupBy(one => one.File)) // written anew: another version may share this very file
        {
            string path = Path.Combine(Folder, file.Key), copy = path + ".mending";
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            if (File.Exists(path)) File.Copy(path, copy, true); else File.WriteAllBytes(copy, new byte[0]);
            using (var stream = new FileStream(copy, FileMode.Open)) stream.SetLength(have.Files.First(one => one.Path == file.Key).Size);
        }
        Doing = "Mending the game";
        Download(have, bad, (place, bytes) => Put(Path.Combine(Folder, place.File) + ".mending", place.At, bytes));
        foreach (string file in bad.Select(one => one.File).Distinct())
        {
            string path = Path.Combine(Folder, file);
            if (File.Exists(path)) File.Delete(path);
            File.Move(path + ".mending", path);
        }
    }

    static IEnumerable<Place> Wrong(Manifest of, Manifest.Filed file, string path, Action<long> looked)
    {
        var bad = new List<Place>();
        var info = new FileInfo(path);
        long at = 0;
        using (FileStream stream = info.Exists ? new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20, FileOptions.SequentialScan) : null)
        {
            var block = new byte[Pieces.Most];
            foreach (int index in file.Pieces)
            {
                Manifest.Piece piece = of.All[index];
                int count = 0;
                if (stream != null) for (int part; count < piece.Size && (part = stream.Read(block, count, piece.Size - count)) > 0;) count += part;
                if (count != piece.Size || Pieces.Digest(block, 0, count) != piece.Digest) bad.Add(new Place { File = file.Path, At = at, Piece = index });
                at += piece.Size;
                looked(piece.Size);
            }
        }
        if (bad.Count == 0 && file.Pieces.Length > 0 && info.Length != file.Size) bad.Add(new Place { File = file.Path, At = 0, Piece = file.Pieces[0] }); // something hangs on its end
        return bad;
    }

    void Fetch(Manifest wanted, Manifest have)
    {
        string journal = Path.Combine(Next, Journal), list = Path.Combine(Next, List);
        // What stands in the folder beside belongs to this same version? Then go on with it
        var done = new HashSet<string>();
        if (File.Exists(journal) && File.Exists(list) && Pieces.Digest(list) == Mark(wanted)) foreach (string line in File.ReadAllLines(journal)) done.Add(line);
        else { Clear(Next); Directory.CreateDirectory(Next); wanted.Save(list); }

        var mine = new Dictionary<string, string>();
        foreach (Manifest.Filed one in have.Files) mine[one.Path + "|" + one.Mark(have)] = one.Path;
        var linked = new List<Manifest.Filed>();
        var open = new List<Place>();
        long room = 0;
        foreach (Manifest.Filed file in wanted.Files)
        {
            string path = Path.Combine(Next, file.Path);
            if (mine.ContainsKey(file.Path + "|" + file.Mark(wanted)) && File.Exists(Path.Combine(Folder, file.Path)) && new FileInfo(Path.Combine(Folder, file.Path)).Length == file.Size) { linked.Add(file); continue; }
            if (!File.Exists(path) || new FileInfo(path).Length != file.Size) { room += file.Size; done.RemoveWhere(one => one.StartsWith(file.Path + "|")); }
            else if (done.Count > 0)
            {
                // A PC that lost its power may not have written everything it said it had
                var bad = new HashSet<long>(Wrong(wanted, file, path, bytes => { }).Select(one => one.At));
                done.RemoveWhere(one => one.StartsWith(file.Path + "|") && bad.Contains(long.Parse(one.Substring(file.Path.Length + 1))));
            }
            long at = 0;
            foreach (int index in file.Pieces)
            {
                if (!done.Contains(file.Path + "|" + at)) open.Add(new Place { File = file.Path, At = at, Piece = index });
                at += wanted.All[index].Size;
            }
        }
        Space(room + (200L << 20));
        foreach (Manifest.Filed file in wanted.Files.Except(linked))
        {
            string path = Path.Combine(Next, file.Path);
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            using (var stream = new FileStream(path, FileMode.OpenOrCreate)) if (stream.Length != file.Size) stream.SetLength(file.Size);
        }

        // First what this PC already has, out of the version that is being played
        var here = new Dictionary<string, Place>();
        foreach (Manifest.Filed file in have.Files)
        {
            long at = 0;
            foreach (int index in file.Pieces)
            {
                here[have.All[index].Digest] = new Place { File = file.Path, At = at, Piece = index };
                at += have.All[index].Size;
            }
        }
        using (var notes = new StreamWriter(journal, true) { AutoFlush = true })
        {
            Action<Place, byte[]> put = (place, bytes) =>
            {
                Put(Path.Combine(Next, place.File), place.At, bytes);
                lock (notes) notes.WriteLine(place.File + "|" + place.At);
            };
            Doing = "Getting ready";
            var missing = new List<Place>();
            foreach (Place place in open)
            {
                if (Stop) throw new OperationCanceledException();
                Place old;
                byte[] bytes = here.TryGetValue(wanted.All[place.Piece].Digest, out old) ? Own(old, wanted.All[place.Piece]) : null;
                if (bytes != null) put(place, bytes); else missing.Add(place);
            }
            Doing = Ready ? "Getting the new version" : "Downloading";
            Download(wanted, missing, put);
        }

        Doing = "Finishing";
        foreach (Manifest.Filed file in linked) // the same file under a second name: no copy, no time
        {
            string from = Path.Combine(Folder, file.Path), path = Path.Combine(Next, file.Path);
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            if (File.Exists(path)) File.Delete(path);
            if (!CreateHardLink(path, from, IntPtr.Zero)) File.Copy(from, path);
        }
        // Only what belongs to this version comes along
        var known = new HashSet<string>(wanted.Files.Select(one => Path.Combine(Next, one.Path.Replace('/', '\\'))), StringComparer.OrdinalIgnoreCase) { list, journal };
        foreach (string file in Directory.GetFiles(Next, "*", SearchOption.AllDirectories)) if (!known.Contains(file)) File.Delete(file);
        if (Running(Id) != null) throw new IOException("Close the game to get the new version");
        Keep(Build);
        File.Delete(journal);
        Clear(Before);
        if (Directory.Exists(Folder)) Patient(() => Directory.Move(Folder, Before));
        try { Patient(() => Directory.Move(Next, Folder)); }
        catch
        {
            if (Directory.Exists(Before) && !Directory.Exists(Folder)) Directory.Move(Before, Folder);
            throw;
        }
        try { Clear(Before); } catch (IOException) { } catch (UnauthorizedAccessException) { } // the next update does it
    }

    static string Mark(Manifest of)
    {
        using (var words = new StringWriter())
        {
            of.Write(words);
            byte[] raw = System.Text.Encoding.UTF8.GetBytes(words.ToString());
            return Pieces.Digest(raw, 0, raw.Length);
        }
    }

    byte[] Own(Place from, Manifest.Piece wanted)
    {
        try
        {
            var bytes = new byte[wanted.Size];
            using (var stream = new FileStream(Path.Combine(Folder, from.File), FileMode.Open, FileAccess.Read, FileShare.Read, 4096))
            {
                stream.Position = from.At;
                for (int have = 0, part; have < bytes.Length; have += part) if ((part = stream.Read(bytes, have, bytes.Length - have)) == 0) return null;
            }
            return Pieces.Digest(bytes, 0, bytes.Length) == wanted.Digest ? bytes : null;
        }
        catch (IOException) { return null; }
    }

    static void Put(string path, long at, byte[] bytes)
    {
        using (var stream = new FileStream(path, FileMode.Open, FileAccess.Write, FileShare.ReadWrite, 4096))
        {
            stream.Position = at;
            stream.Write(bytes, 0, bytes.Length);
        }
    }

    const int Block = 12 << 20, Lines = 4;

    /// Pieces that lie next to each other come in one go, four such goes at a time.
    void Download(Manifest of, List<Place> places, Action<Place, byte[]> put)
    {
        var where = places.GroupBy(one => one.Piece).ToDictionary(one => one.Key, one => one.ToList());
        var goes = new List<List<int>>();
        foreach (int index in where.Keys.OrderBy(one => of.All[one].Pack).ThenBy(one => of.All[one].At))
        {
            Manifest.Piece piece = of.All[index];
            List<int> last = goes.LastOrDefault();
            Manifest.Piece end = last == null ? null : of.All[last[last.Count - 1]];
            if (end != null && end.Pack == piece.Pack && end.At + end.Stored == piece.At && piece.At + piece.Stored - of.All[last[0]].At <= Block) last.Add(index);
            else goes.Add(new List<int> { index });
        }
        Wanted = where.Keys.Sum(one => (long)of.All[one].Stored);
        Came = 0;
        var trouble = new Exception[1];
        Parallel.ForEach(goes, new ParallelOptions { MaxDegreeOfParallelism = Lines }, (go, state) =>
        {
            if (Stop || trouble[0] != null) { state.Stop(); return; }
            try
            {
                Manifest.Piece end = of.All[go[go.Count - 1]];
                int next = 0; // the first piece that isn't on the disk yet. A second try begins there
                Again(() =>
                {
                    long start = of.All[go[next]].At;
                    int told = 0;
                    try
                    {
                        Net.Part(of.Packs[end.Pack], start, (int)(end.At + end.Stored - start), (block, have) =>
                        {
                            Count(have - told);
                            told = have;
                            for (; next < go.Count && of.All[go[next]].At + of.All[go[next]].Stored - start <= have; ++next)
                            {
                                Manifest.Piece piece = of.All[go[next]];
                                byte[] whole;
                                try { whole = Pieces.Open(block, (int)(piece.At - start), piece.Stored, piece.Size, piece.Pressed); }
                                catch (InvalidDataException) { whole = null; }
                                if (whole == null || Pieces.Digest(whole, 0, whole.Length) != piece.Digest) throw new IOException("A part arrived damaged");
                                foreach (Place place in where[go[next]]) put(place, whole);
                            }
                        }, () => Stop || trouble[0] != null, grant, keys);
                    }
                    catch
                    {
                        Count(-(int)(told - (next < go.Count ? of.All[go[next]].At - start : told))); // what is fetched once more doesn't count
                        throw;
                    }
                    return true;
                });
            }
            catch (Exception problem) { lock (trouble) trouble[0] = trouble[0] ?? problem; }
        });
        if (Stop) throw new OperationCanceledException();
        if (trouble[0] != null) throw trouble[0];
    }

    internal static int Rest = 100; // checks don't want to sit through it

    /// The internet at home hiccups. Five tries, each after a longer rest.
    T Again<T>(Func<T> work)
    {
        for (int turn = 1; ; ++turn)
        {
            try { return work(); }
            catch (OperationCanceledException) { throw; }
            catch (Exception problem)
            {
                bool full = problem is IOException && ((uint)problem.HResult & 0xFFFF) == 112;
                if (!(problem is IOException || problem is WebException || problem is System.Net.Http.HttpRequestException || problem is TaskCanceledException) || problem is GoneException || full || turn == 5) throw;
                for (int wait = 0; wait < turn * turn * 10 && !Stop; ++wait) Thread.Sleep(Rest);
                if (Stop) throw new OperationCanceledException();
            }
        }
    }

    /// A virus scanner likes to hold a new folder for a moment.
    static void Patient(Action work)
    {
        for (int turn = 1; ; ++turn)
        {
            try { work(); return; }
            catch (Exception problem)
            {
                if (!(problem is IOException || problem is UnauthorizedAccessException)) throw;
                if (turn == 12) throw new IOException("Another program holds the game's folder. Close windows that show it, or restart the PC, then try again", problem);
                Thread.Sleep(turn * Rest * 3 / 2);
            }
        }
    }

    static void Clear(string folder) { if (Directory.Exists(folder)) Patient(() => { if (Directory.Exists(folder)) Directory.Delete(folder, true); }); }

    /// The last step was cut off: the old version is still there under its other name.
    internal void Repair() { if (!Directory.Exists(Folder) && File.Exists(Path.Combine(Before, List))) Directory.Move(Before, Folder); }

    /// Something of it lies on this PC: a whole game, or half a download.
    internal bool Any { get { return Directory.Exists(Folder) || Directory.Exists(Next) || Directory.Exists(Before); } }

    /// Takes the saves away as well, into the Recycle Bin. Only what the game and this launcher put there: a test version shares the folder with other programs of ours.
    internal void Forget()
    {
        foreach (string one in Own().Concat(new[] { Path.Combine(saves, "Saved"), Path.Combine(saves, "Before updates") }))
        {
            string it = one;
            Patient(() =>
            {
                if (Directory.Exists(it)) Microsoft.VisualBasic.FileIO.FileSystem.DeleteDirectory(it, Microsoft.VisualBasic.FileIO.UIOption.OnlyErrorDialogs, Microsoft.VisualBasic.FileIO.RecycleOption.SendToRecycleBin);
                else if (File.Exists(it)) Microsoft.VisualBasic.FileIO.FileSystem.DeleteFile(it, Microsoft.VisualBasic.FileIO.UIOption.OnlyErrorDialogs, Microsoft.VisualBasic.FileIO.RecycleOption.SendToRecycleBin);
            });
        }
        if (Directory.Exists(saves)) Directory.CreateDirectory(Path.Combine(saves, "Saved")); // so an older launcher's saves aren't brought over a second time
    }

    /// Takes the game away and leaves the saves.
    internal void Remove()
    {
        if (Running(Id) != null) throw new IOException("Close the game first");
        Clear(Folder); Clear(Next); Clear(Before);
    }

    void Space(long bytes)
    {
        Directory.CreateDirectory(Settings.Now.Games);
        var drive = new DriveInfo(Path.GetPathRoot(Path.GetFullPath(Settings.Now.Games)));
        if (drive.AvailableFreeSpace < bytes) throw new IOException(string.Format("There isn't enough room. Free up {0} GB on drive {1}", Math.Max(1, (bytes - drive.AvailableFreeSpace >> 30) + 1), drive.Name.TrimEnd('\\')));
    }

    // ------------------------------------------------------------------------------------------------ saves

    /// A new version may write saves in a new way. So they are copied first. No copy, no update.
    void Keep(string build)
    {
        string games = Path.Combine(saves, @"Saved\SaveGames"), kept = Path.Combine(saves, "Before updates");
        var all = new Dictionary<string, string>(); // each file, and its name in the copy
        if (Directory.Exists(games)) foreach (string file in Directory.GetFiles(games, "*", SearchOption.AllDirectories)) all[file] = file.Substring(games.Length + 1);
        foreach (string one in Own())
        {
            if (File.Exists(one)) all[one] = Path.GetFileName(one);
            else foreach (string file in Directory.GetFiles(one, "*", SearchOption.AllDirectories)) all[file] = file.Substring(saves.TrimEnd('\\').Length + 1);
        }
        if (build == "" || all.Count == 0) return;
        string copy = Path.Combine(kept, build), part = copy + ".part";
        try
        {
            Clear(part);
            foreach (KeyValuePair<string, string> file in all)
            {
                string target = Path.Combine(part, file.Value);
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                File.Copy(file.Key, target);
            }
            Clear(copy);
            Directory.Move(part, copy);
        }
        catch (Exception problem)
        {
            if (problem is IOException || problem is UnauthorizedAccessException) throw new IOException("Couldn't copy your saves, so the new version waits", problem);
            throw;
        }
        foreach (string old in Directory.GetDirectories(kept).OrderByDescending(one => Directory.GetCreationTimeUtc(one)).Skip(5))
        {
            try { Directory.Delete(old, true); } catch (IOException) { } catch (UnauthorizedAccessException) { }
        }
    }

    // ------------------------------------------------------------------------------------------------ playing

    /// The program each game starts, so nobody has to look through everything that runs.
    internal static readonly Dictionary<string, string> Programs = new Dictionary<string, string>();

    internal static Process Running(string id)
    {
        string inside = Path.Combine(Settings.Now.Games, id) + "\\", program;
        if (!Programs.TryGetValue(id, out program)) return null;
        foreach (Process one in Process.GetProcessesByName(Path.GetFileNameWithoutExtension(program)))
        {
            try { if (one.MainModule.FileName.StartsWith(inside, StringComparison.OrdinalIgnoreCase)) return one; }
            catch (Exception) { } // it ends just now
        }
        return null;
    }

    /// What a game is told when it starts. {who} is the number this launcher made up for itself, so a server knows who was taken out.
    internal static string How(Library.Entry game, Way way, string slot, string who)
    {
        // The owner's Test version has a server of its own. Its file has another name than the Official one, so it is told which. Only where it lies, nothing out of it
        string serverFile = game.Tests && !game.Preview && game.Dedicated ? " -LauncherServer=\"" + Path.Combine(Library.Root, "servers", game.Place + ".txt").Replace('\\', '/') + "\"" : "";
        return (way == Way.Join ? game.join : way == Way.Host ? game.host : way == Way.Invite ? game.invite : slot != "" ? game.play + game.open.Replace("{slot}", slot) : game.play).Replace("{saves}", game.Saves.Replace('\\', '/')).Replace("{who}", who) + serverFile;
    }

    /// Alone, onto the friends' server, or to host or join a private game
    internal enum Way { Play, Join, Host, Invite }

    internal Process Start(Library.Entry game, Way way, string slot = "", string ticket = null, string session = "", string door = "")
    {
        string exe = Path.Combine(Folder, game.exe.Replace('/', '\\'));
        if (!File.Exists(exe)) throw new IOException("The game's program is missing. Your virus scanner may have taken it. Choose \"Check the files\" in the settings");
        if (game.Shared) throw new IOException("This Test version would write into your Official saves. Send it once more with launcher.py test, it says what is missing");
        Follow(game); // the game gets the folder the window shows, and no other
        Bring(game);
        Directory.CreateDirectory(saves);
        var how = new ProcessStartInfo(exe, How(game, way, slot, Settings.Now.Who)) { WorkingDirectory = Path.GetDirectoryName(exe), UseShellExecute = false };
        if (game.Granted && string.IsNullOrEmpty(ticket)) throw new IOException("Open this game from your library.");
        if (!string.IsNullOrEmpty(ticket)) how.EnvironmentVariables[Brand.Ticket] = ticket;
        if (!string.IsNullOrEmpty(ticket) && door != "") how.EnvironmentVariables[Brand.Door] = door;
        if (game.pipe != "" && (way == Way.Host || way == Way.Invite))
            return Session.Start(how, game, way, session);
        return Process.Start(how);
    }

    /// Somebody who played with an older launcher finds their saves here too. They are copied, and the old ones stay where they are.
    static void Bring(Library.Entry game)
    {
        string from = game.Before == "" ? "" : Path.Combine(game.Before, "Saved"), to = Path.Combine(game.Saves, "Saved"), part = to + ".part";
        if (from == "" || Directory.Exists(to) || !Directory.Exists(from)) return;
        Clear(part);
        foreach (string file in Directory.GetFiles(from, "*", SearchOption.AllDirectories))
        {
            string name = file.Substring(from.Length + 1);
            if (name.StartsWith("Logs") || name.StartsWith("Crashes")) continue;
            Directory.CreateDirectory(Path.GetDirectoryName(Path.Combine(part, name)));
            File.Copy(file, Path.Combine(part, name));
        }
        if (Directory.Exists(part)) Directory.Move(part, to);
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CreateHardLink(string made, string from, IntPtr nothing);
}
