using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;

/// Turns the folder of a finished game into what goes to the friends: a list of its files and packs with the pieces that are new.
/// Packer <folder> <game> <build> <web address of the release> <out> [list of the version before]
static class Packer
{
    const long Full = 1900L << 20; // GitHub takes files up to 2 GB

    static int Main(string[] words)
    {
        try { return Run(words); }
        catch (Exception problem) { Console.Error.WriteLine("Packer: " + problem.Message); return 1; }
    }

    static int Run(string[] words)
    {
        if (words.Length < 5) { Console.Error.WriteLine("Packer <folder> <game> <build> <address> <out> [list before]"); return 2; }
        string folder = Path.GetFullPath(words[0]).TrimEnd('\\'), address = words[3].TrimEnd('/'), to = Path.GetFullPath(words[4]);
        Manifest before = words.Length > 5 ? Manifest.Load(words[5]) : new Manifest();
        var known = new Dictionary<string, Manifest.Piece>();
        foreach (Manifest.Piece one in before.All) known[one.Digest] = one;
        Directory.CreateDirectory(to);

        string[] files = Directory.GetFiles(folder, "*", SearchOption.AllDirectories).OrderBy(one => one, StringComparer.OrdinalIgnoreCase).ToArray();
        var made = new Manifest { Game = words[1], Build = words[2] };
        var place = new Dictionary<string, int>(); // which piece of the new list has this digest
        var packs = new Dictionary<string, int>();
        FileStream pack = null;
        int count = 0;
        long fresh = 0;
        Func<string, int> packed = name => { int index; if (!packs.TryGetValue(name, out index)) { packs[name] = index = made.Packs.Count; made.Packs.Add(name); } return index; };
        try
        {
            foreach (string file in files)
            {
                string path = file.Substring(folder.Length + 1).Replace('\\', '/');
                if (!Manifest.Safe(path)) throw new InvalidDataException("This name can't travel: " + path);
                var mine = new List<int>();
                var batch = new List<Task<Tuple<string, byte[], byte[]>>>();
                Action flush = () =>
                {
                    foreach (Task<Tuple<string, byte[], byte[]>> job in batch)
                    {
                        string digest = job.Result.Item1;
                        byte[] whole = job.Result.Item2, small = job.Result.Item3;
                        int index;
                        if (!place.TryGetValue(digest, out index))
                        {
                            Manifest.Piece old;
                            var one = new Manifest.Piece { Digest = digest, Size = whole.Length };
                            if (known.TryGetValue(digest, out old))
                            {
                                one.Pack = packed(before.Packs[old.Pack]); one.At = old.At; one.Stored = old.Stored; one.Pressed = old.Pressed;
                            }
                            else
                            {
                                byte[] stored = small ?? whole;
                                if (pack == null || pack.Position + stored.Length > Full)
                                {
                                    if (pack != null) pack.Dispose();
                                    pack = new FileStream(Path.Combine(to, "pack-" + ++count + ".bin"), FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20);
                                }
                                one.Pack = packed(address + "/pack-" + count + ".bin"); one.At = pack.Position; one.Stored = stored.Length; one.Pressed = small != null;
                                pack.Write(stored, 0, stored.Length);
                                fresh += stored.Length;
                            }
                            place[digest] = index = made.All.Count;
                            made.All.Add(one);
                        }
                        mine.Add(index);
                    }
                    batch.Clear();
                };
                Pieces.Cut(file, (block, from, length) =>
                {
                    var whole = new byte[length];
                    Buffer.BlockCopy(block, from, whole, 0, length);
                    batch.Add(Task.Run(() =>
                    {
                        string digest = Pieces.Digest(whole, 0, length);
                        return Tuple.Create(digest, whole, known.ContainsKey(digest) ? null : Pieces.Press(whole, 0, length));
                    }));
                    if (batch.Count >= 32) flush();
                });
                flush();
                made.Files.Add(new Manifest.Filed { Path = path, Size = new FileInfo(file).Length, Pieces = mine.ToArray() });
            }
        }
        finally { if (pack != null) pack.Dispose(); }
        made.Save(Path.Combine(to, "files.txt"));
        Console.WriteLine("{{\"files\":{0},\"pieces\":{1},\"size\":{2},\"download\":{3},\"fresh\":{4},\"packs\":{5},\"sha256\":\"{6}\",\"length\":{7}}}", made.Files.Count, made.All.Count, made.Total,
            made.All.Sum(one => (long)one.Stored), fresh, count, Pieces.Digest(Path.Combine(to, "files.txt")), new FileInfo(Path.Combine(to, "files.txt")).Length);
        return 0;
    }
}
