using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

/// The code for a private game on a player's own PC. It holds all a friend's game needs, so no website has to know anything about it.
/// TOGETHER.md describes it for the games, with examples to test against. Each symbol is a number from 0 to 30:
///   1 version, 1 game, 18 for the address, the port and a secret (88 bits), 1 check
static class Invite
{
    internal const string Symbols = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"; // without 0 and O, 1, I and L
    internal const char Version = 'A';
    internal static readonly Dictionary<char, string> Games = new Dictionary<char, string>(); // each game's own letter, out of the list of games
    internal static void Learn(IEnumerable<Library.Entry> games) { foreach (Library.Entry one in games) if (one.letter != null && one.letter.Length == 1) Games[one.letter[0]] = one.id; }
    const int Bytes = 11, Middle = 18, All = 21;

    internal sealed class Read { internal string Game = "", Address = "", Wrong = ""; internal int Port; internal byte[] Secret; }

    /// The last symbol: every other one counts as often as its place says. It notices any one wrong symbol, and any two that changed places.
    static int Check(IList<int> before) { int sum = 0; for (int at = 0; at < before.Count; ++at) sum += (at % 30 + 1) * before[at]; return sum % 31; }

    /// address, port, and five random bytes
    internal static string Write(char game, byte[] address, int port, byte[] secret)
    {
        byte[] left = address.Concat(new[] { (byte)(port >> 8), (byte)port }).Concat(secret).ToArray();
        if (left.Length != Bytes) throw new ArgumentException("An address has four bytes and a secret five");
        var made = new int[All - 1];
        made[0] = Symbols.IndexOf(Version); made[1] = Symbols.IndexOf(game);
        for (int at = 1 + Middle; at >= 2; --at)
        {
            int rest = 0;
            for (int one = 0; one < Bytes; ++one) { rest = rest * 256 + left[one]; left[one] = (byte)(rest / 31); rest %= 31; }
            made[at] = rest;
        }
        return Groups(new string(made.Concat(new[] { Check(made) }).Select(one => Symbols[one]).ToArray()));
    }

    // ---- on its way into the game. Other programs can read how a program was started, so it goes in a file, and the game deletes that at once

    static string Place(string game) { return Path.Combine(Library.Root, "servers", game + "-invite.txt"); }

    internal static void Hand(string game, string code)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(Place(game)));
        File.WriteAllText(Place(game), "code = " + Groups(Tidy(code)) + "\r\n");
    }

    /// A game that never read it leaves nothing behind.
    internal static void Forget(string game)
    {
        try { File.Delete(Place(game)); } catch (IOException) { } catch (UnauthorizedAccessException) { }
    }

    internal static string Groups(string plain) { var made = new StringBuilder(); for (int at = 0; at < plain.Length; ++at) made.Append(at > 0 && at % 3 == 0 ? "-" : "").Append(plain[at]); return made.ToString(); }

    /// Small letters, spaces and dashes don't matter.
    internal static string Tidy(string typed) { return new string((typed ?? "").ToUpperInvariant().Where(one => !char.IsWhiteSpace(one) && one != '-' && one != '\u2013' && one != '\u2014' && one != '\u2011').ToArray()); }

    internal const string Mistake = "Something is wrong or missing in that code. Copy it again from your friend.";

    internal static Read From(string typed)
    {
        string plain = Tidy(typed);
        int[] digits = plain.Select(one => Symbols.IndexOf(one)).ToArray();
        if (digits.Length < 3 || digits.Contains(-1) || Check(digits.Take(digits.Length - 1).ToArray()) != digits[digits.Length - 1]) return new Read { Wrong = Mistake };
        string game; // these three have the same place in every version, so an old game can say what is wrong with a new code
        if (!Games.TryGetValue(plain[1], out game)) return new Read { Wrong = "That code is for a game this launcher doesn't know yet." };
        if (plain[0] != Version) return new Read { Game = game, Wrong = "That code comes from a newer version. Yours has to be updated first." };
        var held = new byte[Bytes];
        foreach (int digit in digits.Skip(2).Take(Middle))
        {
            int carry = digit;
            for (int one = Bytes - 1; one >= 0; --one) { carry += held[one] * 31; held[one] = (byte)carry; carry >>= 8; }
            if (carry != 0) return new Read { Wrong = Mistake };
        }
        int port = held[4] << 8 | held[5];
        if (digits.Length != All || port == 0) return new Read { Wrong = Mistake };
        return new Read { Game = game, Address = string.Join(".", held.Take(4)), Port = port, Secret = held.Skip(6).ToArray() };
    }
}
