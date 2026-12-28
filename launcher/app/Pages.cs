using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

/// The pages every player opens: the story, what's new and feedback.
sealed partial class Launcher
{
    // ------------------------------------------------------------------------------------------------ the story

    /// A test version may come from an older list that has no story yet. Then the official one tells it.
    static List<string> Told(Shelf one) { return one.Entry.story.Count > 0 || one.Other == null ? one.Entry.story : one.Other.Entry.story; }

    internal void Story()
    {
        StackPanel list = Open("Story", 640);
        TextBlock title = Say(list, now.Entry.name, 40, false, 4);
        title.FontFamily = new FontFamily(now.Entry.face);
        title.Foreground = (Brush)window.Resources["Accent"];
        bool first = true;
        foreach (string one in Told(now))
        {
            TextBlock part = Say(list, one, first ? 20 : 17, false, first ? 14 : 20);
            part.LineHeight = first ? 31 : 28;
            part.MaxWidth = 560;
            part.HorizontalAlignment = HorizontalAlignment.Left;
            first = false;
        }
    }

    // ------------------------------------------------------------------------------------------------ what's new

    /// Which of the notes this player hasn't seen. Whoever never looked sees only the newest one marked, not all of them.
    internal static List<Library.Note> Fresh(List<Library.Note> notes, string read)
    {
        if (string.IsNullOrEmpty(read)) return notes.Take(1).ToList();
        int at = notes.FindIndex(one => one.build == read);
        return at >= 0 ? notes.Take(at).ToList() : notes.Where(one => string.CompareOrdinal(one.build, read) > 0).ToList();
    }

    static string Named(Library.Note one) { return one.number != "" ? "Version " + one.number : one.date != "" ? one.date : "An earlier version"; }

    internal void News()
    {
        StackPanel list = Open("What's new", 760);
        string read;
        Mine.read.TryGetValue(now.Entry.Place, out read);
        List<Library.Note> notes = now.Entry.notes, fresh = Fresh(notes, read);
        Mine.read[now.Entry.Place] = now.Entry.build;
        Save();
        if (!string.IsNullOrEmpty(read) && fresh.Count > 1) Say(list, fresh.Count + " versions since you last looked. They are marked New.", 15, true).Margin = new Thickness(0, -6, 0, 14);
        if (notes.Count > 0) list.Children.Add(Card(notes[0], fresh.Contains(notes[0])));
        if (notes.Count > 1) Say(list, "Before that", 19, false, 28).Margin = new Thickness(0, 28, 0, 6);
        foreach (Library.Note one in notes.Skip(1)) list.Children.Add(Folded(one, fresh.Contains(one)));
        Show();
    }

    static string Things(Library.Note one) { return one.lines.Count == 1 ? "1 thing" : one.lines.Count + " things"; }

    /// A small word in the game's color.
    Border Mark(string words)
    {
        return new Border { Background = (Brush)window.Resources["Accent"], CornerRadius = new CornerRadius(10), Padding = new Thickness(9, 1, 9, 2), Margin = new Thickness(12, 2, 0, 0), VerticalAlignment = VerticalAlignment.Center, Child = new TextBlock { Text = words, FontSize = 13, FontWeight = FontWeights.SemiBold, Foreground = (Brush)window.Resources["Night"] } };
    }

    /// One version, open: each thing has its name on a line of its own and its sentence under it.
    Border Card(Library.Note one, bool fresh)
    {
        var inside = new StackPanel();
        var top = new DockPanel();
        var date = new TextBlock { Text = one.number != "" ? one.date : Things(one), FontSize = 15, Foreground = (Brush)window.Resources["Soft"], VerticalAlignment = VerticalAlignment.Center };
        DockPanel.SetDock(date, Dock.Right);
        top.Children.Add(date);
        var name = new StackPanel { Orientation = Orientation.Horizontal };
        name.Children.Add(new TextBlock { Text = Named(one), FontSize = 22, FontWeight = FontWeights.SemiBold });
        if (fresh) name.Children.Add(Mark("New"));
        top.Children.Add(name);
        inside.Children.Add(top);
        bool first = true;
        foreach (string[] line in one.lines)
        {
            string head = line.Length > 1 ? line[0] : "", words = line[line.Length - 1];
            if (head != "") Say(inside, head, 18, false, first ? 16 : 22).FontWeight = FontWeights.SemiBold;
            TextBlock said = Say(inside, words, 17, false, head != "" ? 3 : first ? 16 : 22);
            said.LineHeight = 26;
            said.Foreground = (Brush)window.Resources["Read"];
            first = false;
        }
        return new Border { Background = (Brush)window.Resources["Raised"], CornerRadius = new CornerRadius(18), Padding = new Thickness(26, 20, 26, 26), Child = inside };
    }

