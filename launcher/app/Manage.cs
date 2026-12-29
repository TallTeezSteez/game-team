using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Shapes;

/// Only on the owner's PCs: each game, what is running, who may play, and what they wrote. Everything on this page is drawn anew
/// after each press, out of what the website said last. What is being typed or asked meanwhile is kept in the fields below.
sealed partial class Launcher
{
    internal Library.Keys owner = Library.LastTests() == null ? null : Library.Owner();
    internal List<Person> people;
    internal Rules rules;
    DateTime peopleAt = DateTime.MinValue;

    const string Managing = "Players";
    const double Wide = 1104;
    string tab = "";                  // the game this page speaks of. Empty: everybody
    string shown = "";                // the person whose page is open
    string asking = "";               // what waits for "Sure?"
    internal string notice = "";      // what was just done, or why it wasn't
    bool noticeBad, busy, putAway;
    string inviteName = "";
    HashSet<string> inviteGames = new HashSet<string>();
    string madeFor = "", madeCode = ""; // a code that was just made. It is told once, and nowhere kept
    bool madeAgain;
    TextBlock serverWord; Ellipse serverLight;

    // ------------------------------------------------------------------------------------------------ words

    string Called(string place)
    {
        bool test = place.EndsWith("-test") || place.EndsWith("-preview");
        Library.Entry game = Game((test ? place.Substring(0, place.LastIndexOf('-')) : place));
        return (game == null ? place : game.name) + (test ? " (test)" : "");
    }

    internal static string Ago(DateTime then)
    {
        return then == DateTime.MinValue ? "not yet" : Day(then) + " at " + then.ToString("h:mm tt", CultureInfo.InvariantCulture);
    }

    static string Day(DateTime then)
    {
        int days = (DateTime.Today - then.Date).Days;
        return then == DateTime.MinValue ? "not yet" : days < 1 ? "today" : days == 1 ? "yesterday" : days < 7 ? then.ToString("dddd", CultureInfo.InvariantCulture) : then.ToString("MMMM d", CultureInfo.InvariantCulture);
    }

    static string Big(string words) { return words == "" ? "" : char.ToUpperInvariant(words[0]) + words.Substring(1); }
    static string And(IList<string> names) { return names.Count == 0 ? "" : names.Count == 1 ? names[0] : string.Join(", ", names.Take(names.Count - 1)) + " and " + names[names.Count - 1]; }
    static string Some(Friend who) { return who.Name == "No name yet" ? "somebody without a name" : who.Name; }

    static bool Served(Library.Entry game) { return game != null && game.server != null && game.server.address != ""; }
    /// Every game once, also one that has only a Test version so far
    IEnumerable<Library.Entry> Everything { get { return library.games.Concat(tests == null ? new List<Library.Entry>() : tests.games.Where(one => library.games.All(each => each.id != one.id))); } }
    internal Library.Entry Game(string id) { return Everything.FirstOrDefault(one => one.id == id); }

    internal string Letter(string name, string code, bool again)
    {
        Library.Entry home = library.games.FirstOrDefault(one => Served(one) && one.Offered);
        string join = home == null ? "" : "Multiplayer, then Join next to " + home.server.name;
        if (again) return string.Join("\r\n", "Here is your code for " + Brand.Name + ":", "", code, "", home == null ? "Open the launcher, press Settings and type it there." : "Open the launcher, pick " + home.name + ", press " + join + " and type it there.", "It is only for you, so please don't pass it on. If you had one before, that one doesn't work any more.");
        return string.Join("\r\n", Brand.Locked ? "Here is your multiplayer invitation. The game needs a separate purchase or game invitation." : "You are invited to play with me.", "", "1. Get the launcher here: " + (Brand.Site != "" ? Brand.Site : Brand.Download), "2. Open it.",
            "3. Type a name for yourself and your code: " + code, "4. Open a game in your library." + (home == null ? "" : " In " + home.name + ", press " + join + " to meet me there."),
            "", "The code is only for you. If somebody else wants to come, tell me, and they get one of their own.", "Tell me what you think with Send feedback. Short is fine.");
    }

    // ------------------------------------------------------------------------------------------------ to the website and back

    /// Opens the page for a game, or for everybody.
    internal async void Manage(string game)
    {
        if (owner == null) return;
        Clean();
        tab = game;
        Paint(true);
        if (people != null && DateTime.UtcNow - peopleAt < TimeSpan.FromMinutes(1)) return;
        await Fetch();
        if (page == Managing) Paint(false);
    }

    /// For pictures: everything is known already.
    internal void Manage(string game, DateTime known) { peopleAt = known; Manage(game); }

    internal void Clean() { shown = asking = notice = inviteName = madeFor = madeCode = ""; putAway = false; inviteGames.Clear(); }

    /// Everybody who ever played. With a number, that one's page goes instead.
    async Task<string> Friends(string gone = null)
    {
        Net.Reply said = await GameAccess.Desk(gone == null ? System.Net.Http.HttpMethod.Get : System.Net.Http.HttpMethod.Delete, gone == null ? "friends" : "friends?who=" + gone, null, owner);
        if (said.Status != 200) throw new System.IO.IOException("Your server doesn't answer");
        return said.Text;
    }

    async Task Fetch()
    {
        busy = true;
        string trouble = "";
        try
        {
            string text = await Friends();
            Rules said = Rules.Read(text);
            Rules.One me = said == null ? null : said.people.FirstOrDefault(one => one.me);
            if (me != null && owner.me != "" && !me.who.Contains(Mine.Who)) // so that this PC's rounds show as the owner's own
            {
                Net.Reply met = await Net.Post(Site + "code", Library.Json.Serialize(new Dictionary<string, string> { { "who", Mine.Who }, { "code", owner.me } }));
                if (met.Status == 200) { text = await Friends(); said = Rules.Read(text); }
            }
            people = Person.Read(text);
            rules = said;
            peopleAt = DateTime.UtcNow;
        }
        catch (Exception problem) { trouble = Plain(problem).Replace(". It tries again by itself", ""); }
        busy = false;
        if (trouble != "") Note(trouble + (people == null ? ". Press Look again in a minute" : ". This is how it was " + Ago(peopleAt.ToLocalTime()) + ", and nothing can be changed just now"), true);
    }

    internal void Note(string words, bool bad = false) { notice = words == "" ? "" : words.TrimEnd('.') + "."; noticeBad = bad; }

