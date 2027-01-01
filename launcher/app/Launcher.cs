using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;
using System.Windows.Shapes;
using System.Windows.Threading;

[assembly: System.Runtime.Versioning.TargetFramework(".NETFramework,Version=v4.8", FrameworkDisplayName = ".NET Framework 4.8")]

sealed partial class Launcher
{
    /// One game, as this PC has it.
    internal sealed class Shelf
    {
        internal Library.Entry Entry;
        internal Install Install;
        internal bool Working, Waits;     // files are changing. Or: it is in line behind another game
        internal bool Leaving;            // it is being uninstalled
        internal string Trouble = "";
        internal double Checked = -1;     // how far looking through the files is
        internal Process Running;
        internal bool Starting;           // somebody pressed the button, and the game isn't there yet
        internal bool CheckingUpdate;
        internal bool Busy { get { return Starting || CheckingUpdate || Running != null; } }
        internal Round Round;             // how long it is being played
        internal bool Joined;             // it was started to go to the friends' server
        internal Server.State Server = new Server.State();
        internal DateTime Asked = DateTime.MinValue, Tried = DateTime.MinValue, Opened = DateTime.MinValue;
        internal string Had = "";         // the version its server had when it was last open
        internal Action Then;             // what somebody pressed and waits for until the new version is there
        List<Saves.Spot> saved = new List<Saves.Spot>();
        DateTime counted = DateTime.MinValue;
        internal void Forget() { counted = DateTime.MinValue; }
        /// Looked up again now and then: the game saves while the launcher is open.
        internal List<Saves.Spot> Saved
        {
            get
            {
                if (Entry.open != "" && DateTime.UtcNow - counted > TimeSpan.FromSeconds(5)) { counted = DateTime.UtcNow; saved = Saves.In(Entry.Saves); }
                return saved;
            }
        }
        internal Shelf Other; // the same game in its other kind: a test version, or the official one
        internal bool Tests { get { return Entry.Tests; } }
        internal bool There { get { return Install.Any; } }
        internal bool Offered { get { return Entry.Offered; } }
        internal bool Ready { get { return Install.Ready; } }
        internal bool Newest { get { return Install.Build == Entry.build; } }
    }