    /// An older version is one line until somebody wants to know more.
    Button Folded(Library.Note one, bool fresh)
    {
        var row = new DockPanel();
        var arrow = new System.Windows.Shapes.Path { Data = Geometry.Parse("M0,0 L5,5 L10,0"), Stroke = (Brush)window.Resources["Soft"], StrokeThickness = 1.6, Margin = new Thickness(14, 3, 4, 0), VerticalAlignment = VerticalAlignment.Center };
        var count = new TextBlock { Text = Things(one), FontSize = 15, Foreground = (Brush)window.Resources["Soft"], VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(14, 0, 0, 0) };
        DockPanel.SetDock(arrow, Dock.Right); DockPanel.SetDock(count, Dock.Right);
        row.Children.Add(arrow); row.Children.Add(count);
        row.Children.Add(new TextBlock { Text = Named(one), FontSize = 16, MinWidth = one.number != "" ? 92 : 176, VerticalAlignment = VerticalAlignment.Center });
        if (fresh) row.Children.Add(Mark("New"));
        string names = string.Join(", ", one.lines.Where(line => line.Length > 1 && line[0] != "").Select(line => line[0]));
        row.Children.Add(new TextBlock { Text = names, FontSize = 15, Foreground = (Brush)window.Resources["Soft"], TextTrimming = TextTrimming.CharacterEllipsis, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(16, 1, 0, 0) });
        var made = new Button { Content = row, HorizontalContentAlignment = HorizontalAlignment.Stretch, Padding = new Thickness(26, 11, 20, 12), Margin = new Thickness(0, 2, 0, 0) };
        System.Windows.Automation.AutomationProperties.SetName(made, Named(one) + ", " + Things(one));
        made.Click += (s, e) =>
        {
            var list = (Panel)made.Parent;
            int at = list.Children.IndexOf(made);
            Border card = Card(one, fresh);
            card.Margin = new Thickness(0, 6, 0, 10);
            list.Children.RemoveAt(at);
            list.Children.Insert(at, card);
        };
        return made;
    }

    // ------------------------------------------------------------------------------------------------ a private game

