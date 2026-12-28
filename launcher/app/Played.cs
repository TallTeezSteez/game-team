using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;

/// How long a game was played, from its start to its end. Only the time with the game in front counts as played.
/// It is written down every minute, so nothing is lost when the PC goes off. Words about it for players: Launcher.Privacy.
sealed class Round
{
    public string game = "", build = "", start = "", end = "unknown", pid = "";
    public double played, open; // seconds
    public bool server;
    public Dictionary<string, string> did = new Dictionary<string, string>(); // what the game itself says about it

    internal string File;
    double kept;

    static string Folder { get { return Path.Combine(Library.Root, "Played"); } }
    internal static string Outbox { get { return Path.Combine(Folder, "to send"); } }
    static string Now(string place) { return Path.Combine(Folder, "now-" + place + ".json"); }

    /// A round begins, or goes on when it is still the same game and only the launcher was away.
    internal static Round Begin(string place, string build, string pid, bool server)
    {
        Round there = Read(Now(place));
        if (there != null && there.pid == pid) return there;
        if (there != null) there.End("unknown", "");
        return new Round { game = place, build = build, pid = pid, server = server, start = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ", CultureInfo.InvariantCulture), File = Now(place) };
    }

    static Round Read(string file)
    {
        try
        {
            Round made = Library.Json.Deserialize<Round>(System.IO.File.ReadAllText(file));
            if (made != null) { made.File = file; made.kept = made.open; }
            return made;
        }
        catch (Exception) { return null; }
    }

    /// A PC that slept in between doesn't count: a step is a few seconds at most.
    internal void Step(double seconds, bool front)
    {
        if (seconds <= 0 || seconds > 5) return;
        open += seconds;
        if (front) played += seconds;
        if (open - kept >= 60 || kept == 0) { kept = open; Keep(); }
    }

    void Keep()
    {
        try { Directory.CreateDirectory(Folder); System.IO.File.WriteAllText(File, Library.Json.Serialize(this)); }
        catch (IOException) { } catch (UnauthorizedAccessException) { } // the next minute
    }

    /// The game is closed. "saves" is the folder where it may have left a few words about the round.
    internal void End(string how, string saves)
    {
        end = how;
        if (saves != "") Listen(Path.Combine(saves, @"Saved\played.txt"));
        try
        {
            if (open >= 60 || how == "crashed") // opened and closed again is no round
            {
                Directory.CreateDirectory(Outbox);
                System.IO.File.WriteAllText(Path.Combine(Outbox, new string(start.Where(char.IsDigit).ToArray()) + "-" + game + ".json"), Library.Json.Serialize(Letter()));
            }
            System.IO.File.Delete(File);
        }
        catch (IOException) { } catch (UnauthorizedAccessException) { }
    }

    /// "Day = 14", one thing on a line. The game writes it when it saves; an older one says nothing about this round.
    void Listen(string file)
    {
        try
        {
            DateTime from;
            if (!DateTime.TryParse(start, CultureInfo.InvariantCulture, DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out from)) return;
            if (!System.IO.File.Exists(file) || System.IO.File.GetLastWriteTimeUtc(file) < from) return;
            foreach (string line in System.IO.File.ReadAllLines(file).Take(30))
            {
                int cut = line.IndexOf('=');
                if (cut < 1) continue;
                string what = line.Substring(0, cut).Trim(), value = line.Substring(cut + 1).Trim();
                if (what == "server") server |= value == "yes";
                else if (what != "" && value != "" && what.Length <= 40 && value.Length <= 80 && did.Count < 24) did[what] = value;
            }
        }
        catch (IOException) { } catch (UnauthorizedAccessException) { }
    }

    Dictionary<string, object> Letter()
    {
        return new Dictionary<string, object> { { "game", game }, { "build", build }, { "start", start }, { "minutes", (int)Math.Round(played / 60) }, { "open", (int)Math.Round(open / 60) }, { "server", server }, { "end", end }, { "did", did } };
    }

    /// Rounds that were cut off, by the power or by Windows: they go out as far as they are known.
    internal static void Gather(Func<string, bool> running)
    {
        if (!Directory.Exists(Folder)) return;
        foreach (string file in Directory.GetFiles(Folder, "now-*.json"))
        {
            Round one = Read(file);
            if (one == null) { try { System.IO.File.Delete(file); } catch (IOException) { } continue; }
            if (!running(one.game)) one.End("unknown", "");
        }
    }

    /// Everything that still waits here goes too when a player says so.
    internal static void Clear() { try { if (Directory.Exists(Folder)) Directory.Delete(Folder, true); } catch (IOException) { } catch (UnauthorizedAccessException) { } }
}

/// What the owner sees about each player. It comes from the website, which only answers the owner's key.
sealed class Person
{
    public sealed class Go { public string game = "", build = "", start = "", end = ""; public int minutes, open; public bool server; public Dictionary<string, string> did = new Dictionary<string, string>(); internal DateTime At { get { return Clock(start); } } }
    public sealed class Letter { public string at = "", game = "", build = "", name = "", text = "", pc = "", kind = ""; public bool done; internal DateTime At { get { return Clock(at); } } }
    sealed class All { public List<Person> people = null; }

