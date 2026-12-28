using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;

/// What somebody has saved, so Play can go straight into it. It reads the first lines of each save and never writes one.
/// For games whose saves are JSON with "format", "savedAt", "title" and "home" near the top, one tab in, and that have "open" in the list of games.
static class Saves
{
    internal sealed class Spot { internal string Home = "", Slot = "", Title = "", Picture = ""; internal DateTime Saved; }

    static readonly Regex Head = new Regex(@"^\t""(format|savedAt|title|home)"": (?:""((?:[^""\\]|\\.)*)""|(\d+))", RegexOptions.Multiline);

    /// The one played last comes first.
    internal static List<Spot> In(string saves)
    {
        var all = new List<Spot>();
        string folder = Path.Combine(saves, @"Saved\SaveGames");
        if (!Directory.Exists(folder)) return all;
        foreach (string file in Directory.GetFiles(folder, "*.json"))
        {
            string slot = Path.GetFileNameWithoutExtension(file), words;
            if (slot.Contains("\"") || Regex.IsMatch(slot, @".-kept-\d+\z")) continue; // the game's own copies
            try
            {
                using (var open = new StreamReader(new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete)))
                {
                    var first = new char[8192];
                    words = new string(first, 0, open.ReadBlock(first, 0, first.Length));
                }
            }
            catch (IOException) { continue; } // the game is writing it at this moment
            catch (UnauthorizedAccessException) { continue; }
            var says = new Dictionary<string, string>();
            foreach (Match one in Head.Matches(words)) if (!says.ContainsKey(one.Groups[1].Value)) says[one.Groups[1].Value] = one.Groups[3].Success ? one.Groups[3].Value : Regex.Unescape(one.Groups[2].Value);
            if (!says.ContainsKey("format")) continue; // no save at all, or a damaged one
            string at, home, title;
            DateTime saved;
            if (!says.TryGetValue("savedAt", out at) || !DateTime.TryParse(at, CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out saved)) saved = File.GetLastWriteTime(file);
            bool own = slot.StartsWith("auto-", StringComparison.Ordinal); // the game saved it by itself, and Home says for which one
            var spot = new Spot { Slot = slot, Saved = saved, Picture = Path.ChangeExtension(file, ".jpg"),
                Home = own && says.TryGetValue("home", out home) && home != "" ? home : slot,
                Title = says.TryGetValue("title", out title) ? title.Trim() : "" };
            if (spot.Title == "") spot.Title = spot.Home;
            all.Add(spot);
        }
        return all.GroupBy(one => one.Home).Select(group => group.OrderByDescending(one => one.Saved).First()).OrderByDescending(one => one.Saved).ToList();
    }

    /// "today at 6:34 PM"
    internal static string Ago(DateTime saved)
    {
        int days = (DateTime.Now.Date - saved.Date).Days;
        return (days == 0 ? "today" : days == 1 ? "yesterday" : saved.ToString("MMMM d", CultureInfo.InvariantCulture)) + " at " + saved.ToString("h:mm tt", CultureInfo.InvariantCulture);
    }
}
