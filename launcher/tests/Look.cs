using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Media;
using System.Windows.Media.Imaging;

/// Draws the launcher into pictures without opening it, with made-up games in a folder of its own.
/// Look <folder for the pictures> tests/look-index.json tests/look-people.json tests/pictures
/// It presses the buttons too, and stops when one does the wrong thing. With a launcher whose games are locked it also goes through keys, purchases and Manage.
static class Look
{
    [STAThread]
    static void Main(string[] words)
    {
        string to = Path.GetFullPath(words[0]);
        Directory.CreateDirectory(to);
        Library.Root = Path.Combine(to, "home");
        Settings.Now.name = "Sam";
        new Application();
        var shell = new Launcher();
        System.Threading.SynchronizationContext.SetSynchronizationContext(new System.Windows.Threading.DispatcherSynchronizationContext(shell.window.Dispatcher));
        shell.Take(Library.Read(Launcher.Words("index")), null);
        Draw(shell, to, "0-no-games-yet");
        shell.Options(); Draw(shell, to, "0-settings"); shell.Shut();

        // the owner's look: a background, a line for everybody, a colour and two buttons, before and with games
        var look = new Library.Style { background = "x/background.jpg", accent = "#8DB85A", title = "Riverside", message = "Playtest on Saturday at 7. Bring a friend.", links = { new Library.Link { name = "Our Discord", url = "https://example.com/chat" }, new Library.Link { name = "Buy us a coffee", url = "https://example.com/thanks" }, new Library.Link { name = "Never this", url = "file:///C:/Windows/notepad.exe" } } };
        Lay(words[3], new Library.Entry { id = "look", picture = look.background });
        Library bare = Library.Read(Launcher.Words("index")); bare.look = look;
        shell.Take(bare, null); Draw(shell, to, "0-own-look");

        // somebody who was invited to test a game that isn't out yet
        Library invited = GameAccess.Merge(bare, new GameAccess.Reply { games = new List<Library.Entry>(), tests = new List<Library.Entry> { new Library.Entry { id = "not-out-yet", name = "Not Out Yet", line = "Only for those who help to test it.", accent = "#A77BE0", build = "20260321-090000-0123abc", files = "private/x", exe = "x/x.exe", size = 900000000, download = 700000000 } } });
        shell.Take(bare, invited); Draw(shell, to, "0-only-a-test");
        if (shell.shelves.Count != 1 || !shell.shelves[0].Tests || !shell.shelves[0].Entry.Granted) throw new Exception("A game with only a Test version doesn't show");
        Must(shell.Find<UIElement>("Kinds").Visibility == Visibility.Collapsed, "An invitation exposed a missing edition");
        shell.Take(bare, null);

        Library made = Library.Read(File.ReadAllText(words[1]));
        foreach (Library.Entry one in made.games) { one.picture = "x/" + one.id + ".jpg"; Lay(words[3], one); }
        shell.Take(made, null);
        Draw(shell, to, Brand.Locked ? "1-locked" : "1-not-installed");
        foreach (Library.Entry one in made.games) one.Granted = Brand.Locked;
        shell.Take(made, null);
        Draw(shell, to, "2-not-installed");
        Launcher.Shelf town = shell.shelves[0];
        town.Working = true; town.Install.Doing = "Downloading"; town.Install.Wanted = 2945698737; town.Install.Came = 1300000000; town.Install.Speed = 23e6; shell.Show();
        Draw(shell, to, "3-downloading");
        town.Working = false; town.Install.Wanted = town.Install.Came = 0;
        string word = Brand.Word.ToLowerInvariant();
        Directory.CreateDirectory(town.Install.Folder); File.WriteAllText(Path.Combine(town.Install.Folder, word + "-files.txt"), word + " 1\ngame river-town\nbuild " + town.Entry.build + "\nend\n");
        town.Server = new Server.State { Asked = true, Open = true, Players = 2, Most = 8, Version = town.Entry.build };
        string saves = Path.Combine(town.Entry.Saves, @"Saved\SaveGames"); Directory.CreateDirectory(saves);
        File.WriteAllText(Path.Combine(saves, "dock.json"), "{\n\t\"format\": 1,\n\t\"savedAt\": \"2026-03-15T21:14:00.000Z\",\n\t\"title\": \"The long dock\"\n}");
        Settings.Now.into["river-town"] = "dock"; town.Forget(); shell.Show();
        Draw(shell, to, "4-ready"); shell.Choose(); Draw(shell, to, "4-saves"); shell.Shut(); Choices(shell, to, words[1], town, saves); Settings.Now.into["river-town"] = "dock"; town.Forget(); shell.Show();
        shell.Story(); Draw(shell, to, "5-story"); shell.News(); Draw(shell, to, "5-whats-new");
        shell.Private(); Draw(shell, to, "6-multiplayer"); shell.Private("ABC-NEA-8AY-UMC-25Z-VDU-CN6", true); Draw(shell, to, "6-other-game");
        shell.Code(); Draw(shell, to, "7-code"); shell.Letter("bug"); Draw(shell, to, "7-bug"); shell.Options(); Draw(shell, to, "7-settings"); shell.Uninstall(); Draw(shell, to, "7-uninstall"); shell.Privacy(); Draw(shell, to, "7-privacy"); shell.Welcome(); Draw(shell, to, "7-welcome"); shell.Shut();
        town.Server = new Server.State { Asked = true, Open = true, Players = 8, Most = 8, Version = town.Entry.build }; shell.Show(); shell.Closed(); Draw(shell, to, "8-server-full"); shell.Shut();
        town.Server = new Server.State { Asked = true }; shell.Show(); shell.Closed(); Draw(shell, to, "8-server-closed"); shell.Shut();

        // the owner's PC: test versions beside the official ones, a game that has only a test version, and the admin page
        shell.owner = new Library.Keys { key = "made-up", me = "made-up" };
        Library tests = Library.Read(File.ReadAllText(words[1]).Replace("\"bell-game\", \"name\"", "\"bell-game\", \"build\": \"20260320-080000-0123abc\", \"files\": \"{home}/x\", \"exe\": \"Bell/Bell.exe\", \"name\""));
        foreach (Library.Entry one in tests.games) { one.Tests = true; one.server = null; if (one.id == "river-town") one.files = "{home}/x"; }
        tests.games.Add(new Library.Entry { id = "third-game", name = "Third Game", line = "Built an hour ago, and already here.", accent = "#A77BE0", build = "20260321-090000-0123abc", files = "{home}/x", exe = "Third/Third.exe", Tests = true, size = 900000000, download = 700000000 });
        foreach (Library.Entry one in tests.games) if (one.id != "third-game") one.picture = "x/" + one.id + ".jpg";
        tests.look = look;
        shell.Take(made, null);
        Must(shell.Find<UIElement>("Kinds").Visibility == Visibility.Visible && shell.Find<RadioButton>("Official").IsEnabled &&
            !shell.Find<RadioButton>("Test").IsEnabled, "Missing Official-only controls");
        Settings.Now.tests["river-town"] = true;
        var waiting = new Library.Entry { id = "river-town", name = "River Town", Tests = true };
        shell.Take(made, new Library { games = new List<Library.Entry> { waiting } });
        Must(!shell.shelves[0].Tests && shell.Find<RadioButton>("Official").IsChecked == true &&
            !shell.Find<RadioButton>("Test").IsEnabled, "An empty Test build blocked Official");
        shell.Take(made, tests); shell.Pick(shell.shelves[2]); Draw(shell, to, "9-new-game");
        Must(shell.Find<UIElement>("Kinds").Visibility == Visibility.Visible && !shell.Find<RadioButton>("Official").IsEnabled &&
            shell.Find<RadioButton>("Test").IsEnabled, "Missing Test-only controls");
        var panel = shell.Find<StackPanel>("PageList");
        foreach (var name in new[] { "News", "Story", "Feedback", "Together" })
        {
            var action = shell.Find<Button>(name);
            Must(action.Visibility == Visibility.Visible && action.IsEnabled, "Missing action on Test: " + name);
            Click(action);
            Must(Controls<TextBlock>(panel).Any(t => !string.IsNullOrWhiteSpace(t.Text)), "Empty action: " + name);
            if (name == "News") Must(Controls<TextBlock>(panel).Any(t => t.Text.Contains("No release notes")), "Missing release notes state");
            if (name == "Story") Must(Controls<TextBlock>(panel).Any(t => t.Text.Contains("No story")), "Missing story state");
            shell.Shut();
        }
        shell.Pick(shell.shelves[0]); Draw(shell, to, "9-test");
        shell.people = Person.Read(File.ReadAllText(words[2])); shell.rules = Rules.Read(File.ReadAllText(words[2]));
        shell.Manage("", DateTime.UtcNow); Draw(shell, to, "a-everybody"); shell.Manage("river-town", DateTime.UtcNow); Draw(shell, to, "a-game");
        shell.Given("Player Three", "maple-river-otter-candle-fern-4821", false); Draw(shell, to, "a-code");
        shell.Shut(); shell.Pick(shell.shelves[2]);
        shell.Dressing(); Draw(shell, to, "b-make-it-yours"); Down(shell, 560); Draw(shell, to, "b-make-it-yours-2"); Down(shell, 9999); Draw(shell, to, "b-make-it-yours-3"); shell.Shut();
        for (int at = 4; at < 12; ++at) tests.games.Add(new Library.Entry { id = "game-" + at, name = "Game " + at, line = "One of many.", accent = "#6C9BD9", build = "20260321-090000-0123abc", files = "{home}/x", exe = "x/x.exe", Tests = true });
        shell.Take(made, tests); Draw(shell, to, "c-many-games");
        Fresh(shell, to, words[1]);
        if (Brand.Locked) Locked(shell, to, words[1]);
        Console.WriteLine("Drawn: " + Directory.GetFiles(to, "*.png").Length);
    }