    /// Changes something. "done" says in plain words what is different now.
    async void Do(string done, Dictionary<string, object> what, Action<string> code = null)
    {
        if (busy) return;
        busy = true;
        asking = notice = "";
        Paint(false);
        Net.Reply said = null;
        try { said = await GameAccess.Desk(System.Net.Http.HttpMethod.Post, "manage", Library.Json.Serialize(what), owner); } catch (Exception) { }
        busy = false;
        bool right = false, full = false, top = false;
        string made = "";
        try
        {
            var answer = said == null || said.Status != 200 ? null : (Dictionary<string, object>)Library.Json.DeserializeObject(said.Text);
            object one;
            right = answer != null && answer.TryGetValue("ok", out one) && one is bool && (bool)one;
            full = answer != null && answer.TryGetValue("full", out one);
            if (answer != null && answer.TryGetValue("code", out one)) made = one as string ?? "";
            Rules fresh = answer == null ? null : Rules.Read(said.Text);
            if (fresh != null) rules = fresh;
        }
        catch (Exception) { }
        if (right) { Note(done); if (code != null && made != "") { code(made); top = true; } }
        else Note(said == null || said.Status >= 500 ? "The internet doesn't answer. Nothing was changed" : full ? "The list is full, sixty people fit in. Delete somebody who doesn't play any more, then try again" : said.Status == 404 ? "The website doesn't know this yet. Nothing was changed" : "That didn't work. Nothing was changed", true);
        if (page == Managing) Paint(top);
        if (right) await AskAccess(); // this PC is one of them too
    }

    Dictionary<string, object> Word(string what, Friend who = null)
    {
        var made = new Dictionary<string, object> { { "do", what } };
        if (who == null) return made;
        if (who.may != null) made["id"] = who.may.id; else { made["who"] = who.pcs[0].who; made["name"] = who.Name == "No name yet" ? "" : who.Name; }
        return made;
    }

    string[] Every { get { return Everything.Select(one => one.id).ToArray(); } }

    void TakeAway(Friend who, Library.Entry game)
    {
        var word = Word("door", who); word["game"] = game.id; word["say"] = "out";
        Do(Served(game) && rules.Old(game) ? game.name + " is taken away from " + who.Name + ". With the code everybody shared they can still get into " + game.server.name + " " + Until(game)
            : who.Name + " can't " + (Served(game) ? "join " : "play ") + game.name + " any more. Everybody else stays in", word);
    }

    /// How long the code everybody shared still opens the server, also for somebody who was taken out.
    string Until(Library.Entry game) { return !game.Codes ? "until the next version is out and you switch that code off" : !rules.Reads(game.id) ? "until the server reads this list and that code is off" : "until you switch that code off"; }

    void LetIn(Friend who, Library.Entry game)
    {
        var word = Word("door", who); word["game"] = game.id;
        word["say"] = rules.For(game.id).open && (who.may == null || !who.may.own) ? "" : "in";
        Do(who.Name + " can join " + game.name + " again" + (Served(game) && (who.may == null || !who.may.own) && !rules.Old(game) ? ". To join " + game.server.name + " they need a code of their own" : ""), word);
    }

    void NewCode(Friend who)
    {
        var word = Word("code", who); word["known"] = Every;
        if (tab != "" && who.At(tab, rules) == Friend.Door.Shut) word["games"] = new[] { tab };
        bool had = who.may != null && who.may.own;
        Do(had ? who.Name + " has a new code. The old one doesn't work any more" : who.Name + " has a code of their own now", word, code => { madeFor = who.Name; madeCode = code; madeAgain = true; });
    }

    // ------------------------------------------------------------------------------------------------ the page

    void Paint(bool top)
    {
        var scroll = Find<ScrollViewer>("PageScroll");
        double at = scroll.VerticalOffset;
        StackPanel list = Open(Managing, 1180);
        list.IsEnabled = !busy || people == null;
        Tint(Game(tab));
        var tabs = Find<StackPanel>("TabList");
        tabs.Children.Clear();
        Find<UIElement>("Tabs").Visibility = Visibility.Visible;
        foreach (string id in new[] { "" }.Concat(Every))
        {
            string mine = id;
            var pick = new RadioButton { Style = (Style)window.Resources["Kind"], GroupName = "tabs", Content = id == "" ? "Everybody" : Called(id), IsChecked = id == tab, FontSize = 15, Width = double.NaN, MinWidth = 72, Padding = new Thickness(12, 0, 12, 0) };
            pick.Click += (s, e) => Manage(mine);
            tabs.Children.Add(pick);
        }
        serverWord = null; serverLight = null;
        if (notice != "") Tell(Find<StackPanel>("Told"), notice, noticeBad ? Server.Amber : Server.Green);
        if (Brand.Locked) Act(list, "Back to game access", () => OwnerAccess(tab == "" ? now.Entry.id : tab));
        Say(list, "Multiplayer and activity", 22, false, 14);
        Say(list, "Server codes let players join a session. They never unlock a game or a Test build.", 15, true, 4);
        if (people == null)
        {
            if (busy) Say(list, "Looking", 16, true, 8);
            else Act(list, "Look again", () => Manage(tab)).Margin = new Thickness(0, 14, 0, 0);
        }
        else
        {
            if (rules == null) Tell(list, "The website is still an older one. Who played shows here, but who may play can only be changed here once it is up to date.", Server.Amber);
            List<Friend> all = Friend.All(people, rules);
            if (madeCode != "") Made(list);
            Friend open = shown == "" ? null : all.FirstOrDefault(one => one.Id == shown || one.pcs.Any(each => each.who == shown));
            if (open != null) Alone(list, open);
            else if (tab == "") Everybody(list, all);
            else One(list, all, Game(tab));
        }
        if (top) return;
        list.UpdateLayout();
        scroll.ScrollToVerticalOffset(at);
    }

    internal void Again() { if (page == "Manage" && section == "Feedback") Dashboard(); else Paint(false); }

    TextBlock Head(Panel to, string words, double above = 34) { var made = new TextBlock { Text = words, FontSize = 21, Margin = new Thickness(0, above, 0, 10) }; to.Children.Add(made); return made; }

    static TextBlock Text(string words, double size = 15, Brush color = null)
    {
        var made = new TextBlock { Text = words, FontSize = size, TextWrapping = TextWrapping.Wrap, LineHeight = Math.Round(size * 1.45) };
        if (color != null) made.Foreground = color;
        return made;
    }
    Brush Soft { get { return (Brush)window.Resources["Soft"]; } }

    Button Act(Panel to, string words, Action press)
    {
        var made = new Button { Content = words, Style = (Style)window.Resources["Act"], HorizontalAlignment = HorizontalAlignment.Left, Margin = new Thickness(0, 0, 8, 0) };
        made.Click += (s, e) => press();
        if (to != null) to.Children.Add(made);
        return made;
    }