    /// One player hosts it on their own PC. The code is made in the game, because only the game knows its door. TOGETHER.md has the whole of it.
    internal void Private(string pasted = "", bool at = false)
    {
        Shelf shelf = now;
        StackPanel list = Open("Play together", 560);
        Say(list, shelf.Entry.name + (shelf.Tests ? "  /  Test" : "  /  Official"), 18);
        if (Out(shelf))
        {
            Say(list, Brand.Locked ? "Unlock this version first. A friend's multiplayer code doesn't unlock the game." : "This game isn't open for you just now. Ask whoever invited you.", 15, true, 8);
            Big(list, "Game access", Unlock);
            return;
        }
        Say(list, "Friends' server", 20, false, 18);
        if (shelf.Entry.Dedicated && shelf.Offered)
        {
            var stand = Stands(shelf);
            Say(list, stand.Word + ". You need your own invitation for this server.", 15, true, 4);
            Big(list, "Join " + shelf.Entry.server.name, () => { Shut(); if (shelf == now) Join(); });
        }
        else if (shelf.Tests && shelf.Other != null && shelf.Other.Entry.Dedicated && shelf.Other.Offered && !Out(shelf.Other))
        {
            Say(list, "The friends' server uses Official. Your Test saves stay here.", 15, true, 4);
            Word(list, "Switch to Official", () => { Shut(); Switch(false); Private(); });
        }
        else Say(list, "No friends' server for this version.", 15, true, 4);
        if (!shelf.Entry.Private || !shelf.Offered)
        {
            Say(list, "Hosting and joining a friend aren't available in this version.", 15, true, 16);
            return;
        }
        Say(list, "Host a private game", 20, false, 30);
        if (shelf.Entry.pipe != "")
        {
            var network = Say(list, "One friend can join you. Choose a network you both use. Your code appears here when " + shelf.Entry.name + " starts.", 15, true, 4);
            Action<bool> host = tail =>
            {
                string session;
                try { session = Session.Host(tail, shelf.Entry.letter); }
                catch (Exception) { network.Text = tail ? "Connect Tailscale before hosting." : "Connect to your home network before hosting."; return; }
                Shut();
                Meet(shelf, Install.Way.Host, session);
            };
            Big(list, "Host on my home network", () => host(false));
            Word(list, "Host on Tailscale", () => host(true));
        }
        else
        {
            Say(list, "Choose a new or saved game and share its code. The game closes when you leave.", 15, true, 4);
            Big(list, "Host", () => { Shut(); Meet(shelf, Install.Way.Host, ""); }).Margin = new Thickness(0, 14, 0, 0);
        }

        Say(list, "Join a friend", 20, false, 38);
        Say(list, "Use the same version as your friend and paste their private game code.", 15, true, 4);
        var row = new DockPanel { Margin = new Thickness(0, 6, 0, 0) };
        var code = new TextBox { Text = pasted, MaxLength = 80 };
        System.Windows.Automation.AutomationProperties.SetName(code, "Your friend's code");
        Button paste = Act(null, "Paste", () => { try { code.Text = Clipboard.GetText().Trim(); } catch (Exception) { } });
        paste.Margin = new Thickness(10, 0, 0, 0);
        DockPanel.SetDock(paste, Dock.Right);
        row.Children.Add(paste);
        row.Children.Add(code);
        list.Children.Add(row);
        TextBlock wrong = Say(list, "", 15, false, 12);
        wrong.Foreground = new SolidColorBrush(Color.FromRgb(0xFF, 0xA8, 0x9C));
        Button other = null;
        code.TextChanged += (s, e) =>
        {
            if (other != null) { list.Children.Remove(other); other = null; }
            wrong.Text = "";
        };
        Action look = () =>
        {
            string why = "";
            if (IsLibraryCode(code.Text)) why = "Use that code under Game access.";
            else if (Invite.Tidy(code.Text) == "") why = "Paste the code first.";
            else
            {
                Invite.Read read = Invite.From(code.Text);
                Shelf target = shelves.FirstOrDefault(one => one.Entry.id == read.Game);
                Library.Entry its = target == null ? null : target.Entry;
                why = read.Game != "" && read.Game != shelf.Entry.id ? "That is a code for " + (its == null ? "another game." : its.Private ? its.name + "." : its.name + ". Open " + its.name + " to use it.") : read.Wrong;
                if (its != null && its.id != shelf.Entry.id && its.Private && read.Wrong == "" && other == null) // only as long as it isn't said already
                {
                    string kept = code.Text;
                    other = Word(list, "Go to " + its.name, () => { Shut(); Pick(shelves.First(one => one.Entry.id == its.id)); Private(kept); });
                    other.Margin = new Thickness(-14, 4, 0, 0);
                }
                if (why == Invite.Mistake && Library.Tidy(code.Text).Split('-').Length == 6 && Library.Tidy(code.Text).Any(char.IsDigit) && shelf.Entry.server != null) why = "That looks like your own code for " + shelf.Entry.server.name + ". A private game has a code of its own, from the friend who hosts it.";
            }
            wrong.Text = why;
            if (why != "") { code.Focus(); code.SelectAll(); return; }
            string good = code.Text;
            Shut();
            Meet(shelf, Install.Way.Invite, good);
        };
        Button go = Big(list, "Join", look);
        go.Margin = new Thickness(0, 12, 0, 0);
        Enter(go, code);
        if (at) look();
    }