    static IEnumerable<T> Controls<T>(DependencyObject parent) where T : FrameworkElement
    {
        foreach (var child in LogicalTreeHelper.GetChildren(parent).OfType<FrameworkElement>())
        {
            if (child is T) yield return (T)child;
            foreach (var nested in Controls<T>(child)) yield return nested;
        }
    }

    static void Must(bool right, string what) { if (!right) throw new Exception(what); }
    static void Click(Button one) { one.RaiseEvent(new RoutedEventArgs(Button.ClickEvent)); }
    static void Press(Launcher shell, string title) { Click(Controls<Button>(shell.Find<StackPanel>("PageList")).Single(b => Equals(b.Content, title))); }

    /// Lets what a button started come to its end. Nothing here goes over the internet.
    static void Until(Launcher shell, Func<bool> done, string what)
    {
        var wait = System.Diagnostics.Stopwatch.StartNew();
        while (!done() && wait.ElapsedMilliseconds < 8000)
        {
            System.Threading.Thread.Sleep(5);
            shell.window.Dispatcher.Invoke(new Action(() => { }), System.Windows.Threading.DispatcherPriority.ApplicationIdle);
        }
        Must(done(), what);
    }

    /// Deleting a save asks first, takes the right one, and Play finds the newest Test version without touching Official.
    static void Choices(Launcher shell, string to, string index, Launcher.Shelf town, string saves)
    {
        File.WriteAllText(Path.Combine(saves, "auto-1.json"), "{\n\t\"format\": 1,\n\t\"savedAt\": \"2026-03-16T17:40:00.000Z\",\n\t\"home\": \"millers\",\n\t\"title\": \"The Millers\"\n}");
        Settings.Now.into["river-town"] = "millers"; town.Forget(); shell.Show(); shell.Choose();
        Action remove = () => Click(Controls<Button>(shell.Find<StackPanel>("SaveList")).Single(b => System.Windows.Automation.AutomationProperties.GetName(b) == "Delete The Millers"));
        remove(); Draw(shell, to, "4-delete-a-save");
        Press(shell, "Cancel"); Must(Saves.In(town.Entry.Saves).Count == 2, "Cancel changed a save");
        remove(); Press(shell, "Delete save");
        Must(Saves.In(town.Entry.Saves).Single().Home == "dock" && !Settings.Now.into.ContainsKey("river-town"), "Wrong save removed or selection left behind");
        Must(Directory.GetFiles(Path.Combine(town.Entry.Saves, "Saved", "Deleted saves"), "*", SearchOption.AllDirectories).Length == 1, "No copy of the deleted save");
        shell.Shut();
    }