    public string who = "", name = "", since = "", seen = "";
    public List<Go> played = new List<Go>();
    public List<Letter> letters = new List<Letter>();

    internal string Name { get { return name != "" ? name : "No name yet"; } }
    internal int Minutes { get { return played.Sum(one => one.minutes); } }
    internal DateTime Last { get { return played.Select(one => one.At).Concat(letters.Select(one => one.At)).DefaultIfEmpty(DateTime.MinValue).Max(); } }

    internal static DateTime Clock(string text) { DateTime made; return DateTime.TryParse(text, CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out made) ? made : DateTime.MinValue; }

    internal static List<Person> Read(string text)
    {
        var made = Library.Json.Deserialize<All>(text);
        if (made == null || made.people == null) throw new InvalidDataException("The list can't be read");
        foreach (Person one in made.people) { one.played = (one.played ?? new List<Go>()).OrderBy(each => each.At).ToList(); one.letters = one.letters ?? new List<Letter>(); }
        return made.people.OrderByDescending(one => one.Last).ToList();
    }

    internal static string Time(int minutes) { return minutes < 1 ? "less than a minute" : minutes < 60 ? minutes + " min" : (minutes / 60.0).ToString("0.0", CultureInfo.InvariantCulture) + " hours"; }

    /// "River Town, 3.2 hours in 4 rounds, 1 of them on the server. It crashed once."
    internal IEnumerable<string> Lines(Func<string, string> called)
    {
        foreach (var some in played.GroupBy(one => one.game).OrderByDescending(all => all.Sum(one => one.minutes)))
        {
            int rounds = some.Count(), server = some.Count(one => one.server), fell = some.Count(one => one.end == "crashed");
            yield return called(some.Key) + ", " + Time(some.Sum(one => one.minutes)) + (rounds == 1 ? " in one round" : " in " + rounds + " rounds")
                + (server == 0 ? "" : server == rounds ? ", on the server" : ", " + server + " of them on the server") + "." + (fell == 0 ? "" : fell == 1 ? " It crashed once." : " It crashed " + fell + " times.");
        }
    }

    /// Every round of everybody, for Excel.
    internal static string Table(IEnumerable<Person> all, Func<string, string> called)
    {
        // A cell that begins like a formula is only words
        Func<string, string> cell = text => "\"" + (text.Length > 0 && "=+-@\t".IndexOf(text[0]) >= 0 ? "'" : "") + text.Replace("\"", "\"\"") + "\"";
        var made = new StringBuilder("Name,Game,Started,Minutes played,Minutes open,Where,End,What they did,Version\r\n");
        foreach (var one in all.SelectMany(who => who.played.Select(go => new { who, go })).OrderByDescending(one => one.go.At))
            made.Append(string.Join(",", cell(one.who.Name), cell(called(one.go.game)), one.go.At.ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture), one.go.minutes, one.go.open, one.go.server ? "Server" : "Alone",
                one.go.end == "crashed" ? "Crashed" : one.go.end == "closed" ? "Closed" : "Cut off", cell(string.Join("; ", (one.go.did ?? new Dictionary<string, string>()).Select(each => each.Key + ": " + each.Value))), cell(one.go.build))).Append("\r\n");
        return made.ToString();
    }
}
