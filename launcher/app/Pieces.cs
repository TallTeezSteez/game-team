using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;

/// How a version travels. Every file is cut into pieces of about 2 MB, and the cuts depend on what is in the file. So when something is
/// put into the middle of a file, only the pieces around it are new, and a friend's PC keeps the rest of what it has.
/// The publisher and the launcher both use this file, so they always cut and count the same way.
static class Pieces
{
    internal const int Least = 1 << 19, Most = 1 << 23;
    const ulong Mask = ((1UL << 21) - 1) << (64 - 21);
    static readonly ulong[] gear = Gear();

    static ulong[] Gear()
    {
        var all = new ulong[256];
        ulong seed = 0x9E3779B97F4A7C15;
        for (int i = 0; i < 256; i++)
        {
            seed += 0x9E3779B97F4A7C15;
            ulong z = seed;
            z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9;
            z = (z ^ (z >> 27)) * 0x94D049BB133111EB;
            all[i] = z ^ (z >> 31);
        }
        return all;
    }

    /// Where the piece that starts at "from" ends. "count" bytes of the block are filled.
    static int End(byte[] block, int from, int count)
    {
        int end = Math.Min(from + Most, count), at = Math.Min(from + Least, end);
        for (ulong hash = 0; at < end;)
        {
            hash = (hash << 1) + gear[block[at++]];
            if ((hash & Mask) == 0) break;
        }
        return at;
    }

    /// Hands out every piece of a file, in order: the block it lies in, where, and how long.
    internal static void Cut(string file, Action<byte[], int, int> piece)
    {
        var block = new byte[Most * 4];
        using (var stream = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 16, FileOptions.SequentialScan))
        {
            int have = 0;
            for (bool last = false; !last || have > 0;)
            {
                while (!last && have < block.Length)
                {
                    int count = stream.Read(block, have, block.Length - have);
                    last = count == 0;
                    have += count;
                }
                int from = 0;
                while (from < have && (last || have - from >= Most))
                {
                    int end = End(block, from, have);
                    piece(block, from, end - from);
                    from = end;
                }
                Buffer.BlockCopy(block, from, block, 0, have - from);
                have -= from;
            }
        }
    }

    [ThreadStatic] static SHA256 sha;

    internal static string Digest(byte[] block, int from, int count)
    {
        sha = sha ?? new SHA256CryptoServiceProvider(); // Windows' own, which is several times faster than the managed one
        return Hex(sha.ComputeHash(block, from, count));
    }

    internal static string Digest(string file)
    {
        using (var hash = new SHA256CryptoServiceProvider())
        using (var stream = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.ReadWrite, 1 << 20, FileOptions.SequentialScan))
            return Hex(hash.ComputeHash(stream));
    }

    static string Hex(byte[] bytes) { return BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant(); }

    /// Smaller, or null when it isn't worth it: most of a game is packed already.
    internal static byte[] Press(byte[] block, int from, int count)
    {
        using (var memory = new MemoryStream(count))
        {
            using (var press = new DeflateStream(memory, CompressionLevel.Optimal, true)) press.Write(block, from, count);
            return memory.Length < count * 0.96 ? memory.ToArray() : null;
        }
    }

    internal static byte[] Open(byte[] block, int from, int stored, int size, bool pressed)
    {
        var whole = new byte[size];
        if (!pressed)
        {
            if (stored != size) throw new InvalidDataException("A piece has the wrong length");
            Buffer.BlockCopy(block, from, whole, 0, size);
            return whole;
        }
        using (var open = new DeflateStream(new MemoryStream(block, from, stored), CompressionMode.Decompress))
        {
            int have = 0;
            for (int count; have < size && (count = open.Read(whole, have, size - have)) > 0;) have += count;
            if (have != size || open.ReadByte() != -1) throw new InvalidDataException("A piece has the wrong length");
        }
        return whole;
    }
}

/// One version of one game: its files, the pieces they are made of, and the packs on the internet those pieces lie in.
sealed class Manifest
{
    internal sealed class Piece { internal string Digest; internal int Size, Pack, Stored; internal long At; internal bool Pressed; }
    internal sealed class Filed
    {
        internal string Path;
        internal long Size;
        internal int[] Pieces;
        /// Two files with the same pieces are the same file.
        internal string Mark(Manifest of) { return Size + ":" + string.Join(",", Array.ConvertAll(Pieces, one => of.All[one].Digest.Substring(0, 16))); }
    }