    static void Fresh(Launcher shell, string to, string index)
    {
        string share = Path.Combine(to, "pretend-update"), next = "20260328-181500-4567abc";
        Directory.CreateDirectory(share); Environment.SetEnvironmentVariable("LAUNCHER_SHARE", share);
        Library made = Library.Read(File.ReadAllText(index)), tests = Library.Read(File.ReadAllText(index));
        tests.games.RemoveAll(one => one.id != "river-town"); tests.games[0].Tests = true; tests.games[0].server = null; tests.games[0].files = "{home}/first/files.txt";
        made.games[0].Granted = true;
        shell.owner = new Library.Keys { key = "sample" }; shell.Take(made, tests); shell.Pick(shell.shelves[0]); shell.Switch(true);
        var selected = shell.shelves[0];
        File.WriteAllText(Path.Combine(share, "index.json"), File.ReadAllText(index).Replace(selected.Entry.build, next).Replace("\"files\": \"x\"", "\"files\": \"{home}/next/files.txt\", \"saves\": \"Launcher-moved\""));
        selected.CheckingUpdate = true; // as Play does it
        var check = shell.CheckBeforePlay(selected);
        Until(shell, () => check.IsCompleted, "The check before Play never ended");
        if (check.IsFaulted) throw check.Exception;
        Must(selected == shell.shelves[0] && selected.Entry.build == next && selected.Tests && selected.Other.Entry.build != next, "Play did not pick up the new Test version independently of Official");
        Must(selected.Entry.Saves.EndsWith("Launcher-moved") && !selected.Install.Follow(selected.Entry), "The window and the game use different save folders");
        selected.CheckingUpdate = false;
        Environment.SetEnvironmentVariable("LAUNCHER_SHARE", null);
    }