    internal readonly Window window;
    internal readonly List<Shelf> shelves = new List<Shelf>(); // what the list on the left shows
    readonly List<Shelf> every = new List<Shelf>(); // with the other kinds behind them
    readonly DispatcherTimer timer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(500) };
    Library library, tests; // home builds for the owner, separate preview builds for invited testers
    Shelf now;
    DateTime look = DateTime.MinValue;
    bool looking;
    internal bool offline;
    string page = "";
    static readonly Settings settings = Settings.Now;
    static Settings Mine { get { return settings; } }
    static string Self { get { return Assembly.GetExecutingAssembly().Location; } }
    static Version Version { get { return Assembly.GetExecutingAssembly().GetName().Version; } }

    internal T Find<T>(string name) { return (T)window.FindName(name); }
    static Stream Inside(string name) { return Assembly.GetExecutingAssembly().GetManifestResourceStream(name); }
    internal static string Words(string name) { using (var from = new StreamReader(Inside(name))) return from.ReadToEnd(); }

    static readonly Dictionary<string, BitmapImage> pictures = new Dictionary<string, BitmapImage>();
    static BitmapImage Picture(Library.Entry game, int width)
    {
        BitmapImage made;
        string id = game.id + "|" + game.picture + "|";
        if (pictures.TryGetValue(id + width, out made)) return made;
        Stream from = Inside(game.id + ".jpg");
        if (from == null)
        {
            if (!File.Exists(Fetched(game))) return null;
            from = new MemoryStream(File.ReadAllBytes(Fetched(game)));
        }
        made = new BitmapImage();
        made.BeginInit();
        made.CacheOption = BitmapCacheOption.OnLoad;
        if (width > 0) made.DecodePixelWidth = width;
        made.StreamSource = from;
        made.EndInit();
        return pictures[id + width] = made;
    }

    internal static string Fetched(Library.Entry game) { byte[] name = System.Text.Encoding.UTF8.GetBytes(game.picture); return System.IO.Path.Combine(Library.Root, "Pictures", game.id + "-" + Pieces.Digest(name, 0, name.Length).Substring(0, 12) + ".jpg"); }

    /// The small mark in the list on the left. Without one it is the first letter of the name in the game's color.
    static Library.Entry Emblem(Library.Entry game) { return new Library.Entry { id = game.id + "-logo", picture = game.logo ?? "" }; }

    /// A new game brings its picture along, so nobody needs a new launcher for it.
    static async Task<bool> Fetch(Library from)
    {
        bool any = false;
        foreach (Library.Entry game in from == null ? new List<Library.Entry>() : from.games.Concat(from.games.Select(Emblem)).Concat(new[] { Scene(from.look) }))
        {
            if (string.IsNullOrEmpty(game.picture) || Inside(game.id + ".jpg") != null || File.Exists(Fetched(game))) continue;
            try
            {
                byte[] bytes = await Net.Bytes(game.picture);
                Directory.CreateDirectory(System.IO.Path.GetDirectoryName(Fetched(game)));
                File.WriteAllBytes(Fetched(game), bytes);
                any = true;
            }
            catch (Exception) { } // it plays without one too
        }
        return any;
    }

    internal Launcher()
    {
        using (Stream xaml = Inside("window")) window = (Window)XamlReader.Load(xaml);
        var marks = new IconBitmapDecoder(Inside("icon"), BitmapCreateOptions.None, BitmapCacheOption.OnLoad);
        window.Title = Brand.Name;
        window.Icon = marks.Frames[0]; // Windows picks the size it needs out of all of them
        Find<Image>("Mark").Source = marks.Frames.Last();
        double scale = Math.Min(1, Math.Min((SystemParameters.WorkArea.Width - 40) / window.Width, (SystemParameters.WorkArea.Height - 40) / window.Height));
        window.Width *= scale;
        window.Height *= scale;
        Find<FrameworkElement>("Drag").MouseLeftButtonDown += (s, e) => window.DragMove();
        Find<Button>("Small").Click += (s, e) => window.WindowState = WindowState.Minimized;
        Find<Button>("Close").Click += (s, e) => { if (page != "") Shut(); else window.Close(); }; // over an open page it closes the page
        Find<Button>("Play").Click += (s, e) => Main();
        Find<Button>("Together").Click += (s, e) => Private();
        Find<Button>("Into").Click += (s, e) => Choose();
        Find<FrameworkElement>("SaveOutside").MouseLeftButtonDown += (s, e) => Shut();
        Find<Button>("News").Click += (s, e) => News();
        Find<Button>("Story").Click += (s, e) => Story();
        Find<Button>("About").Click += (s, e) => About();
        Find<Button>("Feedback").Click += (s, e) => Feedback();
        Find<Button>("Settings").Click += (s, e) => Options();
        Find<Button>("Coffee").Click += (s, e) => { if (library.Thanks) Process.Start(library.donate); };
        Find<FrameworkElement>("PageOut").MouseLeftButtonDown += (s, e) => Shut();
        Find<Button>("Manage").Click += (s, e) => OwnerAccess(now.Entry.id);
        window.PreviewKeyDown += (s, e) => { if (e.Key == Key.Escape && page != "") { Shut(); e.Handled = true; } };
        window.Closing += (s, e) =>
        {
            foreach (Shelf one in every) one.Install.Stop = true; // it goes on the next time
            if (Ending || every.All(one => one.Round == null)) return;
            e.Cancel = hidden = true; // out of sight until the game is closed, or nobody would know how long it was played
            window.Hide();
        };
        window.ContentRendered += (s, e) =>
        {
            Round.Gather(place => Install.Running(place) != null);
            foreach (string game in Invite.Games.Values) if (Install.Running(game) == null && Install.Running(game + "-test") == null && Install.Running(game + "-preview") == null) Invite.Forget(game);
            Tick();
            timer.Start();
            if (!Mine.met && (Site != "" || Brand.Locked)) Welcome();
            if (string.Equals(Self, Installed, StringComparison.OrdinalIgnoreCase)) Dress();
        };
        window.Activated += (s, e) => { if (DateTime.UtcNow - look > TimeSpan.FromMinutes(5)) look = DateTime.MinValue; };
        timer.Tick += (s, e) => Tick();
        Find<RadioButton>("Official").Checked += (s, e) => Switch(false);
        Find<RadioButton>("Test").Checked += (s, e) => Switch(true);
        Take(Library.Last(Words("index")), owner == null ? null : Library.LastTests());
    }

    internal static bool Ending; // Windows is closing, and doesn't wait
    bool hidden;

    /// Somebody opens the launcher while it is out of sight.
    internal void Back()
    {
        hidden = false;
        window.Show();
        window.WindowState = WindowState.Normal;
        window.Activate();
    }

    // ------------------------------------------------------------------------------------------------ the games

    /// A new list of games, or a newer one.
    internal void Take(Library fresh, Library home)
    {
        library = fresh;
        tests = home;
        var list = Find<StackPanel>("Games");
        string chosen = now == null ? Mine.last : now.Entry.id;
        Wear(home != null && owner != null ? home.look : fresh.look);
        list.Children.Clear();
        shelves.Clear();
        var known = new List<Shelf>();
        foreach (Library.Entry entry in fresh.games.Concat(home == null ? new List<Library.Entry>() : home.games))
        {
            if (entry.Tests && !entry.Preview) // the Test version never meets the Official server. It has one of its own, or none
            {
                Library.TestServer its = owner == null ? null : owner.Tester(entry.id);
                entry.server = its == null ? null : its.Server;
                Library.Entry beside = fresh.games.FirstOrDefault(one => one.id == entry.id);
                if (beside != null && string.Equals(beside.Saves, entry.Saves, StringComparison.OrdinalIgnoreCase)) { entry.Shared = true; entry.saves = ""; }
            }
            Shelf shelf = every.FirstOrDefault(one => one.Entry.Place == entry.Place);
            if (shelf == null) every.Add(shelf = new Shelf { Install = new Install(entry) });
            if (shelf.Entry != null && shelf.Entry.build != entry.build) shelf.Trouble = "";
            if (shelf.Entry != null && shelf.Entry.Dedicated && (!entry.Dedicated || entry.server.asking != shelf.Entry.server.asking))
            {
                shelf.Server = new Server.State();
                shelf.Asked = shelf.Opened = DateTime.MinValue;
                shelf.Had = "";
            }
            if (shelf.Running == null && !shelf.Working && shelf.Install.Follow(entry)) shelf.Forget();
            shelf.Entry = entry;
            shelf.Other = null;
            if (entry.exe != "") Install.Programs[entry.Place] = entry.exe;
            try { if (!shelf.Working) shelf.Install.Repair(); } catch (IOException) { }
            known.Add(shelf);
        }
        foreach (Shelf removed in every.Where(s => !known.Contains(s)))
        {
            removed.Entry.Granted = false;
            removed.Install.Stop = true;
        }
        every.RemoveAll(one => !known.Contains(one) && !one.Busy && !one.Working);
        foreach (Shelf one in known)
        {
            one.Other = known.FirstOrDefault(each => each != one && each.Entry.id == one.Entry.id);
            if (shelves.Any(each => each.Entry.id == one.Entry.id)) continue;
            bool wish;
            if (!Mine.tests.TryGetValue(one.Entry.id, out wish)) wish = one.Other != null && (owner != null || !one.Entry.Granted);
            Shelf selected = one.Other != null && one.Other.Tests == wish && one.Tests != wish ? one.Other : one;
            Shelf alternate = selected == one ? one.Other : one;
            if (owner != null && !Available(selected) && Available(alternate)) selected = alternate;
            shelves.Add(selected);
        }
        foreach (Library.Entry entry in shelves.Select(one => one.Entry))
        {
            Shelf shelf = shelves.First(one => one.Entry == entry);
            ImageSource mark = Picture(Emblem(entry), 96) ?? (shelf.Other == null ? null : Picture(Emblem(shelf.Other.Entry), 96));
            var row = new DockPanel();
            var logo = new Grid { Width = 34, Height = 34, Margin = new Thickness(0, 0, 14, 0) };
            if (mark != null) logo.Children.Add(new Image { Source = mark, Stretch = Stretch.Uniform });
            else logo.Children.Add(new TextBlock { Text = entry.name.Substring(0, Math.Min(1, entry.name.Length)),
                FontSize = 23, FontWeight = FontWeights.Bold, Foreground = Lamp(entry.accent),
                VerticalAlignment = VerticalAlignment.Center, HorizontalAlignment = HorizontalAlignment.Center });
            row.Children.Add(logo);
            row.Children.Add(new TextBlock { Text = entry.name, FontSize = 16, VerticalAlignment = VerticalAlignment.Center,
                TextTrimming = TextTrimming.CharacterEllipsis });
            Shelf mine = shelf;
            var pick = new RadioButton { Style = (Style)window.Resources["Game"], Height = 56, Content = row,
                GroupName = "games", HorizontalContentAlignment = HorizontalAlignment.Stretch };
            System.Windows.Automation.AutomationProperties.SetName(pick, entry.name);
            pick.Checked += (s, e) => Choose(mine);
            list.Children.Add(pick);
        }
        int at = Math.Max(0, shelves.FindIndex(one => one.Entry.id == chosen));
        if (shelves.Count > 0) ((RadioButton)list.Children[at]).IsChecked = true;
        Tell();
        Invite.Learn(fresh.games.Concat(home == null ? new List<Library.Entry>() : home.games));
        Bare(shelves.Count == 0);
        string code = Mine.Common;
        if (code != "") Task.Run(() => fresh.Opens(code)); // so nobody waits for it when they press Join
        Show();
    }

    /// Before the first game is there. It needs no new launcher: the game shows up by itself.
    void Bare(bool none)
    {
        foreach (string one in new[] { "Play", "Together", "Beside", "About", "Kinds" }) if (none || one != "Kinds") Find<UIElement>(one).Visibility = none ? Visibility.Collapsed : Visibility.Visible;
        if (!none) return;
        now = null;
        Tint(null);
        Find<Image>("Picture").Source = Wall(null);
        Find<UIElement>("Into").Visibility = Visibility.Collapsed;
        Find<TextBlock>("GameName").Text = "No games yet";
        Find<TextBlock>("GameLine").Text = Library.Share != "" ? "Your first game shows up here by itself, seconds after its first test version." : Brand.Locked ? "They show up here by themselves, as soon as one is out. Have a code? Open Settings." : "They show up here by themselves, as soon as one is out.";
        Find<TextBlock>("Status").Text = "";
    }

    /// Test or official. Both can be on this PC side by side, and switching takes nothing away.
    internal void Switch(bool test)
    {
        if (now == null || now.Tests == test || now.Other == null || (owner != null && !Available(now.Other))) return;
        Mine.tests[now.Entry.id] = test;
        Save();
        Take(library, tests);
    }

    internal void Pick(Shelf shelf)
    {
        int at = shelves.FindIndex(one => one.Entry.id == shelf.Entry.id);
        if (at >= 0) ((RadioButton)Find<StackPanel>("Games").Children[at]).IsChecked = true;
    }

    bool Available(Shelf shelf)
    {
        return shelf != null && !shelf.Entry.Shared && !Out(shelf) && (shelf.Offered || shelf.Ready);
    }

    void Edition(string name, Shelf shelf)
    {
        var button = Find<RadioButton>(name);
        button.IsEnabled = owner == null || Available(shelf);
        button.Opacity = button.IsEnabled ? 1 : .55;
        ToolTipService.SetShowOnDisabled(button, true);
        button.ToolTip = !button.IsEnabled ? name + " is unavailable for this game." :
            name == "Official" ? "The released version. Your Test saves stay separate." : "Try the latest approved build with separate saves.";
    }

    void Choose(Shelf shelf)
    {
        bool other = now != null && now.Entry.id != shelf.Entry.id;
        now = shelf;
        var picture = Find<Image>("Picture");
        var behind = Find<Image>("Behind");
        BitmapImage fresh = Wall(shelf.Entry);
        Find<UIElement>("Kinds").Visibility = owner != null || (shelf.Other != null && (shelf.Tests ? shelf : shelf.Other).Entry.Granted) ? Visibility.Visible : Visibility.Collapsed;
        Edition("Official", shelf.Tests ? shelf.Other : shelf);
        Edition("Test", shelf.Tests ? shelf : shelf.Other);
        Find<RadioButton>(shelf.Tests ? "Test" : "Official").IsChecked = true;
        if (picture.Source != fresh)
        {
            behind.Source = picture.Source;
            picture.Source = fresh;
            if (behind.Source != null && SystemParameters.ClientAreaAnimation) picture.BeginAnimation(UIElement.OpacityProperty, new DoubleAnimation(0, 1, TimeSpan.FromMilliseconds(320)));
        }
        Tint(shelf.Entry);
        Find<TextBlock>("GameName").FontFamily = new FontFamily(shelf.Entry.face);
        Find<TextBlock>("GameName").Text = shelf.Entry.name;
        Find<TextBlock>("GameLine").Text = shelf.Entry.line;
        if (other)
        {
            Mine.last = shelf.Entry.id;
            Save();
            Shut();
        }
        Show();
    }

    // ------------------------------------------------------------------------------------------------ who may play, and with which code

    /// Taken out of this game by the person who makes it, or never let in. It never closes a door to the owner.
    bool Out(Shelf one) { return Brand.Locked ? !one.Entry.Granted && !AtHome(one.Entry) : owner == null && Access.Refused(Mine, one.Entry.id); }

    /// What Official costs, also while Test is chosen: a Test version may name another price, and nobody buys that one. The server that sells it knows best.
    internal string Cost(Library.Entry game) { Library.Cost cost = Price(game.id); return cost == null || cost.amount == 0 ? "free" : cost.Words; }

    Library.Cost Price(string game)
    {
        Library.Cost cost;
        if (prices.TryGetValue(game, out cost) && cost != null) return cost;
        Library.Entry sold = library == null ? null : library.games.FirstOrDefault(one => one.id == game);
        return sold == null ? null : sold.price;
    }

    /// The code that opens this game's server for this player. The owner has one that no switch locks out.
    string CodeFor(string game)
    {
        Library.Entry one = Game(game);
        bool codes = one != null && one.Codes;
        return owner != null ? Access.Pick(Mine, game, codes, owner.me, owner.code) : Access.For(Mine, game, codes, library.Opens);
    }

    void Tell()
    {
        try
        {
            Mine.Tell(library, CodeFor);
            if (owner != null && tests != null)
            {
                // A Test version reads a server file of its own, and there is none when it has no server.
                Mine.Tell(new Library { games = tests.games.Where(g => g.Tests && !g.Preview).ToList() }, id => owner.Tester(id) == null ? "" : owner.Tester(id).code);
            }
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }

    async Task AskAccess()
    {
        if (Site == "") return;
        try { if (!await Access.Ask(Site, Mine, library)) return; }
        catch (Exception) { return; } // everything stays as it was the last time
        Save();
        Tell();
        Show();
    }

    void Tint(Library.Entry game) { window.Resources["Accent"] = Lamp(worn.Colored && (game == null || worn.one) ? worn.accent : game == null ? Brand.Accent : game.accent); }

    static void Save() { try { Mine.Save(); } catch (IOException) { } catch (UnauthorizedAccessException) { } }

    static string Size(long bytes) { return bytes >= 1L << 30 ? (bytes / (double)(1L << 30)).ToString("0.0", CultureInfo.InvariantCulture) + " GB" : Math.Max(1, bytes >> 20) + " MB"; }

    static string Left(double seconds) { return seconds < 60 ? "less than a minute" : seconds < 3600 ? "about " + Math.Round(seconds / 60) + " min" : "about " + (seconds / 3600).ToString("0.0", CultureInfo.InvariantCulture) + " hours"; }

    /// Everything on the window says how things stand now.
    internal void Show()
    {
        if (now == null) return;
        string main = now.Running != null ? "Playing" : now.CheckingUpdate ? "Checking…" : now.Starting ? "Starting" : now.Leaving ? "Uninstalling" : now.Working && now.Checked >= 0 ? "Checking" : now.Working ? "Pause" : Out(now) ? (forSale.Contains(now.Entry.id) || itch.buy.Contains(now.Entry.id) ? "Buy or redeem" : "Game access") : now.Waits ? "Waiting" : !now.Ready ? (now.Offered ? "Install" : "Coming soon") : "Play";
        var play = Find<Button>("Play");
        if (Out(now) && !now.Busy && !now.Leaving && !now.Working)
            main = owner != null ? "Unavailable" :
                forSale.Contains(now.Entry.id) ? "Buy Official  ·  " + Cost(now.Entry) : OnItch(now.Entry) && itch.buy.Contains(now.Entry.id) ? "Buy or sign in" : "Game access";
        if (owner != null && now.Entry.Shared && !now.Busy && !now.Working) main = "Unavailable";
        if (main == "Play" && (now.Entry.accessMask & 1) == 0) main = "Choose multiplayer";
        if (!main.Equals(play.Content)) play.Content = main;
        play.IsEnabled = !now.Busy && !now.Leaving && !now.Waits && now.Checked < 0 &&
            (owner == null ? now.Ready || now.Offered || Out(now) : now.Working || Available(now));

        bool any = now.Ready && !Out(now) && now.Entry.open != "" && now.Saved.Count > 0;
        Find<UIElement>("Into").Visibility = any ? Visibility.Visible : Visibility.Collapsed;
        if (any)
        {
            Saves.Spot into = Into(now);
            Find<TextBlock>("IntoName").Text = into == null ? "Game menu" : into.Title;
            Find<TextBlock>("IntoSaved").Text = into == null ? "" : Saves.Ago(into.Saved);
        }

        var together = Find<Button>("Together");
        together.IsEnabled = !now.Busy && !now.Working && !now.Waits && !now.Leaving;

        string read;
        Mine.read.TryGetValue(now.Entry.Place, out read);
        Find<UIElement>("Manage").Visibility = owner != null && Site != "" ? Visibility.Visible : Visibility.Collapsed;
        Find<UIElement>("Coffee").Visibility = library.Thanks ? Visibility.Visible : Visibility.Collapsed;
        Find<UIElement>("Unread").Visibility = now.Entry.notes.Count > 0 && now.Ready && now.Newest && read != now.Entry.build ? Visibility.Visible : Visibility.Collapsed;

        string status, speed = "";
        double share = -1;
        if (now.CheckingUpdate) status = "Checking for updates…";
        else if (now.Leaving) status = "";
        else if (owner != null && now.Entry.Shared) status = "This Test build needs a separate save folder. Publish a new Test build before playing.";
        else if (Out(now) && now.Running == null && !now.Working) status = owner != null ?
            "No build available. Check the home connection." :
            !Brand.Locked ? "This game isn't open for you just now. Your saves stay here." :
            unavailable ? "Game downloads, purchases and code redemption are currently unavailable." :
            OnItch(now.Entry) ? ItchSays(now.Entry) :
            forSale.Contains(now.Entry.id) ? "One payment of " + Cost(now.Entry) + " unlocks this game. Have a code? Open Settings." : "Official is not on sale yet. You can redeem a code in Settings.";
        else if (now.Trouble != "") status = now.Trouble;
        else if (now.Working)
        {
            status = now.Install.Doing;
            if (now.Checked >= 0) share = now.Checked;
            else if (now.Install.Wanted > 0)
            {
                share = Math.Min(1, now.Install.Came / (double)now.Install.Wanted);
                status += ", " + Size(now.Install.Came) + " of " + Size(now.Install.Wanted);
                if (now.Install.Speed > 1000 && share < 1) speed = Left((now.Install.Wanted - now.Install.Came) / now.Install.Speed) + ", " + (now.Install.Speed / 1048576).ToString("0.0", CultureInfo.InvariantCulture) + " MB a second";
            }
            else share = 0;
        }
        else if (now.Waits) status = "Starts as soon as the other game is done";
        else if (!now.Offered && !now.Ready) status = now.Other != null ? "There is no official version yet. It shows up here by itself" : "There is no version yet. It shows up here by itself";
        else if (!now.Ready) status = "Download " + Size(now.Entry.download) + ", takes " + Size(now.Entry.size) + " on your PC";
        else if (now.Offered && !now.Newest) status = now.Running != null ? "A new version is here. It comes in when you close the game" : "A new version is here";
        else status = Called(now) + (offline ? ". The library needs a connection." : ". This is the newest version");
        Find<TextBlock>("Status").Text = status;
        Find<TextBlock>("Speed").Text = speed;
        Find<UIElement>("Rail").Visibility = share >= 0 ? Visibility.Visible : Visibility.Hidden;
        Find<ScaleTransform>("Bar").ScaleX = Math.Max(0, share);
    }

    static string Called(Shelf one)
    {
        string build = one.Install.Build;
        Library.Note note = one.Entry.notes.FirstOrDefault(each => each.build == build);
        string number = build == one.Entry.build ? one.Entry.number : note == null ? "" : note.number;
        if (one.Tests && build.Length > 13) // "20261227-115348-7ed341e2"
        {
            DateTime made;
            if (DateTime.TryParseExact(build.Substring(0, 13), "yyyyMMdd-HHmm", CultureInfo.InvariantCulture, DateTimeStyles.None, out made)) return "Test version of " + made.ToString("MMMM d, h:mm tt", CultureInfo.InvariantCulture);
        }
        return number != "" ? "Version " + number : "Ready";
    }

    // ------------------------------------------------------------------------------------------------ twice a second

    DateTime homeLook = DateTime.MinValue, homeStamp = DateTime.MinValue;

    /// A test version shows up seconds after it was built: a look at the folder at home costs next to nothing.
    async void LookHome()
    {
        homeLook = DateTime.UtcNow.AddMinutes(1); // a server that sleeps may take its time
        DateTime stamp = await Task.Run(() => Library.HomeStamp());
        homeLook = DateTime.UtcNow;
        if (stamp == homeStamp || stamp == DateTime.MinValue) return;
        bool first = homeStamp == DateTime.MinValue;
        homeStamp = stamp;
        if (!first && !looking) look = DateTime.MinValue;
    }

    readonly Stopwatch since = Stopwatch.StartNew();

    /// The game in front of everything else is the one being played. Which other program is there instead, nobody looks at.
    void Count(Shelf one, double seconds, uint front)
    {
        if (one.Round == null && !Mine.quiet && Mine.met && Site != "")
        {
            string pid;
            try { pid = one.Running.Id + " " + one.Running.StartTime.Ticks; } catch (Exception) { return; } // it ends just now
            one.Round = Round.Begin(one.Entry.Place, one.Install.Build, pid, one.Joined);
        }
        if (one.Round != null) one.Round.Step(seconds, front == one.Running.Id);
    }

    void Closed(Shelf one)
    {
        string how = "unknown";
        try { how = one.Running.ExitCode == 0 ? "closed" : "crashed"; } catch (Exception) { }
        if (one.Round != null) { one.Round.End(how, one.Entry.Saves); Post(); }
        one.Round = null;
        one.Joined = false;
        Invite.Forget(one.Entry.id);
        if (one.Entry.pipe != "" && page == "Invite a friend") Shut();
        one.Running.Dispose();
        one.Running = null;
    }

    async void Leave()
    {
        hidden = false;
        for (int wait = 0; wait < 60 && posting; ++wait) await Task.Delay(250);
        if (!window.IsVisible) window.Close();
    }

    void Tick()
    {
        double seconds = since.Elapsed.TotalSeconds;
        since.Restart();
        uint front;
        GetWindowThreadProcessId(GetForegroundWindow(), out front);
        foreach (Shelf one in every)
        {
            if (one.Running != null && one.Running.HasExited) Closed(one);
            if (one.Running == null && !one.Working) one.Running = Install.Running(one.Entry.Place);
            if (one.Running != null) Count(one, seconds, front);
        }
        if (hidden)
        {
            if (every.All(one => one.Running == null)) Leave();
            return; // no downloads that nobody sees
        }
        if (!window.IsVisible) return;
        foreach (Shelf one in every)
        {
            if (!shelves.Contains(one)) continue; // the kind that isn't chosen waits until it is
            if (Out(one)) { one.Waits = false; continue; }
            // Whoever has a game gets its new versions by themselves, but never while they play it
            if (one.Offered && one.Ready && !one.Newest && !one.Busy && !one.Working && !one.Waits && DateTime.UtcNow - one.Tried > TimeSpan.FromMinutes(one.Trouble == "" ? 1 : 15)) Get(one);
            if (one.Waits && every.All(each => !each.Working)) Get(one);
        }
        if (!looking && DateTime.UtcNow - look > TimeSpan.FromMinutes(10)) Look();
        if (!looking && owner != null && tests != null && DateTime.UtcNow - homeLook > TimeSpan.FromSeconds(15)) LookHome();
        Shelf open = ServerShelf(now);
        if (open != null && !string.IsNullOrEmpty(open.Entry.server.asking) && window.WindowState != WindowState.Minimized && DateTime.UtcNow - open.Asked > TimeSpan.FromSeconds(8)) AskServer(open);
        if (page == "Multiplayer")
            foreach (var row in serverListings)
            {
                var item = row.Key;
                if (!item.Entry.Dedicated || !every.Contains(item)) { row.Value(); continue; }
                if (item != open && !string.IsNullOrEmpty(item.Entry.server.asking) && DateTime.UtcNow - item.Asked > TimeSpan.FromSeconds(8)) AskServer(item);
                row.Value();
            }
        Show();
        Watch();
        if (page == NotNow && Stands(now).Word != told) Closed();
    }

    async void AskServer(Shelf shelf)
    {
        shelf.Asked = DateTime.UtcNow.AddSeconds(5);
        string address = shelf.Entry.server.asking;
        var answer = await Task.Run(() => Server.Ask(address, shelf.Entry.id));
        if (!shelf.Entry.Dedicated || address != shelf.Entry.server.asking) return;
        shelf.Server = answer;
        shelf.Asked = DateTime.UtcNow;
        if (shelf.Server.Open) { shelf.Opened = shelf.Asked; shelf.Had = shelf.Server.Version; }
    }

    async void Look()
    {
        looking = true;
        try
        {
            // Resolve home access before waiting for the website on a new owner PC.
            var keys = await Task.Run(() => Library.Owner());
            if (keys != null)
            {
                bool joined = owner == null;
                owner = keys;
                AddHomeOfficial(library);
                Library home = await Task.Run(() => { try { return Library.AskTests(); } catch (Exception) { return null; } });
                if (joined || (home != null && Library.Json.Serialize(home) != Library.Json.Serialize(tests)))
                    Take(library, home ?? (joined ? null : tests));
            }
            Library fresh;
            try { fresh = await Library.Ask(); }
            catch (Exception) { fresh = Library.Last(Words("index")); }
            offline = false;
            look = DateTime.UtcNow;
            await AskAccess();
            await RefreshLibrary(fresh);
            if (await Fetch(library) | await Fetch(tests)) Take(library, tests);
#if !LAUNCHER_INVITE
#if LAUNCHER_OWNER // the owner's own launcher comes from their own folder only. The one on the internet is the players'
            Library.Own newer = tests == null ? new Library.Own() : tests.launcher;
#else
            Library.Own newer = fresh.launcher;
#endif
            if (every.All(one => !one.Busy) && Environment.GetEnvironmentVariable("LAUNCHER_HOME") == null && await Task.Run(() => Renew(newer)))
            {
                foreach (Shelf one in every) one.Install.Stop = true;
                Process.Start(Self, "-again");
                window.Close();
                return;
            }
#endif
            Post();
        }
        catch (Exception)
        {
            offline = true;
            look = DateTime.UtcNow.AddMinutes(-9.5); // once more in half a minute
        }
        looking = false;
    }

    // ------------------------------------------------------------------------------------------------ the buttons

    async void Main()
    {
        Shelf selected = now;
        if (selected == null || selected.Busy || selected.Waits || selected.Leaving) return;
        if (selected.Working) { selected.Install.Stop = true; return; }
        if (owner != null && !Available(selected)) return;
        if (Out(selected)) { Unlock(); return; }
        if (!selected.Ready) { selected.Trouble = ""; Get(selected); return; }
        if ((selected.Entry.accessMask & 1) == 0) { Private(); return; }

        selected.CheckingUpdate = true;
        selected.Trouble = "";
        Show();
        try
        {
            await CheckBeforePlay(selected);
        }
        catch (Exception problem) { selected.Trouble = Plain(problem); return; }
        finally { selected.CheckingUpdate = false; Show(); }
        if (now != selected || page != "" || hidden || !window.IsVisible || selected.Busy || selected.Working || Out(selected)) return;
        if (!selected.Newest && selected.Offered) First(selected, () => PlayCurrent(selected));
        else PlayCurrent(selected);
    }

    internal async Task CheckBeforePlay(Shelf selected)
    {
        if (!Brand.Locked && !selected.Tests)
        {
            // Open games play without the internet too. When the list doesn't answer in time, the version that is here starts.
            Task<Library> asked = Library.Ask();
            if (await Task.WhenAny(asked, Task.Delay(5000)) != asked || asked.IsFaulted || asked.IsCanceled) return;
            if (now == selected && page == "") await RefreshLibrary(asked.Result);
            return;
        }
        if (!AtHome(selected.Entry))
        {
            // Protected versions come only from the authenticated library, including revocations.
            if (!await RefreshLibrary(Library.Last(Words("index"))))
                throw new IOException("Could not check the latest version. Try Play again.");
            return;
        }

        // A sleeping home server should not prevent an already installed owner copy from opening.
        bool test = selected.Tests;
        var fetch = Task.Run(() =>
        {
            try
            {
                if (test) return Library.AskTests();
                var profile = Library.Owner();
                return profile == null ? null : profile.originals;
            }
            catch (IOException) { return null; }
            catch (UnauthorizedAccessException) { return null; }
        });
        if (await Task.WhenAny(fetch, Task.Delay(5000)) != fetch) return;
        Library fresh = await fetch;
        if (fresh == null || now != selected || page != "" || !AtHome(selected.Entry)) return;
        var offer = fresh.games.FirstOrDefault(game => game.Place == selected.Entry.Place);
        if (offer == null || !offer.Offered || !AtHome(offer) || offer.build == selected.Entry.build) return;
        if (test) Take(library, fresh);
        else
        {
            owner.originals = fresh;
            AddHomeOfficial(library);
            Take(library, tests);
        }
    }

    void PlayCurrent(Shelf selected)
    {
        if (selected != now || selected.Busy || selected.Working || selected.Leaving || !selected.Newest ||
            !window.IsVisible || hidden || page != "" || Out(selected)) return;
        if ((selected.Entry.accessMask & 1) == 0) { Private(); return; }
        Start(selected, Install.Way.Play);
    }

    internal async void Get(Shelf shelf)
    {
        if (Out(shelf)) return;
        if (every.Any(one => one != shelf && one.Working)) { shelf.Waits = true; Show(); return; }
        shelf.Waits = false;
        shelf.Working = true;
        shelf.Trouble = "";
        DateTime began = shelf.Tried = DateTime.UtcNow;
        Library.Entry offer = shelf.Entry;
        Awake(true);
        Show();
        try
        {
            if (!await Permit(offer)) throw new System.IO.IOException("Check game access and try again.");
            await Task.Run(() => shelf.Install.Get(offer, owner));
        }
        catch (OperationCanceledException) { shelf.Tried = DateTime.UtcNow.AddYears(1); shelf.Trouble = "Paused. It goes on where it stopped"; } // until they press the button
        catch (Exception problem) { shelf.Trouble = Plain(problem); }
        shelf.Working = false;
        shelf.Tried = shelf.Trouble.StartsWith("Paused") ? shelf.Tried : DateTime.UtcNow;
        Awake(false);
        Action then = shelf.Then;
        bool on = then != null && shelf.Trouble == "" && shelf.Ready && DateTime.UtcNow - began < TimeSpan.FromMinutes(20);
        shelf.Then = null;
        Show();
        if (on && shelf == now && page == "") then(); // one press is enough, also when a new version came first
    }

    static string Plain(Exception problem)
    {
        while (problem is AggregateException && problem.InnerException != null) problem = problem.InnerException;
        if (problem is System.Net.WebException || problem is System.Net.Http.HttpRequestException || problem is TaskCanceledException) return "The internet doesn't answer. It tries again by itself";
        if (problem is UnauthorizedAccessException) return "Windows doesn't let the launcher write there. Choose another folder in the settings";
        return problem.Message.TrimEnd('.');
    }

    async void Start(Shelf shelf, Install.Way way, string invite = "")
    {
        if (shelf.Busy || Out(shelf)) return; // pressed twice or no longer permitted
        Library.Entry game = shelf.Entry;
        shelf.Starting = true; // Show() would make the buttons live again while the website takes its time
        shelf.Trouble = "";
        Shut();
        Show();
        try
        {
            if (shelf.Install.Build != game.build || !await Permit(game))
                throw new System.IO.IOException("Check your access and install the current version.");
            await Task.Run(() => Runtime(shelf.Install.Folder));
            if (way == Install.Way.Join)
            {
                await Task.WhenAny(AskAccess(), Task.Delay(2500)); // who may come in, and with which code, may have changed a minute ago
                if (Out(shelf) || (Access.Refused(Mine, game.id) && owner == null) || !Known(shelf)) { shelf.Starting = false; Show(); if (shelf == now && page == "") Join(); return; } // that page says why
            }
            Tell();
            Saves.Spot into = way == Install.Way.Play ? Into(shelf) : null;
            shelf.Joined = way == Install.Way.Join;
            string ticket = AtHome(game) || !Brand.Locked ? null : await GameAccess.Ticket(game, owner, way);
            if (shelf.Entry.build != game.build || shelf.Entry.Saves != game.Saves || Out(shelf) ||
                (way == Install.Way.Join && (!shelf.Entry.Dedicated || (shelf.Entry.accessMask & 8) == 0 ||
                    shelf.Entry.server.address != game.server.address || !Stands(shelf).In))) throw new System.IO.IOException("This game changed. Choose it again.");
            if (invite != "" && game.pipe == "") Invite.Hand(game.id, invite); else Invite.Forget(game.id);
            shelf.Running = shelf.Install.Start(game, way, into == null ? "" : into.Slot, ticket, invite, ticket == null ? "" : GameAccess.Door(owner));
            if (game.pipe != "" && way == Install.Way.Host)
            {
                var list = Open("Invite a friend");
                Say(list, "Wait for " + game.name + " to open, then send this code privately to one friend on the same network. Both of you need " +
                    (shelf.Tests ? "Test" : "Official") + " and the same update. The code ends when you leave.", 16, true);
                Field(list, invite, 48, "Private game code").IsReadOnly = true;
                Big(list, "Close", Shut);
            }
            else window.WindowState = WindowState.Minimized;
        }
        catch (Exception problem) { shelf.Trouble = Plain(problem); }
        shelf.Starting = false;
        Show();
    }

    void Join()
    {
        if (now == null) return;
        if (!now.Entry.Dedicated || !now.Offered) { Private(); return; }
        if (Out(now)) { Unlock(); return; }
        if ((now.Entry.accessMask & 8) == 0) { Private(); return; }
        if (owner == null && Access.Refused(Mine, now.Entry.id)) { Closed(); return; }
        if (Mine.name == "" || !Known(now)) { Code(); return; }
        if (!now.Ready || !now.Newest) { Shelf requested = now; First(requested, () => { if (now == requested) Join(); }); return; }
        if (!Stands(now).In) { Closed(); return; }
        Start(now, Install.Way.Join);
    }

    /// Everybody needs the same version to meet. So the new one comes first, and then it goes on by itself.
    void First(Shelf shelf, Action then)
    {
        shelf.Then = then;
        if (!shelf.Working) { shelf.Trouble = ""; Get(shelf); }
        Show();
    }

    Server.Stand Stands(Shelf one)
    {
        if (Mine.own && one.Entry.server != null && one.Offered && !one.Entry.Codes && owner == null && CodeFor(one.Entry.id) == Mine.code)
            return new Server.Stand { Word = "Different version", Light = Server.Amber, Why = "The server doesn't know codes like yours yet. The next version of " + one.Entry.name + " does, and it comes by itself." };
        return Server.Say(one.Server, one.Entry.build, one.Opened, one.Had, DateTime.UtcNow, Out(one) || (owner == null && Access.Refused(Mine, one.Entry.id)), !offline);
    }
    static readonly Dictionary<string, Brush> lamps = new Dictionary<string, Brush>();
    static Brush Lamp(string color) { Brush made; if (!lamps.TryGetValue(color, out made)) lamps[color] = made = new SolidColorBrush((Color)ColorConverter.ConvertFromString(color)); return made; }

    /// Does this player have a code that opens this game's server, as far as anybody here can tell?
    bool Known(Shelf shelf)
    {
        return shelf.Tests ? owner != null && shelf.Entry.server != null && owner.Tester(shelf.Entry.id) != null && owner.Tester(shelf.Entry.id).address == shelf.Entry.server.address : Known(shelf.Entry.id);
    }
    bool Known(string game) { return CodeFor(game) != ""; }

    /// Why it isn't possible now, what to do, and what else there is to do meanwhile.
    internal void Closed()
    {
        Shelf shelf = now;
        Server.Stand stand = Stands(shelf);
        StackPanel list = Open(NotNow);
        var state = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 6, 0, 0) };
        state.Children.Add(new Ellipse { Width = 12, Height = 12, Fill = Lamp(stand.Light), Margin = new Thickness(0, 3, 12, 0) });
        state.Children.Add(new TextBlock { Text = stand.Word, FontSize = 21, FontWeight = FontWeights.SemiBold });
        list.Children.Add(state);
        Say(list, stand.In ? "You can join now." : stand.Why, 17, false, 12);
        if (stand.In) Big(list, "Join " + shelf.Entry.server.name, () => { Shut(); Join(); });
        else if (Out(shelf)) Big(list, "Game access", Unlock);
        else
        {
            Say(list, "This page changes by itself as soon as you can join.", 15, true, 14);
            Big(list, "Play alone", () => { Shut(); Start(shelf, Install.Way.Play); });
            if (stand.Light == Server.Grey) Word(list, "Try it anyway", () => Start(shelf, Install.Way.Join)).Margin = new Thickness(-14, 10, 0, 0);
        }
        told = stand.Word;
    }
    const string NotNow = "You can't join just now";
    string told = "";

    /// Unreal needs a part of Windows that not every PC has. It comes with each game.
    static void Runtime(string folder)
    {
        string system = Environment.GetFolderPath(Environment.SpecialFolder.System);
        if (new[] { "vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll" }.All(one => File.Exists(System.IO.Path.Combine(system, one)))) return;
        string setup = System.IO.Path.Combine(folder, @"Engine\Extras\Redist\en-us\vc_redist.x64.exe");
        if (!File.Exists(setup)) return;
        using (Process run = Process.Start(new ProcessStartInfo(setup, "/install /passive /norestart") { UseShellExecute = true })) run.WaitForExit();
    }

    // ------------------------------------------------------------------------------------------------ the page on the right

    internal StackPanel Open(string name, double wide = 520)
    {
        Find<UIElement>("SaveMenu").Visibility = Visibility.Collapsed;
        page = name;
        Undress();
        Find<System.Windows.Shapes.Shape>("PageOut").Fill = Lamp("#80080610");
        Find<FrameworkElement>("Sheet").Width = wide;
        Find<UIElement>("Tabs").Visibility = Visibility.Collapsed;
        Find<Button>("Play").IsDefault = false; // Enter belongs to the page now
        var list = Find<StackPanel>("PageList");
        list.IsEnabled = true;
        list.Children.Clear();
        Find<StackPanel>("Told").Children.Clear();
        Find<TextBlock>("PageName").Text = name;
        Find<UIElement>("Page").Visibility = Visibility.Visible;
        Find<ScrollViewer>("PageScroll").ScrollToTop();
        return list;
    }

    internal void Shut()
    {
        Find<UIElement>("SaveMenu").Visibility = Visibility.Collapsed;
        page = "";
        Undress();
        if (now != null) Tint(now.Entry); // the owner's page may have had another game's
        Find<Button>("Play").IsDefault = true;
        Find<UIElement>("Page").Visibility = Visibility.Collapsed;
    }

    TextBlock Say(StackPanel to, string words, double size = 15, bool soft = false, double above = 0)
    {
        var made = new TextBlock { Text = words, FontSize = size, TextWrapping = TextWrapping.Wrap, LineHeight = size * 1.45, Margin = new Thickness(0, above, 0, 0) };
        if (soft) made.Foreground = (Brush)window.Resources["Soft"];
        to.Children.Add(made);
        return made;
    }

    static TextBox Field(StackPanel to, string text, int most, string name)
    {
        var made = new TextBox { Text = text, MaxLength = most, Margin = new Thickness(0, 6, 0, 0) };
        System.Windows.Automation.AutomationProperties.SetName(made, name);
        to.Children.Add(made);
        return made;
    }

    Button Big(StackPanel to, string words, Action press)
    {
        var made = new Button { Content = words, Style = (Style)window.Resources["Main"], Height = 50, MinWidth = 160, FontSize = 17, Margin = new Thickness(0, 22, 0, 0), HorizontalAlignment = HorizontalAlignment.Left };
        made.Click += (s, e) => press();
        to.Children.Add(made);
        return made;
    }

    Button Word(StackPanel to, string words, Action press)
    {
        var made = new Button { Content = words, Margin = new Thickness(-14, 4, 0, 0), HorizontalAlignment = HorizontalAlignment.Left };
        made.Click += (s, e) => press();
        to.Children.Add(made);
        return made;
    }

    /// The save Play goes into. Null: the game shows its menu.
    Saves.Spot Into(Shelf shelf)
    {
        string home;
        return shelf.Entry.open == "" || !Mine.into.TryGetValue(shelf.Entry.Place, out home) || home == "" ? null : shelf.Saved.FirstOrDefault(one => one.Home == home);
    }

    /// Play goes into whatever is chosen here, and the choice stays.
    internal void Choose()
    {
        Shelf shelf = now;
        if (shelf == null || shelf.Entry.open == "" || Out(shelf)) return;
        shelf.Forget();
        var list = Find<StackPanel>("SaveList");
        list.Children.Clear();
        Saves.Spot into = Into(shelf);
        RadioButton chosen = null;
        Action<Saves.Spot> row = one =>
        {
            var line = new DockPanel();
            if (one != null)
            {
                Button remove = Act(null, "Delete", () => ConfirmDelete(shelf, one));
                remove.Foreground = Lamp(Server.Red);
                remove.Margin = new Thickness(6, 0, 8, 0);
                remove.IsEnabled = !shelf.Busy && !shelf.Working && !shelf.Waits;
                System.Windows.Automation.AutomationProperties.SetName(remove, "Delete " + one.Title);
                DockPanel.SetDock(remove, Dock.Right);
                line.Children.Add(remove);
            }
            bool selected = one == into;
            var content = new DockPanel();
            var tick = Text(selected ? "✓" : "", 17, (Brush)window.Resources["Accent"]);
            tick.Width = 26;
            tick.VerticalAlignment = VerticalAlignment.Center;
            content.Children.Add(tick);
            if (one != null && File.Exists(one.Picture))
                content.Children.Add(new Border { Width = 64, Height = 36, Margin = new Thickness(0, 0, 12, 0),
                    CornerRadius = new CornerRadius(6), Background = new ImageBrush(Small(one.Picture)) { Stretch = Stretch.UniformToFill } });
            var words = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            string title = one == null ? "Game menu" : one.Title;
            words.Children.Add(new TextBlock { Text = title, FontSize = 16, TextTrimming = TextTrimming.CharacterEllipsis });
            words.Children.Add(Text(one == null ? "Start a new game or choose a save in game" : "Saved " + Saves.Ago(one.Saved), 13, Soft));
            content.Children.Add(words);
            var pick = new RadioButton { Style = (Style)window.Resources["Game"], Height = 60, Content = content,
                GroupName = "saves", IsChecked = selected, Margin = new Thickness(-10, 0, -10, 0), ToolTip = title };
            System.Windows.Automation.AutomationProperties.SetName(pick, title);
            if (selected) chosen = pick;
            pick.Click += (s, e) =>
            {
                if (shelf == now) { Mine.into[shelf.Entry.Place] = one == null ? "" : one.Home; Save(); }
                Shut(); Show();
            };
            line.Children.Add(pick);
            list.Children.Add(line);
        };
        row(null);
        foreach (Saves.Spot one in shelf.Saved) row(one);
        page = "Saved games";
        Find<UIElement>("Page").Visibility = Visibility.Collapsed;
        Find<Button>("Play").IsDefault = false;
        Find<UIElement>("SaveMenu").Visibility = Visibility.Visible;
        ((FrameworkElement)window.Content).UpdateLayout();
        var anchor = Find<Button>("Into").TranslatePoint(new Point(), Find<Grid>("All"));
        Find<Border>("SaveBox").Margin = new Thickness(anchor.X, 0, 0, Math.Max(0, 700 - anchor.Y + 6));
        Find<ScrollViewer>("SaveScroll").ScrollToTop();
        if (chosen != null) { chosen.Focus(); chosen.BringIntoView(); }
    }

    void ConfirmDelete(Shelf shelf, Saves.Spot spot)
    {
        if (now != shelf) { Shut(); return; }
        string place = shelf.Entry.Place, saves = shelf.Entry.Saves;
        var list = Open("Delete save?");
        Say(list, shelf.Entry.name + (shelf.Tests ? "  /  Test" : "  /  Official"), 15, true);
        Say(list, spot.Title, 24, false, 16);
        Say(list, "Saved " + Saves.Ago(spot.Saved), 14, true, 4);
        Say(list, "This removes the whole save and its autosaves from this edition. Other saves and the server world stay as they are.", 16, false, 18);
        Say(list, "A recovery copy stays in the Deleted saves folder.", 14, true, 8);
        var cancel = Word(list, "Cancel", Choose);
        cancel.Margin = new Thickness(-14, 20, 0, 0);
        cancel.Focus();
        var message = Text("", 15, Lamp(Server.Red));
        var remove = Act(list, "Delete save", () =>
        {
            if (shelf != now || place != shelf.Entry.Place || saves != shelf.Entry.Saves || Out(shelf) ||
                shelf.Busy || shelf.Working || shelf.Waits || shelf.Leaving || Install.Running(place) != null)
            {
                message.Text = "Close the game and wait for updates to finish, then reopen the save list.";
                return;
            }
            string backup;
            try { backup = Saves.Archive(saves, spot); }
            catch (Exception)
            {
                message.Text = "Could not move all the files. Check Deleted saves and reopen the list.";
                return;
            }
            string selected;
            if (Mine.into.TryGetValue(place, out selected) && selected == spot.Home)
            {
                Mine.into.Remove(place);
                Save();
            }
            shelf.Forget();
            Show();
            var done = Open("Save deleted");
            Say(done, spot.Title + " was removed from " + (shelf.Tests ? "Test." : "Official."), 16);
            Big(done, "Done", Shut);
            Word(done, "Open recovery folder", () => Process.Start("explorer.exe", "\"" + backup + "\""));
        });
        remove.Foreground = Lamp(Server.Red);
        list.Children.Add(message);
    }

    /// Read whole, so the game can write a new picture at any time.
    static BitmapImage Small(string file)
    {
        try
        {
            var made = new BitmapImage();
            made.BeginInit();
            made.StreamSource = new MemoryStream(File.ReadAllBytes(file));
            made.DecodePixelWidth = 200;
            made.CacheOption = BitmapCacheOption.OnLoad;
            made.EndInit();
            return made;
        }
        catch (Exception) { return null; }
    }

    /// Asked once, the first time somebody wants to join. A code that is there already never shows on the screen.
    internal void Code()
    {
        Shelf shelf = now;
        StackPanel list = Open(Out(shelf) ? "Type your code" : "Join your friends");
        Say(list, Mine.ended ? "Your code doesn't work any more. Ask whoever invited you for a new one." : Mine.code != "" && !Out(shelf) && !Known(shelf.Entry.id) ? "Everybody has a code of their own now. Ask whoever invited you for yours." : "You only do this once.", 15, true);
        Say(list, "What should your friends call you?", 15, false, 22);
        TextBox name = Field(list, Mine.name, 20, "Your name");
        if (Known(shelf) && !Out(shelf) && Mine.name == "")
        {
            var continueJoin = Big(list, "Join", () =>
            {
                if (name.Text.Trim() == "") { name.Focus(); return; }
                Mine.name = name.Text.Trim();
                Save();
                Shut();
                if (now == shelf) Join();
            });
            Enter(continueJoin, name);
            name.Focus();
            return;
        }
        Say(list, "Server invite code", 15, false, 18);
        TextBox code = Field(list, "", 60, "Server invite code");
        Say(list, "Use the code from your server invitation. Redeem game keys in Settings.", 14, true, 6);
        TextBlock wrong = Say(list, "", 15, false, 12);
        wrong.Foreground = new SolidColorBrush(Color.FromRgb(0xFF, 0xA8, 0x9C));
        Button go = null;
        go = Big(list, Out(shelf) ? "Go on" : "Join", async () =>
        {
            string called = name.Text.Trim();
            if (called == "") { wrong.Text = "Type a name first"; name.Focus(); return; }
            if (Library.Tidy(code.Text) == "") { wrong.Text = "Type your code first"; code.Focus(); return; }
            if (Invite.From(code.Text).Wrong == "") { wrong.Text = "That is the code of a private game. Choose Multiplayer, then Join next to a friend."; return; }
            string why = await Knock(go, code.Text);
            if (why == "" && IsLibraryCode(code.Text))
            {
                if (page == "Type your code" || page == "Join your friends") Shut();
                return;
            }
            if (why == "" && Out(shelf)) why = "The code is right, but " + shelf.Entry.name + " isn't open for you yet. Ask whoever invited you.";
            else if (why == "" && !Known(shelf.Entry.id)) why = "That is the code everybody shared before. Ask whoever invited you for one of your own.";
            if (page != "Type your code" && page != "Join your friends") return;
            if (why != "") { wrong.Text = why; code.Focus(); code.SelectAll(); return; }
            Mine.name = called;
            Save();
            Tell();
            bool only = page == "Type your code";
            Shut();
            Show();
            if (!only) Join();
        });
        go.Margin = new Thickness(0, 12, 0, 0);
        Enter(go, name, code);
        (Mine.name == "" ? name : code).Focus();
    }

    /// Asks about a code while its button rests. Empty: it was right, and is kept.
    async Task<string> Knock(Button go, string typed)
    {
        object words = go.Content;
        go.IsEnabled = false;
        go.Content = "One moment";
        string why = IsLibraryCode(typed)
            ? await Redeem(typed) : await Access.Knock(Site, Mine, library, Library.Tidy(typed));
        go.IsEnabled = true;
        go.Content = words;
        if (why == "") { Save(); Tell(); }
        return why;
    }

    static void Enter(Button go, params TextBox[] fields)
    {
        KeyEventHandler enter = (s, e) => { if (e.Key == Key.Enter && go.IsEnabled) { go.RaiseEvent(new RoutedEventArgs(System.Windows.Controls.Primitives.ButtonBase.ClickEvent)); e.Handled = true; } };
        foreach (TextBox one in fields) one.PreviewKeyDown += enter;
    }

    internal void Uninstall()
    {
        Shelf shelf = now;
        StackPanel list = Open("Uninstall " + shelf.Entry.name);
        if (shelf.Running == null && !shelf.Working) shelf.Install.Follow(shelf.Entry);
        bool two = shelf.Other != null && shelf.Other.There;
        TextBlock said = Say(list, "This takes the game and all of its files off this PC." + (!two ? "" : shelf.Tests ? " It is the test version. The official one stays." : " It is the official version. The test version stays."), 15, true);
        bool any = shelf.Install.Saved;
        var keep = new CheckBox { Content = "Keep my saves", IsChecked = true, Margin = new Thickness(0, 22, 0, 0), Visibility = any ? Visibility.Visible : Visibility.Collapsed };
        list.Children.Add(keep);
        const string Stay = "Install it again later and you go on where you stopped.", Go = "They go into the Recycle Bin along with the game's settings. You can still get them back from there.";
        TextBlock what = Say(list, Stay, 13, true, 6);
        what.Visibility = keep.Visibility;
        keep.Click += (s, e) => what.Text = keep.IsChecked == true ? Stay : Go;
        Button sure = null, back = null;
        sure = Big(list, "Uninstall", async () =>
        {
            if (shelf.Running != null) { said.Text = "Close the game first, then try again."; return; }
            if (shelf.Working || shelf.Waits) { said.Text = shelf.Checked >= 0 ? "Its files are being checked. Try again in a minute." : "It is being downloaded. Press Pause first, then try again."; return; }
            bool saves = keep.IsChecked != true;
            sure.IsEnabled = back.IsEnabled = keep.IsEnabled = false;
            sure.Content = "Uninstalling";
            shelf.Working = shelf.Leaving = true;
            string trouble = "";
            try { await Task.Run(() => { shelf.Install.Remove(); if (saves) shelf.Install.Forget(); }); }
            catch (Exception problem) { trouble = Plain(problem); }
            shelf.Working = shelf.Leaving = false;
            shelf.Forget();
            shelf.Trouble = "";
            if (trouble == "") Shut();
            else { said.Text = trouble; sure.Content = "Uninstall"; sure.IsEnabled = back.IsEnabled = keep.IsEnabled = true; }
            Show();
        });
        sure.Margin = new Thickness(0, 26, 0, 10);
        back = Word(list, "Cancel", Shut);
    }

    internal void Options()
    {
        StackPanel list = Open("Settings");
#if LAUNCHER_OWNER
        if (owner == null)
        {
            Say(list, "Owner setup", 19);
            var help = Say(list, "Connect to the folder your own PCs share, for Manage and Test builds.", 15, true, 5);
            Word(list, "Connect home folder", () => ConnectHome(help));
        }
#endif
        if (owner == null && Brand.Locked)
        {
            Act(list, "Redeem a code", RedeemPage); // also before the first game is there: an invitation may be for one that isn't on the list
            if (now != null) Word(list, "Purchases and recovery", Unlock);
        }
        else if (now != null && owner != null && Site != "") Act(list, "Manage games and testers", () => OwnerAccess(now.Entry.id));
        Say(list, "Your name for friends", 15, false, 16);
        TextBox name = Field(list, Mine.name, 20, "Your name for friends");
        var said = Say(list, "", 14, true, 6);
        said.Visibility = Visibility.Collapsed;
        var save = Big(list, "Save name", () =>
        {
            Mine.name = name.Text.Trim();
            Save();
            Tell();
            said.Text = "Name saved.";
            said.Visibility = Visibility.Visible;
            Show();
        });
        Enter(save, name);
        save.Margin = new Thickness(0, 14, 0, 0);
        if (owner == null && (Mine.code != "" || Mine.ended || every.Any(s => s.Entry.Dedicated)))
            Word(list, "Server invite code", ServerInvite);

        Shelf shelf = now;
        if (shelf != null)
        {
            Say(list, shelf.Entry.name + (shelf.Tests ? "  ·  Test" : "  ·  Official"), 19, false, 32);
            Word(list, "Open the folder with your saves", () => { string folder = shelf.Entry.Saves; Directory.CreateDirectory(folder); Process.Start("explorer.exe", "\"" + folder + "\""); });
            bool free = shelf.Ready && !shelf.Working && !shelf.Busy;
            Word(list, "Check the files", () => { Shut(); Check(shelf); }).IsEnabled = free && !Out(shelf);
            Word(list, "Uninstall " + shelf.Entry.name + (shelf.Tests ? " (Test)" : " (Official)"), Uninstall).IsEnabled = shelf.There;
        }

        if (Tool.Here && owner != null)
        {
            Say(list, "Your launcher", 19, false, 28);
            Say(list, "Only you see this.", 13, true, 2);
            Word(list, "Make it yours", () => Dressing());
        }

        Say(list, "All games", 19, false, 28);
        TextBlock where = Say(list, "They go into " + Mine.Games, 13, true, 2);
        Word(list, "Choose another folder", () =>
        {
            if (every.Any(one => one.Ready || one.Working)) { where.Text = "Uninstall the games first, then choose. They are in " + Mine.Games; return; }
            using (var ask = new System.Windows.Forms.FolderBrowserDialog { Description = "Where the games go" })
            {
                if (ask.ShowDialog() != System.Windows.Forms.DialogResult.OK) return;
                Mine.games = System.IO.Path.Combine(ask.SelectedPath, Brand.Word + " Games");
                Save();
                where.Text = "They go into " + Mine.Games;
            }
        });
        Word(list, "Privacy and terms", Privacy);
        Say(list, Brand.Name + " " + Version.ToString(3), 13, true, 26);
        if (Brand.Site != "") Word(list, Brand.Site.Substring(8), () => Process.Start(Brand.Site));
    }

    void ServerInvite()
    {
        var list = Open("Server invite code");
        Say(list, "Use this only if you received an invitation to a multiplayer server. For a game key, choose Redeem a code in Settings.", 16);
        if (Mine.ended) Say(list, "Your last invite expired. Ask the host for a new one.", 15, true, 12);
        else if (Mine.code != "") Say(list, "A code is already saved. Enter another to replace it.", 15, true, 12);
        var code = Field(list, "", 60, "Server invite code");
        var error = Say(list, "", 14, true, 6);
        Button apply = null;
        apply = Big(list, "Save server code", async () =>
        {
            if (Library.Tidy(code.Text) == "") { code.Focus(); return; }
            if (IsLibraryCode(code.Text)) { error.Text = "Use Redeem a code in Settings for this game key."; return; }
            if (Invite.From(code.Text).Wrong == "") { error.Text = "Use Multiplayer to join a friend's private game."; return; }
            string why = await Knock(apply, code.Text);
            if (why != "") { error.Text = why; return; }
            code.Clear();
            error.Text = "Server code saved.";
            Show();
        });
        Enter(apply, code);
        Word(list, "Back to Settings", Options);
        code.Focus();
    }

    async void Check(Shelf shelf)
    {
        shelf.Working = true;
        shelf.Checked = 0;
        shelf.Trouble = "";
        Show();
        string trouble = "";
        try
        {
            var offer = shelf.Entry;
            if (shelf.Install.Build != offer.build || !await Permit(offer)) throw new System.IO.IOException("Install the current version with game access first.");
            await Task.Run(() => shelf.Install.Check(share => shelf.Checked = share, offer.Granted ? offer : null, owner));
            trouble = "Every file is right";
        }
        catch (OperationCanceledException) { }
        catch (Exception problem) { trouble = Plain(problem); }
        shelf.Working = false;
        shelf.Checked = -1;
        shelf.Trouble = trouble;
        Show();
        await Task.Delay(6000);
        if (shelf.Trouble == "Every file is right") shelf.Trouble = "";
    }

    // ------------------------------------------------------------------------------------------------ the first time, and what is counted

    /// Once, when the launcher is opened for the first time. Everything on it can be left empty.
    internal void Welcome()
    {
        Mine.met = true;
        Save();
        StackPanel list = Open("Welcome");
        Say(list, Brand.Locked ? "Browse the games here for free. When a game is available, you can buy Official or redeem an invitation." : "Pick a game and press Install. New versions come by themselves.", 15, true);
        Say(list, "What should your friends call you?", 15, false, 22);
        TextBox name = Field(list, Mine.name, 20, "Your name");
        Say(list, "Your code, if you have one", 15, false, 18);
        TextBox code = Field(list, "", 60, "Your code");
        TextBlock said = Say(list, Brand.Locked ? "Game invitations unlock specific games on this PC. A multiplayer code only opens a server." : "You only need one to join a friends' server.", 14, true, 6);
        Button go = null;
        go = Big(list, "Start", async () =>
        {
            Mine.name = name.Text.Trim();
            Save();
            string why = Library.Tidy(code.Text) == "" ? "" : await Knock(go, code.Text);
            if (page != "Welcome") return;
            if (why != "") { said.Text = why.Replace("ask whoever sent it.", "leave it empty for now."); code.Focus(); code.SelectAll(); return; }
            Tell();
            Shut();
        });
        name.LostKeyboardFocus += (s, e) => { Mine.name = name.Text.Trim(); Save(); };
        Enter(go, name, code);
        Say(list, "So the games get better, this launcher tells the person who makes them how long you play and how far you get. You can switch that off in Settings, under Privacy and terms.", 13, true, 34);
        name.Focus();
    }

    /// Plain words for players. When what is sent changes, this changes with it.
    internal void Privacy()
    {
        StackPanel list = Open("Privacy and terms");
        var count = new CheckBox { Content = "Count my play time", IsChecked = !Mine.quiet };
        list.Children.Add(count);
        const string On = "It shows the person who makes these games what gets played, and where people stop.", Off = "Nothing is counted now.";
        TextBlock what = Say(list, Mine.quiet ? Off : On, 13, true, 6);
        count.Click += (s, e) =>
        {
            Mine.quiet = count.IsChecked != true;
            if (Mine.quiet) { foreach (Shelf one in every) one.Round = null; Round.Clear(); }
            Save();
            what.Text = Mine.quiet ? Off : On;
        };
        if (Brand.Locked) Say(list, "Game access", 19, false, 28);
        if (Brand.Locked) Say(list, "The library checks a random sign-in for this Windows user when you install, repair or play a game. It records invitations and purchases even when play time is off. Card details go to the shop in your browser, never to this launcher." + (itch.pages.Count == 0 ? "" : " When you sign in with itch.io, the library asks itch.io who you are and whether you own these games, and keeps a fingerprint of both your account number and the sign-in. The sign-in itself is kept on this PC only. The library uses it to ask itch.io, and doesn't keep it."), 15, true, 6);
        Say(list, "What is sent", 19, false, 28);
        foreach (string one in new[] {
            "After you play: your name from the settings, a number this launcher made up for itself, the game and its version, when you started, how long you played, alone or on the server, and whether it crashed. The game can add a few words, like the day you got to, what you built and how smoothly it ran.",
            "With your feedback: what you wrote, whether it is a bug or an idea, your name, the game's version, and your PC's Windows version, processor, graphics card and memory.",
            Brand.Locked ? "When the launcher starts and every ten minutes it checks library and multiplayer access. The library stores a random installation ID as a fingerprint, game permissions and purchase references. Recovery codes are stored as fingerprints too." : "When the launcher starts and every ten minutes: that number, to hear which games are open for you.",
            "When you join the friends' server: your name, that number and proof that you know your code. They go to that server, so it knows whom to let in.",
            "When you host a private game: nothing. Its code holds your internet address, because your friend's game finds your PC by it. Give it only to friends. It ends when you close the game and isn't kept anywhere.",
            "Nothing else. No files, no location, and never which other programs you use. It isn't sold, and there are no ads." }) Say(list, one, 15, true, 10);
        Say(list, "The person who makes these games keeps a list of who may play: the name they know you by, that number, the games, and since when and on how many PCs your code is used. The server you join gets it too, so it knows whom to let in. This list stays when you delete the rest. To be taken off it, write to them with Send feedback.", 15, true, 10);
        Say(list, "Close the launcher while you play, and it waits out of sight until the game is closed. Then it goes too.", 15, true, 10);
        Say(list, "Like every website, the places the games come from see your internet address: " + (Brand.Service == "" ? "" : new Uri(Brand.Service).Host + ", ") + "GitHub, and a server when you join it." + (Brand.Locked ? " The shop you pay in handles your payment." : ""), 15, true, 10);
        TextBlock gone = null;
        Button drop = null;
        drop = Word(list, "Delete everything that was sent", async () =>
        {
            drop.IsEnabled = false;
            gone.Text = "One moment";
            bool done = false;
            try { done = Mine.who == "" || await Net.Send(Site + "played", Library.Json.Serialize(new Dictionary<string, object> { { "who", Mine.who }, { "forget", true } })); } catch (Exception) { }
            if (done) { foreach (Shelf one in every) one.Round = null; Round.Clear(); if (!Mine.own && Mine.may.Count == 0) Mine.who = ""; Save(); } // the list of who may play goes by that number, and the page says so
            gone.Text = done ? "It's deleted, your feedback as well." : "The internet doesn't answer. Try again in a minute.";
            drop.IsEnabled = true;
        });
        drop.Margin = new Thickness(-14, 12, 0, 0);
        gone = Say(list, "", 13, true, 2);

        Say(list, "The terms", 19, false, 22);
        foreach (string one in new[] {
            Brand.Locked ? "These games are still being made. The price stands beside each game. Game invitations are free. Playing requires an internet connection." : "These games are still being made, and they are free.",
            "Your saves are yours. The launcher copies them before each update, but keep your own copy of one you'd hate to lose.",
            "Play them, record them, show them around. Please don't pass on the games' files. Your code is only for you: a friend who wants to come gets one of their own.",
            "On the server, be kind. Whoever isn't has to leave.",
            "Stop whenever you like: uninstall the games here, and the launcher in Windows' own list of apps." }) Say(list, one, 15, true, 10);
        Say(list, "A question? " + (Site == "" ? "Ask the person who gave you this launcher." : "Send feedback."), 15, true, 10);
    }

    // ------------------------------------------------------------------------------------------------ the launcher itself

    static readonly string Home = System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Programs\" + Brand.Name);
    static readonly string Installed = System.IO.Path.Combine(Home, Brand.Name + ".exe");

    /// Puts a newer launcher in place of this one. True: start the new one and close.
    static bool Renew(Library.Own wanted)
    {
        Version fresh;
        if (!string.Equals(Self, Installed, StringComparison.OrdinalIgnoreCase) || !System.Version.TryParse(wanted.version, out fresh) || fresh <= new Version(Version.Major, Version.Minor, Version.Build) || wanted.sha256.Length != 64) return false;
        string next = Self + ".new", old = Self + ".old";
        File.WriteAllBytes(next, Net.Bytes(wanted.url).GetAwaiter().GetResult());
        if (Pieces.Digest(next) != wanted.sha256) { File.Delete(next); return false; }
        if (File.Exists(old)) File.Delete(old);
        File.Move(Self, old); // Windows lets a running program be renamed, not replaced
        try { File.Move(next, Self); }
        catch { File.Move(old, Self); throw; }
        return true;
    }

    /// The first start, from wherever it was downloaded to: it moves in, with a place on the desktop and in the start menu.
    static bool MoveIn()
    {
        if (string.Equals(Self, Installed, StringComparison.OrdinalIgnoreCase)) return false;
#if !LAUNCHER_INVITE
        bool owners = File.Exists(Installed) && FileVersionInfo.GetVersionInfo(Installed).FileDescription == Brand.Name + " (Owner)";
#if LAUNCHER_PLAYER && !LAUNCHER_INVITE
        if (owners) return true; // the players' download, opened on the owner's PC: theirs stays
#endif
#endif
#if LAUNCHER_OWNER
        if (owners) // the owner's takes the place of the players', whatever version that is
#endif
        if (Library.Later(Installed, Self)) return true; // an old download, opened once more: the newer one that lives here starts instead
        Directory.CreateDirectory(Home);
        string next = Installed + ".new", old = Installed + ".old";
        File.WriteAllBytes(next, File.ReadAllBytes(Self));
        if (File.Exists(Installed))
        {
            if (File.Exists(old)) File.Delete(old);
            File.Move(Installed, old);
        }
        File.Move(next, Installed);
        string icon = Icon();
        foreach (string file in Links.Take(2)) Link(file, icon);
        using (Microsoft.Win32.RegistryKey key = Microsoft.Win32.Registry.CurrentUser.CreateSubKey(Listed))
        {
            key.SetValue("DisplayName", Brand.Name);
            key.SetValue("DisplayIcon", icon);
            key.SetValue("Publisher", Brand.Company);
            key.SetValue("UninstallString", "\"" + Installed + "\" -remove");
            key.SetValue("NoModify", 1); key.SetValue("NoRepair", 1);
        }
        return true;
    }

    /// The desktop, the start menu, and the taskbar for whoever put it there.
    static IEnumerable<string> Links
    {
        get
        {
            foreach (Environment.SpecialFolder place in new[] { Environment.SpecialFolder.DesktopDirectory, Environment.SpecialFolder.Programs }) yield return System.IO.Path.Combine(Environment.GetFolderPath(place), Brand.Name + ".lnk");
            yield return System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), @"Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar\" + Brand.Name + ".lnk");
        }
    }

    static void Link(string file, string icon)
    {
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic link = shell.CreateShortcut(file);
        if (File.Exists(file) && !string.Equals((string)link.TargetPath, Installed, StringComparison.OrdinalIgnoreCase)) return; // somebody made it into something of their own
        link.TargetPath = Installed;
        link.WorkingDirectory = Home;
        link.Description = "All of your games in one place";
        link.IconLocation = icon + ",0";
        link.Save();
    }

    /// Windows remembers what a program's icon looked like and shows the old one for weeks. So each icon lies in a file with a name of its own.
    static string Icon()
    {
        byte[] bytes;
        using (var into = new MemoryStream()) { using (Stream from = Inside("icon")) from.CopyTo(into); bytes = into.ToArray(); }
        string file = System.IO.Path.Combine(Home, "icon-" + Pieces.Digest(bytes, 0, bytes.Length).Substring(0, 8) + ".ico");
        if (!File.Exists(file)) File.WriteAllBytes(file, bytes);
        return file;
    }

    /// After an update the shortcuts get the new icon, once. One that was thrown away stays away.
    static async void Dress()
    {
        try
        {
            string had = Mine.icon, now = await Task.Run(() =>
            {
                string icon = Icon();
                if (had == icon) return icon;
                foreach (string file in Links) if (File.Exists(file)) { try { Link(file, icon); } catch (Exception) { } } // a locked one keeps the old icon
                using (Microsoft.Win32.RegistryKey key = Microsoft.Win32.Registry.CurrentUser.OpenSubKey(Listed, true)) if (key != null) key.SetValue("DisplayIcon", icon);
                SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero); // "icons have changed"
                foreach (string old in Directory.GetFiles(Home, "icon-*.ico")) if (old != icon) File.Delete(old);
                return icon;
            });
            if (had != now) { Mine.icon = now; Save(); }
        }
        catch (Exception) { } // the next start
    }

    static readonly string Listed = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\" + Brand.Name;

    /// Windows' own list of programs asks for this. The saves stay.
    static void MoveOut()
    {
        if (MessageBox.Show("Remove " + Brand.Name + " and its games? Your saves stay in " + System.IO.Path.Combine(Library.Root, "Saves") + ".", Brand.Name, MessageBoxButton.YesNo, MessageBoxImage.Question) != MessageBoxResult.Yes) return;
        try
        {
            Library home = Library.LastTests();
            foreach (Library.Entry one in Library.Last(Words("index")).games.Concat(home == null ? new List<Library.Entry>() : home.games)) new Install(one).Remove();
            foreach (Environment.SpecialFolder place in new[] { Environment.SpecialFolder.DesktopDirectory, Environment.SpecialFolder.Programs }) File.Delete(System.IO.Path.Combine(Environment.GetFolderPath(place), Brand.Name + ".lnk"));
            Microsoft.Win32.Registry.CurrentUser.DeleteSubKeyTree(Listed, false);
            Process.Start(new ProcessStartInfo("cmd.exe", "/c ping 127.0.0.1 -n 3 >nul & rmdir /s /q \"" + Home + "\"") { CreateNoWindow = true, UseShellExecute = false });
        }
        catch (Exception problem) { MessageBox.Show(Plain(problem) + ".", Brand.Name); }
    }

    [StructLayout(LayoutKind.Sequential)]
    struct Memory { internal uint Length, Load; internal ulong Total, Free, AllPage, FreePage, AllVirtual, FreeVirtual, Extended; }
    [DllImport("kernel32.dll")] static extern bool GlobalMemoryStatusEx(ref Memory into);
    [DllImport("kernel32.dll")] static extern uint SetThreadExecutionState(uint wish);
    [DllImport("shell32.dll")] static extern void SHChangeNotify(int what, uint how, IntPtr one, IntPtr other);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr window);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr window, out uint process);
    [DllImport("user32.dll")] static extern bool AllowSetForegroundWindow(int process);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr window, int how);
    /// The PC doesn't fall asleep in the middle of a long download.
    static void Awake(bool on) { SetThreadExecutionState(on ? 0x80000001 : 0x80000000); }

    /// A second start only rings, and the launcher that is already there comes to the front.
    static string Bell(bool away) { return Brand.Name + (away ? " check, come back" : ", come back"); }

    [STAThread]
    static void Main(string[] words)
    {
        if (words.Contains("-remove")) { MoveOut(); return; }
        bool alone, away = Environment.GetEnvironmentVariable("LAUNCHER_HOME") != null;
        using (var one = new Mutex(true, Brand.Name + (away ? " check" : ""), out alone))
        {
            if (!alone)
            {
                if (words.Contains("-again")) { try { alone = one.WaitOne(15000); } catch (AbandonedMutexException) { alone = true; } }
                if (!alone)
                {
                    AllowSetForegroundWindow(-1);
                    EventWaitHandle bell;
                    if (EventWaitHandle.TryOpenExisting(Bell(away), out bell)) { bell.Set(); return; }
                    Process there = Process.GetProcessesByName(System.IO.Path.GetFileNameWithoutExtension(Installed)).FirstOrDefault(each => each.Id != Process.GetCurrentProcess().Id && each.MainWindowHandle != IntPtr.Zero);
                    if (there != null) { ShowWindow(there.MainWindowHandle, 9); SetForegroundWindow(there.MainWindowHandle); }
                    return;
                }
            }
            try
            {
                if (!away && MoveIn())
                {
                    one.ReleaseMutex();
                    Process.Start(Installed, "-again");
                    return;
                }
            }
            catch (Exception) { } // then it runs from where it is
            var app = new Application();
            app.DispatcherUnhandledException += (s, e) => { MessageBox.Show(Plain(e.Exception) + ".", Brand.Name); e.Handled = true; };
            app.SessionEnding += (s, e) => Ending = true;
            var shell = new Launcher();
            using (var bell = new EventWaitHandle(false, EventResetMode.AutoReset, Bell(away)))
            {
                ThreadPool.RegisterWaitForSingleObject(bell, (s, e) => shell.window.Dispatcher.BeginInvoke(new Action(shell.Back)), null, -1, false);
                app.Run(shell.window);
            }
        }
    }
}