    internal string Game = "", Build = "";
    internal readonly List<string> Packs = new List<string>(); // web addresses
    internal readonly List<Piece> All = new List<Piece>();
    internal readonly List<Filed> Files = new List<Filed>();

    /// Plain text, a line for each thing. It is read by the launcher and by the server's own script, so it stays simple:
    /// "pack 0 https://..", "piece <sha256> size pack at stored pressed", "file size first-piece,second,.. path".
    internal void Write(TextWriter to)
    {
        to.NewLine = "\n";
        to.WriteLine(Brand.Word.ToLowerInvariant() + " 1");
        to.WriteLine("game " + Game);
        to.WriteLine("build " + Build);
        foreach (string pack in Packs) to.WriteLine("pack " + pack);
        foreach (Piece one in All) to.WriteLine(string.Format("piece {0} {1} {2} {3} {4} {5}", one.Digest, one.Size, one.Pack, one.At, one.Stored, one.Pressed ? 1 : 0));
        foreach (Filed one in Files) to.WriteLine(string.Format("file {0} {1} {2}", one.Size, one.Pieces.Length == 0 ? "-" : string.Join(",", one.Pieces), one.Path));
        to.WriteLine("end");
    }

    internal static Manifest Read(TextReader from)
    {
        var made = new Manifest();
        if (!System.Text.RegularExpressions.Regex.IsMatch(from.ReadLine() ?? "", @"\A[a-z0-9]+ 1\z")) throw new InvalidDataException("This list of files is of a newer kind. Get the newest launcher");
        for (string line; (line = from.ReadLine()) != null;)
        {
            if (line == "end") return made;
            int cut = line.IndexOf(' ');
            string what = cut < 0 ? line : line.Substring(0, cut), rest = cut < 0 ? "" : line.Substring(cut + 1);
            if (what == "game") made.Game = rest;
            else if (what == "build") made.Build = rest;
            else if (what == "pack") made.Packs.Add(rest);
            else if (what == "piece")
            {
                string[] part = rest.Split(' ');
                var one = new Piece { Digest = part[0], Size = int.Parse(part[1]), Pack = int.Parse(part[2]), At = long.Parse(part[3]), Stored = int.Parse(part[4]), Pressed = part[5] == "1" };
                if (one.Digest.Length != 64 || one.Size < 1 || one.Size > Pieces.Most || one.Stored < 1 || one.Stored > Pieces.Most || one.At < 0 || one.Pack < 0 || one.Pack >= made.Packs.Count) throw new InvalidDataException("The list of files is damaged");
                made.All.Add(one);
            }
            else if (what == "file")
            {
                string[] part = rest.Split(new[] { ' ' }, 3);
                var one = new Filed { Size = long.Parse(part[0]), Pieces = part[1] == "-" ? new int[0] : Array.ConvertAll(part[1].Split(','), int.Parse), Path = part[2] };
                long sum = 0;
                foreach (int index in one.Pieces)
                {
                    if (index < 0 || index >= made.All.Count) throw new InvalidDataException("The list of files is damaged");
                    sum += made.All[index].Size;
                }
                if (sum != one.Size || !Safe(one.Path)) throw new InvalidDataException("The list of files is damaged");
                made.Files.Add(one);
            }
        }
        throw new InvalidDataException("The list of files is cut off");
    }

    /// Nothing may ever be written outside of the game's own folder.
    internal static bool Safe(string path)
    {
        if (path == "" || path.Length > 200 || path.StartsWith("/") || path.IndexOfAny(new[] { '\\', ':', '*', '?', '"', '<', '>', '|' }) >= 0) return false;
        foreach (string part in path.Split('/')) if (part == "" || part == "." || part == ".." || part.EndsWith(".") || part.EndsWith(" ")) return false;
        return true;
    }

    internal static Manifest Load(string file) { using (var from = new StreamReader(file)) return Read(from); }
    internal void Save(string file) { using (var to = new StreamWriter(file)) Write(to); }
    internal long Total { get { long sum = 0; foreach (Filed one in Files) sum += one.Size; return sum; } }
}