    /// Three made-up games: one with everything, one where a friend hosts, one for one player.
    static Library Games(string index)
    {
        Library made = Library.Read(File.ReadAllText(index));
        made.games[1].host = "-HostPrivate"; made.games[1].invite = "-JoinInvite";
        made.games.Add(new Library.Entry { id = "third-game", name = "Third Game", line = "For one player.", accent = "#A77BE0" });
        return made;
    }

    /// A key offers Official and Test, needs one of them, and what waits on the PC never holds the key itself.
    static void KeyForms(Launcher shell, string to)
    {
        var list = shell.Find<StackPanel>("PageList");
        foreach (var pair in new Dictionary<string, int[]> { { "river-town", new[] { 15, 7 } }, { "bell-game", new[] { 7, 7 } }, { "third-game", new[] { 1, 1 } } })
            for (int selected = 1; selected <= 3; ++selected)
            {
                string folder = Path.Combine(to, Guid.NewGuid().ToString("N"));
                Environment.SetEnvironmentVariable("LAUNCHER_SHARE", folder);
                shell.SampleDesk(pair.Key, null, "Players");
                Must(!Controls<Button>(list).Any(b => Equals(b.Content, "Official") || Equals(b.Content, "Test")), "Play shortcuts found on Manage");
                Press(shell, "+  Create key");
                var choices = Controls<CheckBox>(list).ToArray();
                Must(choices.Length == 2 && Equals(choices[0].Content, "Official") && Equals(choices[1].Content, "Test"), "A key must offer only Official and Test");
                Controls<TextBox>(list).Single().Text = "Example";
                Press(shell, "Create pending key");
                Must(list.IsEnabled && !Directory.Exists(folder), "Accepted an empty selection");
                choices[0].IsChecked = (selected & 1) != 0; choices[1].IsChecked = (selected & 2) != 0;
                Press(shell, "Create pending key");
                Until(shell, () => list.IsEnabled, "The pending key was never made");
                string saved = File.ReadAllText(Directory.GetFiles(Path.Combine(folder, "pending-keys"), "*.json").Single()), code = Controls<TextBox>(list).Single().Text;
                var item = Library.Json.Deserialize<GameAccess.Pass>(saved);
                Must(code.StartsWith(Brand.Code + "-") && !saved.Contains(code) && item.game == pair.Key && item.officialMask == ((selected & 1) != 0 ? pair.Value[0] : 0) &&
                    item.testMask == ((selected & 2) != 0 ? pair.Value[1] : 0), "Wrong pending key permissions: " + pair.Key + " " + saved);
            }
        Environment.SetEnvironmentVariable("LAUNCHER_SHARE", null);
    }