    /// Whoever wants to meet needs the same version, so the newest comes first.
    void Meet(Shelf shelf, Install.Way way, string code)
    {
        if (shelf != now || !shelf.Entry.Private || !shelf.Offered) return;
        if (Out(shelf)) { Unlock(); return; }
        if (!shelf.Ready || (shelf.Offered && !shelf.Newest)) { First(shelf, () => Meet(shelf, way, code)); return; }
        Start(shelf, way, code);
    }

    // ------------------------------------------------------------------------------------------------ feedback

    static readonly string Site = Environment.GetEnvironmentVariable("LAUNCHER_SITE") ?? (Brand.Service == "" ? "" : Brand.Service + "/api/"); // the other one is only for checks
    static string Outbox { get { return System.IO.Path.Combine(Library.Root, "Feedback"); } }

    /// First what it is, so a bug gets the questions a bug needs, and the owner finds it apart from the ideas.
    internal void Feedback()
    {
        StackPanel list = Open("Send feedback");
        Say(list, "What is it?", 15, true);
        Pick(list, "Report a bug", "Something broke, got stuck or looks wrong.", () => Letter("bug"));
        Pick(list, "An idea", "Something you'd like to see, or do in another way.", () => Letter("idea"));
        Pick(list, "Just saying something", "What was fun, what wasn't, or hello.", () => Letter("word"));
    }