    /// A box with a colored edge: something the owner should read, and maybe a button that does something about it.
    Border Tell(Panel to, string words, string color, string act = "", Action press = null)
    {
        var made = new Border { Background = (Brush)window.Resources["Raised"], BorderBrush = Lamp(color), BorderThickness = new Thickness(4, 0, 0, 0), CornerRadius = new CornerRadius(4, 12, 12, 4), Padding = new Thickness(18, 11, 18, 13), Margin = new Thickness(0, 0, 0, 14) };
        var inside = new StackPanel();
        inside.Children.Add(Text(words, 16));
        if (act != "") Act(inside, act, press).Margin = new Thickness(0, 10, 0, 2);
        made.Child = inside;
        to.Children.Add(made);
        return made;
    }

    /// "Sure?" and what happens then, right where it was pressed.
    Border Sure(string words, string yes, Action press, string also = "", Action other = null)
    {
        var inside = new StackPanel();
        inside.Children.Add(Text(words, 16));
        var row = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 12, 0, 0) };
        if (yes != "")
        {
            var go = new Button { Content = yes, Style = (Style)window.Resources["Main"], Height = 38, FontSize = 15, Margin = new Thickness(0, 0, 10, 0) };
            go.Click += (s, e) => press();
            row.Children.Add(go);
        }
        if (also != "") Act(row, also, other).Height = 38;
        Act(row, yes == "" ? "All right" : "Cancel", () => { asking = ""; Again(); }).Height = 38;
        inside.Children.Add(row);
        return new Border { Background = (Brush)window.Resources["Raised"], CornerRadius = new CornerRadius(14), Padding = new Thickness(20, 14, 20, 16), Margin = new Thickness(0, 6, 0, 10), Child = inside };
    }

    internal void Ask(string what) { asking = what; notice = ""; Again(); }

    /// A row of the table: each cell has its own width, and what is left over goes to the last one.
    static Grid Cells(double[] widths, params UIElement[] cells)
    {
        var made = new Grid();
        for (int at = 0; at < cells.Length; ++at)
        {
            made.ColumnDefinitions.Add(new ColumnDefinition { Width = at < widths.Length ? new GridLength(widths[at]) : new GridLength(1, GridUnitType.Star) });
            if (cells[at] == null) continue;
            Grid.SetColumn(cells[at], at);
            made.Children.Add(cells[at]);
        }
        return made;
    }

    TextBlock Cell(string words, Brush color = null) { return new TextBlock { Text = words, FontSize = 15, Foreground = color ?? (Brush)window.Resources["Read"], TextTrimming = TextTrimming.CharacterEllipsis, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, 0, 14, 0) }; }
    Grid Top(double[] widths, params string[] names) { Grid made = Cells(widths, names.Select(one => (UIElement)new TextBlock { Text = one, FontSize = 14, Foreground = Soft }).ToArray()); made.Margin = new Thickness(0, 0, 0, 6); return made; }
    Border Rule() { return new Border { Height = 1, Background = (Brush)window.Resources["Rule"], Opacity = 0.6 }; }

    StackPanel Lit(string color, string words)
    {
        var made = new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Center };
        made.Children.Add(new Ellipse { Width = 9, Height = 9, Fill = Lamp(color), Margin = new Thickness(0, 2, 9, 0), VerticalAlignment = VerticalAlignment.Center });
        made.Children.Add(Cell(words));
        return made;
    }

    // ------------------------------------------------------------------------------------------------ one game

    void One(StackPanel list, List<Friend> all, Library.Entry game)
    {
        Head(list, "What is running", 0);
        Running(list, game);
        if (rules != null) { Head(list, "Multiplayer server access"); Rule(list, all, game); }
        List<Friend> here = all.Where(one => one.Here(game.id, rules)).ToList();
        TextBlock below = null;
        Heads(list, here.Count, 34, () => below.BringIntoView(new Rect(0, 0, 10, 420)));
        Table(list, here, game);
        if (rules != null) { below = Head(list, "Invite to multiplayer"); Inviting(list, game); }
        Head(list, "What they wrote");
        Letters(list, here, game.id);
    }

    /// "People", with a short way down to where one more is invited.
    void Heads(Panel list, int count, double above, Action down)
    {
        var row = new DockPanel { Margin = new Thickness(0, above, 0, 10) };
        if (rules != null && count > 3)
        {
            Button more = Act(null, "Invite to multiplayer", down);
            DockPanel.SetDock(more, Dock.Right); more.Margin = new Thickness(0);
            row.Children.Add(more);
        }
        row.Children.Add(new TextBlock { Text = count == 0 ? "People" : "People (" + count + ")", FontSize = 21, VerticalAlignment = VerticalAlignment.Bottom });
        list.Children.Add(row);
    }

    Border Fact(string name, UIElement value, string means, bool last = false)
    {
        var inside = new StackPanel();
        inside.Children.Add(Text(name, 14, Soft));
        inside.Children.Add(value);
        inside.Children.Add(Text(means, 14, Soft));
        return new Border { Background = (Brush)window.Resources["Raised"], CornerRadius = new CornerRadius(16), Padding = new Thickness(20, 14, 18, 17), Margin = new Thickness(0, 0, last ? 0 : 12, 0), Child = inside };
    }

    TextBlock Value(string words) { return new TextBlock { Text = words, FontSize = 19, FontWeight = FontWeights.SemiBold, Margin = new Thickness(0, 3, 0, 5), TextTrimming = TextTrimming.CharacterEllipsis, ToolTip = words }; }

    void Running(StackPanel list, Library.Entry game)
    {
        Library.Entry test = tests == null ? null : tests.games.FirstOrDefault(one => one.id == game.id);
        UIElement server;
        string means;
        if (Served(game))
        {
            Server.Stand stand = ServerStatus(every.First(one => one.Entry.Place == game.id));
            var row = new StackPanel { Orientation = Orientation.Horizontal };
            serverLight = new Ellipse { Width = 11, Height = 11, Fill = Lamp(stand.Light), Margin = new Thickness(0, 1, 10, 0), VerticalAlignment = VerticalAlignment.Center };
            serverWord = Value(stand.Word);
            row.Children.Add(serverLight); row.Children.Add(serverWord);
            server = row;
            means = "This is where friends meet when they press Join " + game.server.name + ".";
        }
        else { server = Value("No dedicated server"); means = game.Private ? "Private hosts can invite friends." : "Solo play only."; }
        list.Children.Add(Cells(new[] { Wide / 3 + 4, Wide / 3 + 4 },
            Fact("Official version", Value(!game.Offered ? "Nothing out yet" : game.number + game.date == "" ? "Out" : (game.number != "" ? game.number + (game.date != "" ? ", " : "") : "") + game.date), "For players with Official access."),
            Fact("Home Test build", Value(test == null || !test.Offered ? "None" : Built(test)), "Invited testers get a separate preview."),
            Fact(Served(game) ? game.server.name + ", the friends' server" : "The friends' server", server, means, true)));
    }

    static string Built(Library.Entry one)
    {
        DateTime made;
        return one.build.Length > 13 && DateTime.TryParseExact(one.build.Substring(0, 13), "yyyyMMdd-HHmm", CultureInfo.InvariantCulture, DateTimeStyles.None, out made) ? made.ToString("MMMM d, h:mm tt", CultureInfo.InvariantCulture) : one.date != "" ? one.date : one.build;
    }

    /// The server card keeps up while the page is open.
    void Watch()
    {
        string watching = page == "Manage" && section == "Servers" ? focusGame : page == Managing ? tab : "";
        if (watching == "") return;
        Shelf one = every.FirstOrDefault(each => each.Entry.Place == watching);
        if (one == null || !Served(one.Entry)) return;
        if (one.Entry.server.asking != "" && DateTime.UtcNow - one.Asked > TimeSpan.FromSeconds(8)) AskServer(one);
        if (serverWord == null) return;
        Server.Stand stand = ServerStatus(one);
        serverWord.Text = stand.Word;
        serverLight.Fill = Lamp(stand.Light);
    }

    void Rule(StackPanel list, List<Friend> all, Library.Entry game)
    {
        Rules.Rule rule = rules.For(game.id);
        string server = Served(game) ? game.server.name : "";
        var both = new Grid();
        both.ColumnDefinitions.Add(new ColumnDefinition()); both.ColumnDefinitions.Add(new ColumnDefinition());
        for (int side = 0; side < 2; ++side)
        {
            bool open = side == 0;
            if (!open && rule.open && Rules.Locks(game))
            {
                var not = new StackPanel();
                not.Children.Add(new TextBlock { Text = "Only people I let in", FontSize = 17, FontWeight = FontWeights.SemiBold, Foreground = Soft });
                not.Children.Add(Text("Not yet. The version friends have now knows only the code everybody shared, so this would lock everybody out of " + server + ", you too.", 15, Soft));
                var later = new Border { BorderBrush = Lamp("#2E2745"), BorderThickness = new Thickness(1.5), CornerRadius = new CornerRadius(16), Padding = new Thickness(20, 15, 20, 17), Margin = new Thickness(6, 0, 0, 0), Child = not };
                Grid.SetColumn(later, side);
                both.Children.Add(later);
                continue;
            }
            var words = new StackPanel();
            words.Children.Add(new TextBlock { Text = open ? "Everyone with server access" : "Only people I let in", FontSize = 17, FontWeight = FontWeights.SemiBold });
            words.Children.Add(Text(open ? "Game access is managed separately." + (server == "" ? "" : " Joining " + server + " still takes a code from you.") : "Players need individual permission to join the server.", 15, Soft));
            var pick = new RadioButton { Style = (Style)window.Resources["Either"], GroupName = "rule", Content = words, IsChecked = rule.open == open, Margin = new Thickness(open ? 0 : 6, 0, open ? 6 : 0, 0) };
            pick.Click += (s, e) => { if (rule.open != open) Ask(open ? "open" : "shut"); else { asking = ""; Again(); } };
            Grid.SetColumn(pick, side);
            both.Children.Add(pick);
        }
        list.Children.Add(both);

        bool safe = server == "" || (owner != null && owner.me != ""); // the owner has a code that no switch locks out
        const string First = " First you need a code of your own, or you would lock yourself out too. Ask the Lead to make you one.";
        if (asking == "open") list.Children.Add(Sure("Open " + game.name + " to everybody? This changes server permissions only. People you took out stay out.", "Yes, open it", () => Set(game, true, false, null, game.name + " server access is open")));
        if (asking == "shut")
        {
            List<Friend> stay = all.Where(one => !one.Mine && one.pcs.Count > 0 && one.At(game.id, rules) == Friend.Door.Open && one.Rounds(game.id).Count > 0).ToList();
            string words = "Close " + game.name + " to everybody you didn't let in? They can't open it any more. The files they have stay on their PC." + (server != "" && rule.shared ? " The code everybody shared stops opening " + server + " too." : "");
            if (!safe) list.Children.Add(Sure(words + First, "", null));
            else if (stay.Count == 0) list.Children.Add(Sure(words, "Yes, close it", () => Set(game, false, false, null, "Only people you let in can join " + game.name + " now")));
            else list.Children.Add(Sure(words + " " + Big(And(stay.Select(one => Some(one)).Take(6).ToList())) + (stay.Count > 6 ? " and " + (stay.Count - 6) + " more" : "") + " played it so far.", stay.Count == 1 ? "Close it, but they stay in" : "Close it, but these " + stay.Count + " stay in",
                () => Set(game, false, false, stay, "Only people you let in can join " + game.name + " now. Current players keep server access"), "Close it for them too", () => Set(game, false, false, null, "Only people you let in can join " + game.name + " now")));
        }
        if (server == "") return;

        // the changeover from one code for all to a code for each
        List<string> without = all.Where(one => !one.Mine && (one.may == null || !one.may.own) && one.May(game.id, rules) && one.Rounds(game.id).Any(go => go.server)).Select(one => Some(one)).ToList();
        if (!rules.Reads(game.id)) { Tell(list, server + " doesn't read this list yet. Until it does, only the code everybody shared opens it, and nobody can be taken out there.", Server.Amber).Margin = new Thickness(0, 12, 0, 0); return; }
        const string Older = " Leave it on until everybody has the newest version: older ones know no other code.";
        List<string> behind = !game.Codes ? new List<string>() : all.Where(one => !one.Mine && one.May(game.id, rules)).Where(one => { Person.Go last = one.Rounds(game.id).LastOrDefault(go => go.game == game.id); return last != null && string.CompareOrdinal(last.build, game.build) < 0; }).Select(one => Some(one)).ToList();
        if (rule.shared && !game.Codes)
        {
            Tell(list, "The code everybody shared opens " + server + ", and the version friends have now knows no other. Give each person a code of their own already: it counts from the next version on. Then the shared one can be switched off here.", Server.Amber).Margin = new Thickness(0, 12, 0, 0);
            return;
        }
        if (!rule.shared)
        {
            const string On = "Switch the shared code back on";
            if (!game.Codes) Tell(list, "The code everybody shared is off, and the version friends have now knows no other. So nobody can join " + server + " with the launcher until the next version is out" + (rule.open ? ", or until you switch that code back on." : "."), Server.Amber, rule.open ? On : "", () => Ask("shared on")).Margin = new Thickness(0, 12, 0, 0);
            else
            {
                var row = new DockPanel { Margin = new Thickness(0, 12, 0, 0) };
                Button back = rule.open ? Act(null, On, () => Ask("shared on")) : null;
                if (back != null) { DockPanel.SetDock(back, Dock.Right); back.Margin = new Thickness(12, 0, 0, 0); row.Children.Add(back); }
                row.Children.Add(Lit(Server.Green, "Each person needs a code of their own to join " + server + ". The one everybody shared is off."));
                list.Children.Add(row);
            }
            if (asking == "shared on") list.Children.Add(Sure("Switch it back on? Whoever knows the old code can join " + server + " again, also people you never met. It is only meant for a short while.", "Yes, switch it on", () => Set(game, true, true, null, "The code everybody shared opens " + server + " again")));
            return;
        }
        Tell(list, "The code everybody shared still opens " + server + ". Give each person a code of their own first, then switch it off." + (without.Count == 0 ? " Everybody who played there has one." : " " + Big(And(without.Take(6).ToList())) + (without.Count > 6 ? " and " + (without.Count - 6) + " more" : "") + (without.Count == 1 ? " has" : " have") + " none yet.") + Older + (behind.Count == 0 ? "" : " " + Big(And(behind.Take(6).ToList())) + (behind.Count > 6 ? " and " + (behind.Count - 6) + " more" : "") + " last played an older one."), Server.Amber, "Switch the shared code off", () => Ask("shared off")).Margin = new Thickness(0, 12, 0, 0);
        if (asking == "shared off") list.Children.Add(!safe ? Sure("Switch it off?" + First, "", null)
            : Sure("Switch it off? From then on only codes of their own open " + server + "." + (without.Count == 0 ? "" : " " + Big(And(without.Take(6).ToList())) + (without.Count > 6 ? " and the others" : "") + " can't join until you give them one.") + (behind.Count == 0 ? "" : " " + Big(And(behind.Take(6).ToList())) + (behind.Count > 6 ? " and the others" : "") + " must get the newest version first, which their launcher does by itself.") + " Whoever has a code and that version stays in.", "Yes, switch it off", () => Set(game, rule.open, false, null, "The shared code is off. Only codes of their own open " + server + " now")));
    }

    void Set(Library.Entry game, bool open, bool shared, List<Friend> stay, string done)
    {
        var word = Word("rule"); word["game"] = game.id; word["open"] = open; word["shared"] = shared;
        if (stay != null) word["stay"] = stay.Select(one => new Dictionary<string, object> { { "who", one.pcs[0].who }, { "name", one.Name } }).ToArray();
        Do(done, word);
    }

    // ------------------------------------------------------------------------------------------------ people

    static readonly double[] Columns = { 196, 158, 178, 92, 104, 78 };

    void Table(StackPanel list, List<Friend> here, Library.Entry game)
    {
        if (here.Count == 0) { Say(list, "Nobody yet. Whoever you invite shows up here, and whoever plays it for a minute.", 16, true); return; }
        list.Children.Add(Top(Columns, "Name", "Their code", "Last there", "Played", "On the server", "Crashes", ""));
        foreach (Friend each in here)
        {
            Friend who = each;
            List<Person.Go> rounds = who.Rounds(game.id);
            int server = rounds.Count(one => one.server), fell = rounds.Count(one => one.end == "crashed");
            var name = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            name.Children.Add(new TextBlock { Text = who.Name, FontSize = 17, FontWeight = FontWeights.SemiBold, TextTrimming = TextTrimming.CharacterEllipsis });
            name.Children.Add(new TextBlock { Text = who.Mine ? "That's you" : (who.Called != "" ? "Goes by " + who.Called : who.Since == DateTime.MinValue ? "" : "Since " + Day(who.Since)), FontSize = 13, Foreground = Soft, TextTrimming = TextTrimming.CharacterEllipsis });
            var link = new Button { Content = name, Padding = new Thickness(10, 4, 10, 5), Margin = new Thickness(-10, 0, 10, 0), HorizontalContentAlignment = HorizontalAlignment.Stretch, ToolTip = "Everything about " + who.Name };
            System.Windows.Automation.AutomationProperties.SetName(link, "Everything about " + who.Name);
            link.Click += (s, e) => Alone(who.Id);
            Friend.Door at = who.At(game.id, rules);
            var doing = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Right, VerticalAlignment = VerticalAlignment.Center };
            if (rules != null) Doors(doing, who, game, at, false);
            Grid row = Cells(Columns, link, CodeState(who, at), Cell(Big(Day(who.Latest(game.id)))), Cell(rounds.Count == 0 ? "" : Person.Time(rounds.Sum(one => one.minutes)).Replace("less than a minute", "1 min")), Cell(rounds.Count == 0 ? "" : server == 0 ? "No" : server == rounds.Count ? "Yes" : server + " of " + rounds.Count + " times"), Cell(rounds.Count == 0 ? "" : fell == 0 ? "None" : fell.ToString(), fell > 0 ? Lamp(Server.Amber) : null), doing);
            row.MinHeight = 58;
            list.Children.Add(Rule());
            list.Children.Add(row);
            if (who.Codes > 1 && !who.Mine) list.Children.Add(Leak(who));
            Asked(list, who, game);
        }
        list.Children.Add(Rule());
    }

    /// A code on more than one PC is how one shows that was passed on.
    TextBlock Leak(Friend who)
    {
        TextBlock made = Text("This code is used on " + who.Codes + " PCs, since " + And(who.may.used.Values.Select(one => Day(Person.Clock(one))).Distinct().ToList()) + ". If " + who.Name + " has only one PC, somebody else has the code. A new code ends this one everywhere, and you give it only to " + who.Name + ".", 14, Lamp(Server.Amber));
        made.Margin = new Thickness(0, 0, 0, 12);
        return made;
    }

    UIElement CodeState(Friend who, Friend.Door at)
    {
        if (rules == null) return new TextBlock();
        if (who.Mine) return Lit(Server.Green, "Yours");
        if (at == Friend.Door.Out) return Lit(Server.Red, "Taken away");
        if (who.may == null || !who.may.own) return Lit(at == Friend.Door.Shut ? Server.Red : Server.Grey, "None yet");
        return who.Codes == 0 ? Lit(Server.Amber, "Not used yet") : who.Codes == 1 ? Lit(Server.Green, "Used") : Lit(Server.Amber, "On " + who.Codes + " PCs");
    }

    void Doors(Panel to, Friend who, Library.Entry game, Friend.Door at, bool far)
    {
        if (at == Friend.Door.Mine) return;
        string key = who.Id + " " + game.id;
        if (!far && at != Friend.Door.Out) Act(to, who.may != null && who.may.own ? "New code" : "Give a code", () => { if (who.may != null && who.may.own) Ask("code " + key); else NewCode(who); });
        if (at == Friend.Door.Out) Act(to, "Let back in", () => Ask("in " + key));
        else if (at == Friend.Door.Shut) Act(to, "Let in", () => Ask("in " + key));
        else Act(to, "Take away access", () => Ask("out " + key));
        ((FrameworkElement)to.Children[to.Children.Count - 1]).Margin = new Thickness(0);
    }

    /// The question that belongs to this row, if there is one.
    void Asked(Panel list, Friend who, Library.Entry game)
    {
        string key = who.Id + " " + game.id, server = Served(game) ? game.server.name : "";
        if (asking == "out " + key) list.Children.Add(Sure("Take " + game.name + " away from " + who.Name + "? " + (server == "" ? "Their launcher no longer opens or updates it." : rules.Old(game) ? "Their launcher no longer opens or updates it. But the code everybody shared still opens " + server + ", so they can get in there with it " + Until(game) + "."
            : "They can't join " + server + " any more, and their launcher no longer opens or updates " + game.name + ". If they are there right now, they are sent off in a minute or two.") + " The files they have stay on their PC, and so do their saves. Everybody else stays in.", "Yes, take it away", () => TakeAway(who, game)));
        if (asking == "in " + key) list.Children.Add(Sure("Let " + who.Name + " into " + game.name + "?" + (who.may != null && who.may.own ? " Their code works again as before." : server == "" || rules.Old(game) ? "" : " To join " + server + " they also need a code of their own."), "Yes, let them in", () => LetIn(who, game)));
        if (asking == "code " + key) list.Children.Add(Sure("Make a new code for " + who.Name + "? The old one stops working in a minute or two" + (who.Codes > 1 ? ", on all " + who.Codes + " PCs" : "") + ". They type the new one once. What they built and saved stays.", "Yes, make a new one", () => NewCode(who)));
    }

    // ------------------------------------------------------------------------------------------------ an invite

    void Inviting(StackPanel list, Library.Entry here)
    {
        Say(list, "Each person gets a code of their own. So you can take it away from one without the others noticing.", 16, true);
        Library.Entry late = library.games.FirstOrDefault(one => Served(one) && one.Offered && !one.Codes && (here == null || one == here));
        if (late != null) Say(list, "For joining " + late.server.name + " it counts from the next version of " + late.name + " on. Game purchases and invitations are separate.", 15, true, 4);
        if (inviteGames.Count == 0) foreach (Library.Entry one in library.games) if (here == null || one == here) inviteGames.Add(one.id);
        var row = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 12, 0, 0) };
        var name = new TextBox { Text = inviteName, MaxLength = 20, Width = 250 };
        System.Windows.Automation.AutomationProperties.SetName(name, "Their name");
        name.TextChanged += (s, e) => inviteName = name.Text;
        var side = new StackPanel();
        side.Children.Add(Text("Their name", 14, Soft));
        name.Margin = new Thickness(0, 4, 0, 0);
        side.Children.Add(name);
        row.Children.Add(side);
        var may = new StackPanel { Margin = new Thickness(28, 0, 0, 0) };
        may.Children.Add(Text("Let them into", 14, Soft));
        var ticks = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 12, 0, 0) };
        foreach (Library.Entry each in library.games)
        {
            Library.Entry game = each;
            var tick = new CheckBox { Content = game.name, IsChecked = inviteGames.Contains(game.id), FontSize = 16, Margin = new Thickness(0, 0, 24, 0) };
            tick.Click += (s, e) => { if (tick.IsChecked == true) inviteGames.Add(game.id); else inviteGames.Remove(game.id); };
            ticks.Children.Add(tick);
        }
        may.Children.Add(ticks);
        row.Children.Add(may);
        list.Children.Add(row);
        Say(list, "A game you leave out stays for them as it is for everybody.", 14, true, 10);
        var go = new Button { Content = "Make a code", Style = (Style)window.Resources["Main"], Height = 46, FontSize = 16, HorizontalAlignment = HorizontalAlignment.Left, Margin = new Thickness(0, 14, 0, 0) };
        Action make = () =>
        {
            string called = inviteName.Trim();
            if (called == "") { Note("Type their name first, so you know whose code it is", true); Paint(true); return; }
            var word = Word("invite"); word["name"] = called; word["games"] = inviteGames.ToArray(); word["known"] = Every;
            Do(called + " has a code. Copy the invite below and send it to them", word, code => { madeFor = called; madeCode = code; madeAgain = false; inviteName = ""; });
        };
        go.Click += (s, e) => make();
        name.PreviewKeyDown += (s, e) => { if (e.Key == System.Windows.Input.Key.Enter) { make(); e.Handled = true; } };
        list.Children.Add(go);
    }

    internal void Given(string name, string code, bool again) { madeFor = name; madeCode = code; madeAgain = again; Paint(true); }
    internal void Alone(string person) { shown = person; asking = notice = ""; Paint(true); }

    /// The code, once. After this it exists only with the person who got it.
    void Made(StackPanel list)
    {
        string words = Letter(madeFor, madeCode, madeAgain);
        var inside = new StackPanel();
        inside.Children.Add(new TextBlock { Text = "For " + madeFor, FontSize = 18, FontWeight = FontWeights.SemiBold });
        inside.Children.Add(Text("This code shows only now. If it gets lost, make a new one.", 15, Soft));
        var text = new TextBox { Text = words, IsReadOnly = true, TextWrapping = TextWrapping.Wrap, FontSize = 15, Margin = new Thickness(0, 12, 0, 0) };
        System.Windows.Automation.AutomationProperties.SetName(text, "The invite");
        inside.Children.Add(text);
        var row = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 14, 0, 0) };
        Action<Button, string> copy = (button, what) => { try { Clipboard.SetText(what); button.Content = "Copied"; } catch (Exception) { button.Content = "Try again"; } };
        var all = new Button { Content = "Copy the invite", Style = (Style)window.Resources["Main"], Height = 44, FontSize = 16, Margin = new Thickness(0, 0, 12, 0) };
        all.Click += (s, e) => copy(all, words);
        row.Children.Add(all);
        string only = madeCode;
        Button bare = null;
        bare = Act(row, "Copy only the code", () => copy(bare, only)); bare.Height = 44;
        Act(row, "Done", () => { madeFor = madeCode = notice = ""; Again(); }).Height = 44;
        inside.Children.Add(row);
        list.Children.Add(new Border { Background = (Brush)window.Resources["Raised"], CornerRadius = new CornerRadius(16), Padding = new Thickness(22, 18, 22, 20), Margin = new Thickness(0, 0, 0, 26), Child = inside });
    }

    // ------------------------------------------------------------------------------------------------ what they wrote

    sealed class Note_ { internal Friend who; internal Person pc; internal Person.Letter one; }

    void Letters(StackPanel list, List<Friend> from, string game)
    {
        List<Note_> all = from.SelectMany(who => who.pcs.SelectMany(pc => pc.letters.Where(one => Friend.Of(one.game, game)).Select(one => new Note_ { who = who, pc = pc, one = one }))).OrderByDescending(one => one.one.At).ToList();
        List<Note_> fresh = all.Where(one => !one.one.done).ToList(), done = all.Where(one => one.one.done).ToList();
        if (fresh.Count == 0) Say(list, all.Count == 0 ? "Nothing yet." : "Everything is put away.", 16, true);
        foreach (string kind in new[] { "bug", "idea", "" })
        {
            List<Note_> some = fresh.Where(one => (one.one.kind == "bug" || one.one.kind == "idea" ? one.one.kind : "") == kind).ToList();
            if (some.Count == 0) continue;
            string name = kind == "bug" ? (some.Count == 1 ? "1 bug" : some.Count + " bugs") : kind == "idea" ? (some.Count == 1 ? "1 idea" : some.Count + " ideas") : "Everything else";
            list.Children.Add(new TextBlock { Text = name, FontSize = 17, FontWeight = FontWeights.SemiBold, Foreground = kind == "bug" ? Lamp(Server.Red) : (Brush)window.Resources["Ink"], Margin = new Thickness(0, 10, 0, 6) });
            foreach (Note_ one in some.Take(40)) Letter(list, one, game == "");
        }
        if (done.Count == 0) return;
        Act(list, putAway ? "Hide what is done" : "Show what is done (" + done.Count + ")", () => { putAway = !putAway; Again(); }).Margin = new Thickness(0, 14, 0, 6);
        if (putAway) foreach (Note_ one in done.Take(40)) Letter(list, one, game == "");
    }

    void Letter(StackPanel list, Note_ post, bool named)
    {
        var words = new StackPanel();
        words.Children.Add(Text(post.one.text, 16));
        string from = post.one.name != "" ? post.one.name : post.who.Name;
        words.Children.Add(Text(from + ", " + Ago(post.one.At) + ". " + Called(post.one.game) + (post.one.build.Length < 14 ? "" : ", version of " + Built(new Library.Entry { build = post.one.build })) + (post.one.pc == "" ? "" : ". " + post.one.pc), 13, Soft));
        var row = new DockPanel();
        Button away = Act(null, post.one.done ? "Not done yet" : "Done", async () =>
        {
            if (busy) return;
            busy = true;
            bool done = !post.one.done;
            Net.Reply said = null;
            try { said = await GameAccess.Desk(System.Net.Http.HttpMethod.Post, "manage", Library.Json.Serialize(new Dictionary<string, object> { { "do", "done" }, { "who", post.pc.who }, { "at", post.one.at }, { "done", done } }), owner); } catch (Exception) { }
            busy = false;
            if (said != null && said.Status == 200 && said.Text.Contains("true")) { post.one.done = done; notice = ""; } else Note("The internet doesn't answer. Nothing was changed", true);
            if (page == Managing || (page == "Manage" && section == "Feedback")) Again();
        });
        away.VerticalAlignment = VerticalAlignment.Top;
        away.Margin = new Thickness(20, 0, 0, 0);
        DockPanel.SetDock(away, Dock.Right);
        row.Children.Add(away);
        row.Children.Add(words);
        list.Children.Add(new Border { Background = (Brush)window.Resources["Raised"], CornerRadius = new CornerRadius(14), Padding = new Thickness(20, 13, 16, 14), Margin = new Thickness(0, 0, 0, 8), Opacity = post.one.done ? 0.6 : 1, Child = row });
    }

    // ------------------------------------------------------------------------------------------------ everybody

    void Everybody(StackPanel list, List<Friend> all)
    {
        TextBlock below = null;
        Heads(list, all.Count, 0, () => below.BringIntoView(new Rect(0, 0, 10, 420)));
        if (people.Count >= 60) Tell(list, "Sixty players are all that fit. What anybody new plays or writes waits on their PC until you delete somebody who doesn't play any more. It comes by itself within an hour after that.", Server.Amber);
        if (all.Count == 0) Say(list, "Nobody yet. Whoever you invite shows up here, and whoever plays for a minute.", 16, true);
        else
        {
            double[] widths = new[] { 210.0 }.Concat(library.games.Select(one => Math.Min(170, 480.0 / library.games.Count))).Concat(new[] { 150.0, 110.0 }).ToArray();
            list.Children.Add(Top(widths, new[] { "Name" }.Concat(library.games.Select(one => one.name)).Concat(new[] { "Their code", "Played", "Last there" }).ToArray()));
            foreach (Friend each in all)
            {
                Friend who = each;
                var cells = new List<UIElement>();
                var name = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
                name.Children.Add(new TextBlock { Text = who.Name, FontSize = 17, FontWeight = FontWeights.SemiBold, TextTrimming = TextTrimming.CharacterEllipsis });
                if (who.Mine || who.Called != "") name.Children.Add(new TextBlock { Text = who.Mine ? "That's you" : "Goes by " + who.Called, FontSize = 13, Foreground = Soft, TextTrimming = TextTrimming.CharacterEllipsis });
                cells.Add(name);
                foreach (Library.Entry game in library.games)
                {
                    Friend.Door at = who.At(game.id, rules);
                    cells.Add(at == Friend.Door.Out ? Lit(Server.Red, "Taken away") : at == Friend.Door.Shut ? Lit(Server.Grey, "Not let in") : Lit(Server.Green, "May play"));
                }
                cells.Add(CodeState(who, Friend.Door.Open));
                int minutes = who.Rounds("").Sum(one => one.minutes);
                cells.Add(Cell(who.Rounds("").Count == 0 ? "" : Person.Time(minutes).Replace("less than a minute", "1 min")));
                cells.Add(Cell(Big(Day(who.Last))));
                Grid inside = Cells(widths, cells.ToArray());
                inside.MinHeight = 38;
                var row = new Button { Content = inside, Padding = new Thickness(12, 8, 12, 8), Margin = new Thickness(-12, 0, -12, 0), HorizontalContentAlignment = HorizontalAlignment.Stretch };
                System.Windows.Automation.AutomationProperties.SetName(row, "Everything about " + who.Name);
                row.Click += (s, e) => Alone(who.Id);
                list.Children.Add(Rule());
                list.Children.Add(row);
            }
            list.Children.Add(Rule());
            Say(list, "Click a name for everything about that person.", 14, true, 8);
        }
        if (rules != null) { below = Head(list, "Invite to multiplayer"); Inviting(list, null); }
        Head(list, "What they wrote");
        Letters(list, all, "");
        if (all.Any(one => one.Rounds("").Count > 0)) Act(list, "Open every round as a table", Table).Margin = new Thickness(0, 26, 0, 0);
    }

    // ------------------------------------------------------------------------------------------------ one person

    void Alone(StackPanel list, Friend who)
    {
        Back(list, tab == "" ? "Everybody" : Called(tab), () => { shown = asking = notice = ""; Paint(true); });
        list.Children.Add(new TextBlock { Text = who.Name, FontSize = 30, TextTrimming = TextTrimming.CharacterEllipsis, Margin = new Thickness(0, 4, 0, 0) });
        Say(list, (who.Mine ? "That's you. " : who.Called != "" ? "Goes by " + who.Called + ". " : "") + (who.Since == DateTime.MinValue ? "" : "Since " + Day(who.Since) + ". ") + "Last there " + Ago(who.Last) + ".", 15, true, 2);
        var left = new StackPanel { Margin = new Thickness(0, 0, 40, 0) };
        var right = new StackPanel();
        list.Children.Add(Cells(new[] { 520.0 }, left, right));

        if (rules != null && !who.Mine)
        {
            Head(left, "Their code", 26);
            left.Children.Add(CodeState(who, Friend.Door.Open));
            Say(left, who.may == null || !who.may.own ? "They need a server invitation to join." : who.Codes == 0 ? "Made " + Day(Person.Clock(who.may.coded)) + ". They haven't typed it yet." : who.Codes == 1 ? "Typed " + Day(Person.Clock(who.may.used.Values.First())) + ". It is on one PC." : "", 15, true, 4);
            if (who.Codes > 1) left.Children.Add(Leak(who));
            bool had = who.may != null && who.may.own;
            Act(left, had ? "New code" : "Give a code", () => { if (had) Ask("code " + who.Id + " "); else NewCode(who); }).Margin = new Thickness(0, 10, 0, 0);
            Asked(left, who, new Library.Entry());
        }
        Head(left, "Which games", 26);
        foreach (Library.Entry game in library.games)
        {
            Friend.Door at = who.At(game.id, rules);
            var buttons = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Right, VerticalAlignment = VerticalAlignment.Center };
            if (rules != null) Doors(buttons, who, game, at, true);
            Grid row = Cells(new[] { 170.0, 130.0 }, Cell(game.name, (Brush)window.Resources["Ink"]), at == Friend.Door.Out ? Lit(Server.Red, "Taken away") : at == Friend.Door.Shut ? Lit(Server.Grey, "Not let in") : Lit(Server.Green, "May play"), buttons);
            row.MinHeight = 48;
            left.Children.Add(Rule());
            left.Children.Add(row);
            Asked(left, who, game);
        }
        left.Children.Add(Rule());

        List<Person.Go> rounds = who.Rounds("");
        Head(right, "How they played", 26);
        if (rounds.Count == 0) Say(right, "Not at all yet.", 16, true);
        foreach (string line in new Person { played = rounds }.Lines(Called)) Say(right, line, 16, false, 2);
        bool told = false; // the newest one is open, the others open with a click
        foreach (Person.Go one in Enumerable.Reverse(rounds).Take(60))
        {
            Say(right, Called(one.game) + ", " + Person.Time(one.minutes) + (one.server ? " on the server" : ""), 16, false, 16);
            Say(right, Big(Ago(one.At)) + (one.end == "crashed" ? ". It crashed" : "") + (one.open > one.minutes + 9 ? ". It was open for " + Person.Time(one.open) : "") + ".", 14, true, 1);
            if (one.did == null || one.did.Count == 0) continue;
            Grid facts = Facts(one.did);
            facts.Visibility = told ? Visibility.Collapsed : Visibility.Visible;
            if (told)
            {
                Button more = null;
                more = Word(right, "How far they got", () => { more.Visibility = Visibility.Collapsed; facts.Visibility = Visibility.Visible; });
            }
            right.Children.Add(facts);
            told = true;
        }
        Head(list, "What they wrote");
        Letters(list, new List<Friend> { who }, "");
        if (who.Mine) return;
        Act(list, "Delete everything about " + who.Name, () => Ask("drop")).Margin = new Thickness(0, 30, 0, 0);
        bool stays = who.may != null && who.may.games.ContainsValue("out");
        if (asking == "drop") list.Children.Add(Sure("Delete how long " + who.Name + " played, what they wrote" + (who.may != null && who.may.own ? ", and their code" : "") + "? It can't be brought back." + (stays ? " That you took a game away from them stays." : ""), "Yes, delete it", () => Drop(who)));
    }

    async void Drop(Friend who)
    {
        if (busy) return;
        busy = true;
        asking = "";
        Again();
        string trouble = "";
        foreach (Person pc in who.pcs) { try { await Friends(pc.who); } catch (Exception problem) { trouble = Plain(problem).Replace(". It tries again by itself", ""); break; } people.Remove(pc); }
        busy = false;
        if (trouble != "") { Note(trouble + ". Not everything was deleted", true); if (page == Managing) Again(); return; }
        shown = "";
        if (who.may != null) { var word = Word("drop"); word["id"] = who.may.id; Do("Everything about " + who.Name + " is deleted", word); return; }
        Note("Everything about " + who.Name + " is deleted");
        if (page == Managing) Paint(true);
    }

    /// What a game said about a round, one under the other.
    Grid Facts(Dictionary<string, string> did)
    {
        var made = new Grid { Margin = new Thickness(0, 6, 0, 4) };
        made.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(170) });
        made.ColumnDefinitions.Add(new ColumnDefinition());
        foreach (var one in did)
        {
            int row = made.RowDefinitions.Count;
            made.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            for (int side = 0; side < 2; side++)
            {
                TextBlock cell = Text(side == 0 ? one.Key : one.Value, 14, side == 0 ? Soft : null);
                cell.Margin = new Thickness(0, 0, 12, 2);
                Grid.SetRow(cell, row); Grid.SetColumn(cell, side);
                made.Children.Add(cell);
            }
        }
        return made;
    }

    void Table()
    {
        try
        {
            string file = System.IO.Path.Combine(Library.Root, "Who played.csv");
            File.WriteAllText(file, Person.Table(people, Called), new System.Text.UTF8Encoding(true));
            Process.Start(file);
        }
        catch (Exception problem) { MessageBox.Show(Plain(problem) + ".", Brand.Name); } // Excel holds the last one open
    }
}