    /// Who sees what: a buyer, somebody with a Test version, the owner. Only for a launcher whose games are locked. Nothing is asked over the internet.
    static void Locked(Launcher shell, string to, string index)
    {
        Action<bool, bool> controls = (manage, toggle) => Must((shell.Find<UIElement>("Manage").Visibility == Visibility.Visible) == manage && (shell.Find<UIElement>("Kinds").Visibility == Visibility.Visible) == toggle, "Wrong Manage or Test visibility");
        var page = shell.Find<StackPanel>("PageList");
        Action<bool, string> join = (allowed, when) => { shell.Private(); Must(Controls<Button>(page).Any(b => System.Windows.Automation.AutomationProperties.GetName(b) == "Join Long Pond" && b.IsEnabled) == allowed, "Wrong server join permission: " + when); };
        Settings.Now.last = "river-town"; shell.owner = null; shell.people = null; shell.rules = null;
        var access = new GameAccess.Reply { games = new List<Library.Entry>(), tests = new List<Library.Entry>(), buy = new List<string> { "river-town" } };
        shell.ApplyCatalog(Games(index), access); shell.Pick(shell.shelves[0]);
        controls(false, false); Draw(shell, to, "x-buyer"); join(false, "not bought"); shell.Shut();
        shell.Unlock(); Draw(shell, to, "x-buy"); shell.Shut();
        shell.Options(); Draw(shell, to, "x-settings");
        Press(shell, "Server invite code"); Controls<TextBox>(page).Single().Text = Brand.Code + "-0123456789abcdef0123456789abcdef"; Press(shell, "Save server code");
        Must(Controls<TextBlock>(page).Any(t => t.Text.Contains("Redeem a code in Settings for this game key")), "A server invitation took a game key");
        shell.RedeemPage(); Draw(shell, to, "x-redeem"); shell.Shut();

        access.games.Add(Games(index).games[0]); access.paid = new List<string> { "river-town" };
        shell.ApplyCatalog(Games(index), access); controls(false, false);
        Must(shell.shelves[0].Entry.Granted && !shell.shelves[1].Entry.Granted && !shell.shelves[2].Entry.Granted, "Wrong game unlocked");
        access.tests.Add(Games(index).games[0]);
        shell.ApplyCatalog(Games(index), access); controls(false, true); shell.Switch(true);
        Must(shell.shelves[0].Entry.Preview, "The Test version did not open");
        shell.Pick(shell.shelves[1]); controls(false, false); shell.Pick(shell.shelves[0]);
        access.tests.Clear(); shell.ApplyCatalog(Games(index), access); controls(false, false);
        Must(!shell.shelves[0].Tests, "Test stayed visible after it was taken away");

        // sold on itch.io: the page there and the sign-in instead of a checkout, and only for the game that has a page
        var shop = "{\"games\":[],\"tests\":[],\"prices\":{\"river-town\":{\"amount\":500,\"currency\":\"usd\"}},\"itch\":{\"client\":\"x\",\"status\":\"\",\"buy\":[\"river-town\",\"bell-game\"],\"pages\":{\"river-town\":\"https://river.itch.io/river-town\",\"bell-game\":\"https://itch.io.example.com/bell-game\"}}}";
        Func<string, bool> button = name => Controls<Button>(page).Any(b => (b.Content + "").StartsWith(name));
        shell.ApplyCatalog(Games(index), Library.Json.Deserialize<GameAccess.Reply>(shop)); shell.Pick(shell.shelves[0]);
        Must(Equals(shell.Find<Button>("Play").Content, "Buy or sign in"), "No way to itch.io"); Draw(shell, to, "x-itch-buyer");
        shell.Unlock(); Draw(shell, to, "x-itch"); Must(button("Buy on itch.io  ·  $5 USD") && button("Sign in with itch.io") && !button("Buy Official") && !button("Restore a purchase"), "Wrong buttons for a game on itch.io"); shell.Shut();
        shell.Pick(shell.shelves[1]); shell.Unlock(); Must(!button("Buy on") && !button("Sign in"), "A page that isn't on itch.io was offered"); shell.Shut();
        shell.ApplyCatalog(Games(index), Library.Json.Deserialize<GameAccess.Reply>(shop.Replace("\"buy\":[\"river-town\",\"bell-game\"]", "\"buy\":[]"))); shell.Pick(shell.shelves[0]);
        shell.Unlock(); Must(!button("Buy on") && button("Sign in with itch.io"), "Paused sales still sell, or lock out who owns it"); Must(!button("Disconnect"), "Nothing to disconnect here"); shell.Shut();
        shell.ApplyCatalog(Games(index), Library.Json.Deserialize<GameAccess.Reply>(shop.Replace("\"status\":\"\"", "\"status\":\"\",\"linked\":true"))); shell.Pick(shell.shelves[0]);
        shell.Unlock(); Must(button("Sign in with itch.io") && button("Disconnect itch.io"), "A sign-in whose answer got lost can't be undone"); shell.Shut();

        // a tester sees what Official costs, also when the Test version names another price
        var selling = Games(index); selling.games[0].price = new Library.Cost { amount = 500 };
        var trial = Games(index).games[0]; trial.price = new Library.Cost();
        shell.ApplyCatalog(selling, new GameAccess.Reply { games = new List<Library.Entry>(), tests = new List<Library.Entry> { trial }, buy = new List<string> { "river-town" } });
        shell.Pick(shell.shelves[0]); shell.Switch(true); Must(shell.shelves[0].Tests, "No Test version to look at");
        shell.Unlock(); Draw(shell, to, "x-buy-from-test");
        Must(Controls<Button>(page).Any(b => Equals(b.Content, "Buy Official  ·  $5 USD")) && Controls<TextBlock>(page).Any(t => t.Text.Contains("$5 USD")) && !Controls<Button>(page).Any(b => (b.Content + "").Contains("free")), "A tester sees the wrong price"); shell.Shut();

        // the public list is empty or older, and the server that sells the game says its price
        foreach (var known in new[] { new Library { format = 1 }, Games(index) })
        {
            foreach (var one in known.games) one.price = new Library.Cost();
            shell.ApplyCatalog(known, Library.Json.Deserialize<GameAccess.Reply>("{\"games\":[],\"tests\":[{\"id\":\"river-town\",\"name\":\"River Town\",\"build\":\"20260315-181500-0123abc\",\"files\":\"x\",\"price\":{\"amount\":0,\"currency\":\"usd\"}}],\"buy\":[\"river-town\",\"bell-game\"],\"prices\":{\"river-town\":{\"amount\":500,\"currency\":\"usd\"}}}"));
            shell.Pick(shell.shelves[0]); shell.Switch(true); shell.Unlock();
            Must(Controls<Button>(page).Any(b => Equals(b.Content, "Buy Official  ·  $5 USD")) && shell.Cost(shell.shelves[0].Entry) == "$5 USD", "A paid game looks free"); shell.Shut();
        }

        // nothing on the list yet, and somebody was invited: the place for the code is there all the same
        shell.ApplyCatalog(new Library { format = 1 }, new GameAccess.Reply { games = new List<Library.Entry>(), tests = new List<Library.Entry>() });
        Draw(shell, to, "x-nothing-yet"); shell.Options(); Draw(shell, to, "x-nothing-yet-settings");
        Press(shell, "Redeem a code"); Must(Controls<TextBox>(page).Count() == 1 && Controls<Button>(page).Any(b => Equals(b.Content, "Redeem code")), "No place for a code"); shell.Shut();

        // a list from an older launcher.py: Test and Official in one folder. The launcher keeps them apart and doesn't start that Test version
        Library both = Games(index), mixed = Games(index); both.games[0].saves = mixed.games[0].saves = "Launcher-check"; mixed.games[0].Tests = true;
        shell.owner = new Library.Keys { key = "sample" }; shell.Take(both, mixed); shell.Pick(shell.shelves[0]); shell.Switch(true);
        Must(shell.shelves[0].Tests && shell.shelves[0].Entry.Shared && shell.shelves[0].Entry.Saves != shell.shelves[0].Other.Entry.Saves && !shell.shelves[0].Other.Entry.Shared, "Test and Official share their saves");
        shell.owner = null;

        Library home = Games(index);
        foreach (var one in home.games) { one.Tests = true; one.files = "{home}/sample"; }
        shell.owner = new Library.Keys { key = "sample" }; shell.Take(Games(index), home); controls(true, true);
        shell.Options(); Draw(shell, to, "x-owner-settings");
        Must(!Controls<Button>(page).Any(b => Equals(b.Content, "Server invite code")) && Controls<TextBox>(page).Count() == 1, "The owner should only need a name"); shell.Shut();
        var play = shell.Find<Button>("Play");
        for (int i = 1; i < 3; i++)
        {
            home.games[i].build = "20260328-181500-4567abc";
            Settings.Now.tests[home.games[i].id] = false;
            shell.Take(Games(index), home); shell.Pick(shell.shelves[i]); shell.Switch(false);
            Must(!shell.Find<RadioButton>("Official").IsEnabled && shell.Find<RadioButton>("Test").IsEnabled &&
                shell.Find<RadioButton>("Test").IsChecked == true && play.IsEnabled, "No way to play the Test build");
            if (i == 1) Draw(shell, to, "x-test-only");
            Must(shell.shelves[i].Tests && Equals(play.Content, "Install") && !shell.shelves[i].Other.Entry.Granted,
                "Automatic fallback changed Official access or failed to select Test");
        }
        shell.Pick(shell.shelves[0]); shell.Switch(true); Draw(shell, to, "x-owner");
        var test = shell.shelves[0]; var official = test.Other;
        official.Entry.HomeOfficial = true; official.Entry.files = "{home}/sample"; official.Entry.number = "0.9.1";
        Must(test.Tests && test.Entry.Saves != official.Entry.Saves && !Install.How(official.Entry, Install.Way.Join, "", "").Contains("river-town-test.txt"), "Mixed editions");
        official.Server = new Server.State { Asked = true, Open = true, Version = official.Entry.build, Ping = 42 }; shell.Show();
        test.Entry.notes[0].lines.Add(new[] { "[fix] Doors", "They close again behind you." });
        shell.News(); Draw(shell, to, "x-news");
        var news = Controls<TextBlock>(page).Select(t => t.Text).ToList();
        Must(news.Contains("Features & changes") && news.Contains("Bug fixes") && news.Contains("Doors") && news.IndexOf("Bug fixes") < news.IndexOf("Doors"), "Wrong release note sections"); shell.Shut();
        join(true, "Official, seen from Test"); Draw(shell, to, "x-servers-test"); shell.Shut();

        // a Test server of its own: another address, another code, and neither world hears of the other one's
        shell.owner.code = "sample-code-for-everybody";
        shell.owner.testServers["river-town"] = new Library.TestServer { name = "Long Pond Test", address = "somewhere.example:7779", asking = "somewhere.example:7780", code = "sample-test-only-code" };
        shell.Take(new Library { games = shell.shelves.Select(one => one.Tests ? one.Other.Entry : one.Entry).ToList() }, home);
        Must(Install.How(test.Entry, Install.Way.Play, "", "").Contains("river-town-test.txt"), "The Test version doesn't hear of its own server");
        string servers = Path.Combine(Library.Root, "servers"), inside = File.ReadAllText(Path.Combine(servers, "river-town-test.txt")), outside = File.ReadAllText(Path.Combine(servers, "river-town.txt"));
        Must(inside.Contains("sample-test-only-code") && !inside.Contains("sample-code-for") && outside.Contains("sample-code-for") && !outside.Contains("sample-test-only"), "Shared a server invitation between worlds");
        test.Entry.number = ""; test.Server = new Server.State { Open = true, Asked = true, Version = test.Entry.build, Players = 3, Most = 12, Ping = 118 };
        join(true, "both servers"); Draw(shell, to, "x-servers-both");
        Must(Controls<TextBlock>(page).Any(t => t.Text == "3 / 12") && Controls<TextBlock>(page).Any(t => t.Text == "118 ms"), "Missing player count or ping"); shell.Shut();
        shell.owner.testServers.Clear(); test.Entry.server = null; Settings.Now.name = "";
        join(true, "Official from Test"); Click(Controls<Button>(page).Single(b => System.Windows.Automation.AutomationProperties.GetName(b) == "Join Long Pond"));
        Must(!shell.shelves[0].Tests && Controls<TextBox>(page).Count() == 1, "Joining Official from Test should only need a name"); shell.Shut();
        join(true, "Official"); Draw(shell, to, "x-servers-official"); shell.Shut();
        official.Entry.accessMask = 7; join(false, "no server allowed"); shell.Shut(); official.Entry.accessMask = 15;
        official.Server.Most = official.Server.Players = 4; join(false, "full"); shell.Shut();
        official.Server.Most = official.Server.Players = 0; official.Server.Version = "old"; join(false, "another version"); shell.Shut();
        official.Server.Version = official.Entry.build; Settings.Now.name = "Sam"; shell.Switch(true);

        var sam = new GameAccess.Pass { label = "Player One", game = "river-town", person = "12345678", test = true, status = "Active", officialMask = 15, testMask = 7, officialLimit = 15, testLimit = 7, paid = true };
        var other = new GameAccess.Pass { label = "Player Two", game = "river-town", person = "23456789", test = true, status = "Active", testMask = 7, officialLimit = 15, testLimit = 7 };
        var grants = new GameAccess.Reply { people = new List<GameAccess.Pass> { sam, other }, players = new List<GameAccess.Pass> { sam, other } };
        shell.SampleDesk("river-town", grants, "Players"); Draw(shell, to, "y-players");
        shell.SampleDesk("river-town", grants, "Keys"); Draw(shell, to, "y-keys");
        shell.EditKey(null, false); Draw(shell, to, "y-create"); shell.EditKey(sam, true); Draw(shell, to, "y-player");
        Press(shell, "Give access without a key"); Must(!Controls<CheckBox>(page).Any(), "Offered a duplicate grant");
        Press(shell, "Bell Game"); Draw(shell, to, "y-give"); Must(Controls<CheckBox>(page).Count() == 2, "Direct access must offer two editions");
        shell.EditKey(other, true); Press(shell, "Give access without a key"); Must(Equals(Controls<CheckBox>(page).Single().Content, "Official"), "Offered Test twice");
        shell.EditKey(other, true); Press(shell, "Advanced limits and player name"); Draw(shell, to, "y-limits");
        shell.SampleDesk("river-town", null, "Players"); Draw(shell, to, "y-offline");
        foreach (string section in new[] { "Servers", "Activity", "Feedback" }) { shell.SampleDesk("river-town", grants, section); Draw(shell, to, "y-" + section.ToLowerInvariant()); }
        shell.SampleDesk("third-game", grants, "Keys"); shell.EditKey(null, false); Draw(shell, to, "y-solo");

        foreach (var address in new[] { "http://machine.example.ts.net/library/", "https://machine.example.ts.net/library/?q=1", "https://a:b@machine.example.ts.net/library/", "https://machine.example.ts.net/", "https://203.0.113.7/library/", "file:///library/" })
        {
            try { GameAccess.Endpoint(new Library.Keys { privateLibrary = address }); }
            catch (IOException) { continue; }
            throw new Exception("An unsafe owner address was accepted: " + address);
        }
        const string endpoint = "https://machine.example.ts.net:8443/library/";
        Must(GameAccess.Endpoint(new Library.Keys { privateLibrary = endpoint }) == endpoint, "The owner's private address was lost");
        KeyForms(shell, to);
        shell.Shut(); shell.owner = null;
    }

