using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;

/// What somebody has saved, so Play can go straight into it. One row for each: every slot of the same save stands behind it, its autosaves too.
/// For games whose saves are JSON with "format", "savedAt", "title" and "home" near the top, one tab in, and that have "open" in the list of games.
static class Saves
{
    internal sealed class Spot
    {
        internal string Home = "", Slot = "", Title = "", Picture = "";
        internal DateTime Saved;
        internal FileInfo[] Files;
    }

    static readonly Regex Head = new Regex(@"^\t""(format|savedAt|title|home)"": (?:""((?:[^""\\]|\\.)*)""|(\d+))", RegexOptions.Multiline);

    /// The one played last comes first.
    internal static List<Spot> In(string saves)
    {
        var all = new List<Spot>();
        string folder = Path.Combine(saves, @"Saved\SaveGames");
        if (!Directory.Exists(folder)) return all;
        foreach (string file in Directory.GetFiles(folder, "*.json"))
        {
            if (!string.Equals(Path.GetExtension(file), ".json", StringComparison.OrdinalIgnoreCase)) continue;
            string slot = Path.GetFileNameWithoutExtension(file), words;
            if (slot == "" || slot.StartsWith("auto-before-", StringComparison.Ordinal) || slot.Contains("\"") || Regex.IsMatch(slot, @".-kept-\d+\z")) continue; // the game's own copies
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
        return all.GroupBy(one => one.Home, StringComparer.OrdinalIgnoreCase).Select(group =>
        {
            var newest = group.OrderByDescending(one => one.Saved).First();
            newest.Files = group.SelectMany(one =>
            {
                string path = Path.Combine(folder, one.Slot + ".json");
                return new[] { path, path + ".old", path + ".new", one.Picture };
            }).Select(path => new FileInfo(path)).Where(file => file.Exists)
              .OrderBy(file => file.Name, StringComparer.OrdinalIgnoreCase).ToArray();
            return newest;
        }).OrderByDescending(one => one.Saved).ToList();
    }

    // Paths only come from the directory listing, never from the title or home inside JSON.
    internal static string Archive(string saves, Spot chosen)
    {
        string saved = Path.Combine(saves, "Saved"), folder = Path.Combine(saved, "SaveGames");
        string deleted = Path.Combine(saved, "Deleted saves");
        foreach (string path in new[] { saves, saved, folder, deleted })
            if (Directory.Exists(path) && (File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
                throw new IOException("Cannot move saves through a linked folder.");
        var current = In(saves).FirstOrDefault(one => one.Home == chosen.Home);
        if (current == null || current.Slot != chosen.Slot || current.Saved != chosen.Saved ||
            current.Files.Length == 0 || current.Files.Length != chosen.Files.Length ||
            current.Files.Where((file, i) => file.FullName != chosen.Files[i].FullName ||
                file.LastWriteTimeUtc != chosen.Files[i].LastWriteTimeUtc || file.Length != chosen.Files[i].Length ||
                (file.Attributes & FileAttributes.ReparsePoint) != 0).Any())
            throw new IOException("The saves changed. Open the list again.");
        string destination = Path.Combine(deleted, DateTime.Now.ToString("yyyyMMdd-HHmmss") + "-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(destination);
        var moved = new Stack<FileInfo>();
        try
        {
            foreach (var file in current.Files)
            {
                File.Move(file.FullName, Path.Combine(destination, file.Name));
                moved.Push(file);
            }
        }
        catch
        {
            foreach (var file in moved)
                File.Move(Path.Combine(destination, file.Name), file.FullName);
            throw;
        }
        return destination;
    }

    /// "today at 6:34 PM"
    internal static string Ago(DateTime saved)
    {
        int days = (DateTime.Now.Date - saved.Date).Days;
        return (days == 0 ? "today" : days == 1 ? "yesterday" : saved.ToString("MMMM d", CultureInfo.InvariantCulture)) + " at " + saved.ToString("h:mm tt", CultureInfo.InvariantCulture);
    }
}