    /// One of a few ways to go on: a name and what it means.
    Button Pick(Panel to, string name, string means, Action press)
    {
        var words = new StackPanel();
        words.Children.Add(new TextBlock { Text = name, FontSize = 18, FontWeight = FontWeights.SemiBold });
        words.Children.Add(new TextBlock { Text = means, FontSize = 15, Foreground = (Brush)window.Resources["Soft"], TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 3, 0, 0) });
        var made = new Button { Content = words, Style = (Style)window.Resources["Choice"], Margin = new Thickness(0, 12, 0, 0) };
        System.Windows.Automation.AutomationProperties.SetName(made, name);
        made.Click += (s, e) => press();
        to.Children.Add(made);
        return made;
    }

    /// The way back from a page to the one before it.
    Button Back(Panel to, string words, Action press)
    {
        var row = new StackPanel { Orientation = Orientation.Horizontal };
        row.Children.Add(new System.Windows.Shapes.Path { Data = Geometry.Parse("M5,0 L0,5 L5,10"), Stroke = (Brush)window.Resources["Soft"], StrokeThickness = 1.6, Margin = new Thickness(0, 2, 9, 0), VerticalAlignment = VerticalAlignment.Center });
        row.Children.Add(new TextBlock { Text = words, Foreground = (Brush)window.Resources["Soft"] });
        var made = new Button { Content = row, Margin = new Thickness(-14, -10, 0, 8), HorizontalAlignment = HorizontalAlignment.Left };
        System.Windows.Automation.AutomationProperties.SetName(made, words);
        made.Click += (s, e) => press();
        to.Children.Add(made);
        return made;
    }

    TextBox Lines(StackPanel to, double height, int most, string name)
    {
        TextBox made = Field(to, "", most, name);
        made.AcceptsReturn = true;
        made.TextWrapping = TextWrapping.Wrap;
        made.Height = height;
        made.VerticalScrollBarVisibility = ScrollBarVisibility.Auto;
        return made;
    }

    internal void Letter(string kind)
    {
        bool bug = kind == "bug";
        StackPanel list = Open(bug ? "Report a bug" : kind == "idea" ? "An idea" : "Just saying something");
        Shelf shelf = now;
        Back(list, "Something else", Feedback);
        Say(list, bug ? "What happened?" : kind == "idea" ? "What would you like to see?" : "What do you want to say?");
        TextBox text = Lines(list, bug ? 120 : 200, 3000, bug ? "What happened" : "Your words"), before = null;
        if (bug)
        {
            Say(list, "What did you do right before?", 15, false, 16);
            before = Lines(list, 76, 900, "What you did right before");
        }
        Say(list, "Your name, if you like", 15, false, 16);
        TextBox name = Field(list, Mine.name, 20, "Your name");
        string about = shelf.Entry.name + " " + (shelf.Ready ? char.ToLowerInvariant(Called(shelf)[0]) + Called(shelf).Substring(1) : "not installed") + ". " + Machine();
        Say(list, (bug ? "Sent along, so it can be found: " : "Sent along: ") + about + ".", 14, true, 12);
        TextBlock said = Say(list, "", 14, false, 6);
        Big(list, bug ? "Send the report" : "Send", () =>
        {
            string words = text.Text.Trim(), did = before == null ? "" : before.Text.Trim();
            if (words == "") { said.Text = "Write something first"; text.Focus(); return; }
            if (did != "") words += "\n\nRight before: " + did;
            try
            {
                Directory.CreateDirectory(Outbox);
                File.WriteAllText(System.IO.Path.Combine(Outbox, DateTime.UtcNow.ToString("yyyyMMdd-HHmmss-fff") + ".json"), Library.Json.Serialize(new Dictionary<string, string> { { "who", Mine.Who }, { "game", shelf.Entry.Place }, { "build", shelf.Install.Build }, { "name", name.Text.Trim() }, { "kind", kind }, { "text", words }, { "pc", Machine() } }));
            }
            catch (Exception problem) { said.Text = Plain(problem); return; }
            text.Text = "";
            StackPanel done = Open("Thank you");
            Say(done, "It goes straight to the person who makes the game. If your internet is away just now, it is sent the next time.");
            Big(done, "Back to the game", Shut);
            Post();
        }).Margin = new Thickness(0, 6, 0, 0);
        text.Focus();
    }

    static string machine;
    static string Machine()
    {
        if (machine != null) return machine;
        Func<string, string, string> registry = (key, value) => { try { return Convert.ToString(Microsoft.Win32.Registry.GetValue(key, value, "")).Trim(); } catch (Exception) { return ""; } };
        string card = "";
        for (int one = 0; one < 4; ++one)
        {
            string found = registry(@"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}\000" + one, "DriverDesc");
            if (found != "" && found.IndexOf("Basic", StringComparison.Ordinal) < 0 && found.IndexOf("Virtual", StringComparison.Ordinal) < 0 && (card == "" || found.Contains("NVIDIA") || found.Contains("Radeon RX"))) card = found;
        }
        var memory = new Memory { Length = 64 };
        GlobalMemoryStatusEx(ref memory);
        return machine = string.Join(", ", new[] { "Windows " + registry(@"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows NT\CurrentVersion", "CurrentBuild"), registry(@"HKEY_LOCAL_MACHINE\HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString"), card, Math.Round(memory.Total / (double)(1L << 30)) + " GB memory" }.Where(one => one != ""));
    }

    static bool posting;
    /// Whatever couldn't go out before goes out now: letters, and how long the games were played.
    static async void Post()
    {
        if (posting || Site == "") return;
        posting = true;
        try
        {
            if (Directory.Exists(Outbox))
                foreach (string file in Directory.GetFiles(Outbox, "*.json").OrderBy(one => one))
                {
                    if (!await Net.Send(Site + "feedback", File.ReadAllText(file))) break;
                    File.Delete(file);
                }
            if (Directory.Exists(Round.Outbox) && !Mine.quiet)
                foreach (string file in Directory.GetFiles(Round.Outbox, "*.json").OrderBy(one => one))
                {
                    var letter = new Dictionary<string, object> { { "who", Mine.Who }, { "name", Mine.name }, { "played", Library.Json.DeserializeObject(File.ReadAllText(file)) } };
                    if (!await Net.Send(Site + "played", Library.Json.Serialize(letter))) break;
                    File.Delete(file);
                }
        }
        catch (Exception) { } // the next time
        posting = false;
    }
}