    /// A picture as if it had come from the internet.
    static void Lay(string from, Library.Entry one)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(Launcher.Fetched(one)));
        File.Copy(Path.Combine(from, one.picture.Substring(2)), Launcher.Fetched(one), true);
    }

    static void Down(Launcher shell, double to) { ((System.Windows.Controls.ScrollViewer)shell.window.FindName("PageScroll")).ScrollToVerticalOffset(to); }

    static void Draw(Launcher shell, string to, string name)
    {
        Window window = shell.window;
        var page = (FrameworkElement)window.Content;
        TextElement.SetForeground(page, window.Foreground); TextElement.SetFontFamily(page, window.FontFamily); TextElement.SetFontSize(page, window.FontSize);
        var size = new Size(1180, 700);
        page.Measure(size); page.Arrange(new Rect(size)); page.UpdateLayout();
        ((UIElement)window.FindName("Picture")).BeginAnimation(UIElement.OpacityProperty, null);
        window.Dispatcher.Invoke(new Action(() => { }), System.Windows.Threading.DispatcherPriority.ApplicationIdle);
        var bitmap = new RenderTargetBitmap(1180, 700, 96, 96, PixelFormats.Pbgra32);
        var back = new DrawingVisual();
        using (DrawingContext draw = back.RenderOpen()) draw.DrawRectangle(window.Background, null, new Rect(size));
        bitmap.Render(back); bitmap.Render(page);
        var png = new PngBitmapEncoder(); png.Frames.Add(BitmapFrame.Create(bitmap));
        using (var file = File.Create(Path.Combine(to, name + ".png"))) png.Save(file);
    }
}
