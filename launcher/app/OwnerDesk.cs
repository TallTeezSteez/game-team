using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

sealed partial class Launcher
{
    GameAccess.Reply directory;
    string focusGame = "", section = "Players", connection = "", receipt = "";
    int refresh;
    string search = "";
    bool allGames;
    bool InLibrary { get { return section == "Players" || section == "Keys"; } }
    readonly List<GameAccess.Pass> drafts = new List<GameAccess.Pass>();
    static readonly string[] modes = { "Solo", "Host", "Join friend", "Server" };
    /// Which ways to play a version of a game has: one for each of those words, 1, 2, 4 and 8. The library says it, from what each build can do.
    /// Without an answer yet, the lists on this PC do.
    int Possible(string game, bool test)
    {
        Dictionary<string, int> known;
        int found;
        if (directory != null && directory.supported != null && directory.supported.TryGetValue(game, out known) && known.TryGetValue(test ? "test" : "official", out found)) return found;
        Library.Entry entry = (test && tests != null ? tests.games : library.games).FirstOrDefault(one => one.id == game) ?? library.games.FirstOrDefault(one => one.id == game);
        return entry == null ? 1 : 1 | (entry.Private ? 6 : 0) | (!test && entry.Dedicated ? 8 : 0);
    }

    string Editions(string game, int official, int test)
    {
        if ((official | test) == 0) return "None";
        string text = official == 0 ? "Test" : test == 0 ? "Official" : "Official + Test";
        return text + ((official != 0 && official != Possible(game,false)) ||
            (test != 0 && test != Possible(game,true)) ? "  (limited)" : "");
    }

    // Only a fingerprint of an offline key goes into the owner's private folder.
    static string DraftFolder { get { return Path.Combine(Library.Share, "pending-keys"); } }
    static string PendingPath(GameAccess.Pass p)
    {
        if (!System.Text.RegularExpressions.Regex.IsMatch(p.fingerprint ?? "", @"\A[0-9a-f]{64}\z")) throw new IOException();
        return Path.Combine(DraftFolder, p.fingerprint + ".json");
    }

    internal static string QueueKey(GameAccess.Pass p)
    {
        if (string.IsNullOrEmpty(Library.Share)) throw new IOException();
        byte[] random = new byte[16];
        using (var r = RandomNumberGenerator.Create()) r.GetBytes(random);
        string code = Brand.Code + "-" + BitConverter.ToString(random).Replace("-", "").ToLowerInvariant();
        byte[] bytes = Encoding.ASCII.GetBytes(code);
        p.fingerprint = Pieces.Digest(bytes, 0, bytes.Length);
        Directory.CreateDirectory(DraftFolder);
        string path = PendingPath(p);
        using (var file = new FileStream(path + ".part", FileMode.CreateNew, FileAccess.Write))
        using (var writer = new StreamWriter(file)) writer.Write(Library.Json.Serialize(p));
        File.Move(path + ".part", path);
        return code;
    }

    static List<GameAccess.Pass> ReadDrafts()
    {
        var result = new List<GameAccess.Pass>();
        if (Library.Share != "" && Directory.Exists(DraftFolder))
            foreach (var file in Directory.GetFiles(DraftFolder, "*.json"))
            {
                var p = Library.Json.Deserialize<GameAccess.Pass>(File.ReadAllText(file));
                if (p != null && PendingPath(p) == file) result.Add(p);
            }
        return result;
    }

    async void OwnerAccess(string game, string view = "Players", bool keepFilter = false, string message = "")
    {
        if (owner == null) return;
        if (!Brand.Locked) { Manage(game); return; } // open to everybody: there are no keys, only who may join a server
        focusGame = game;
        section = view;
        receipt = message;
        if (!keepFilter) { search = ""; allGames = false; }
        directory = null;
        int request = ++refresh;
        connection = "Connecting…";
        Dashboard();
        var task = Task.Run(() => ReadDrafts());
        if (!busy && (people == null || !InLibrary)) LoadActivity();
        try
        {
            var loaded = await task;
            if (request != refresh) return;
            drafts.Clear(); drafts.AddRange(loaded);
        }
        catch (Exception) { receipt = "Could not read pending keys. Check your home connection."; }
        GameAccess.Reply answer = null;
        try { answer = await GameAccess.Ask(new { action = "dashboard", game }, owner); }
        catch (Exception) { }
        if (request != refresh) return;
        directory = answer != null && answer.players != null && answer.people != null ? answer : null;
        connection = directory == null ? "Library offline" : "Library connected";
        if (page == "Manage" && InLibrary) Dashboard();
    }

    async void LoadActivity()
    {
        await Fetch();
        if (page == "Manage" && !InLibrary) Dashboard();
    }

    static StackPanel Row() { return new StackPanel { Orientation = Orientation.Horizontal }; }

    Border PanelBox(UIElement child)
    {
        return new Border { Child = child, Background = (Brush)window.Resources["Raised"], CornerRadius = new CornerRadius(14),
            Padding = new Thickness(18, 14, 18, 14), Margin = new Thickness(0, 0, 0, 12) };
    }

    void DeskTabs(string active)
    {
        var bar = Find<StackPanel>("TabList");
        bar.Children.Clear();
        Find<UIElement>("Tabs").Visibility = Visibility.Visible;
        foreach (string title in new[] { "Players", "Keys", "Servers", "Activity", "Feedback" })
        {
            var item = new RadioButton { Content = title, GroupName = "desk", IsChecked = title == active, Style = (Style)window.Resources["Kind"] };
            item.Click += (s,e) => { section = title; receipt = search = ""; allGames = false; Dashboard(); };
            bar.Children.Add(item);
        }
    }

    internal void SampleDesk(string game, GameAccess.Reply sample, string view)
    {
        focusGame = game; directory = sample; section = view;
        connection = sample == null ? "Library offline" : "Library connected";
        Dashboard();
    }

    internal void Dashboard()
    {
        if (owner == null) return;
        var list = Open("Manage", 1180);
        Tint(Game(focusGame));
        DeskTabs(section);
        var games = new WrapPanel();
        foreach (var game in Everything)
        {
            var art = Picture(game, 160);
            var tile = Row();
            if (art != null) tile.Children.Add(new Border { Background = new ImageBrush(art) { Stretch = Stretch.UniformToFill },
                CornerRadius = new CornerRadius(9), Width = 48, Height = 48, Margin = new Thickness(0,0,14,0) });
            var title = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            Say(title, game.name, 18).FontWeight = FontWeights.SemiBold;
            tile.Children.Add(title);
            var card = new Button { Style = (Style)window.Resources["Choice"], Width = 358, Margin = new Thickness(0,0,12,12), Content = tile,
                HorizontalContentAlignment = HorizontalAlignment.Left };
            if (game.id == focusGame)
            {
                card.Content = null;
                var active = PanelBox(tile);
                active.Width = 358; active.Margin = card.Margin; active.BorderThickness = new Thickness(1.5);
                active.BorderBrush = (Brush)window.Resources["Accent"];
                games.Children.Add(active);
            }
            else { card.Click += (s,e) => { focusGame = game.id; receipt = search = ""; allGames = false; Dashboard(); }; games.Children.Add(card); }
        }
        games.Margin = new Thickness(0,0,0,6);
        list.Children.Add(games);
        if (receipt != "") Tell(list, receipt, Server.Amber);
        var actions = Row();
        actions.HorizontalAlignment = HorizontalAlignment.Right;
        if (InLibrary)
        {
            Act(actions, "Refresh", () => OwnerAccess(focusGame,section,true)).IsEnabled = connection != "Connecting…";
            var make = Big(actions, "+  Create key", () => EditKey(null, false));
            make.Height = 42; make.Margin = new Thickness(8,0,0,0);
            DirectoryRows(list, actions);
            return;
        }
        if (section != "Servers")
        {
            Act(actions, "Refresh", () => OwnerAccess(focusGame,section)).IsEnabled = !busy;
            list.Children.Add(actions);
        }
        var friends = people == null ? new List<Friend>() : Friend.All(people, rules);
        if (section == "Servers")
        {
            Library.Entry chosen = Game(focusGame);
            if (chosen == null || chosen.Tests || !Served(chosen))
                Tell(list, chosen != null && chosen.Private ? chosen.name + " has private games. The host invites a friend from Multiplayer." :
                    Called(focusGame) + (chosen != null && chosen.Tests ? " has no Official version yet, so it has no server." : " supports solo play only."), Server.Grey);
            else
            {
                Running(list, Game(focusGame));
                Head(list, "Friends’ server", 12);
                Say(list, "Game access includes multiplayer. Invite players here to join your server.", 15, true);
                Big(list, "Manage server and invitations", () => Manage(focusGame));
            }
        }
        else if (section == "Activity")
        {
            Head(list, "Recent players", 0);
            var recent = friends.Where(p => p.Here(focusGame, rules)).OrderByDescending(p => p.Last).ToList();
            if (recent.Count == 0) Say(list, busy ? "Loading activity…" : people == null ? "Activity is unavailable. Refresh to reconnect." : "No recent sessions for this game.", 15,true);
            foreach (var f in recent)
                FriendRow(list, f);
            Word(list, "All multiplayer profiles and session history", () => Manage(""));
        }
        else
        {
            if (people == null) Say(list, "Feedback is unavailable. Refresh to reconnect.", 16, true);
            else { tab = focusGame; Letters(list, friends, focusGame); }
        }
    }

    void FriendRow(StackPanel list, Friend friend)
    {
        var row = Row();
        Act(row, "Profile and server access", () => { Clean(); tab = focusGame; Alone(friend.Id); });
        var line = Cells(new double[]{ 330, 390 }, Cell(friend.Name), Cell("Last active  ·  " + Ago(friend.Last), Soft), row);
        line.Margin = new Thickness(0,6,0,6);
        list.Children.Add(line);
    }

    void DirectoryRows(StackPanel list, StackPanel actions)
    {
        bool keys = section == "Keys";
        var filter = new StackPanel();
        var find = Field(filter, search, 60, "Search name or player ID");
        find.Margin = new Thickness(0);
        var all = new CheckBox { Content = "All games", IsChecked = allGames, VerticalAlignment = VerticalAlignment.Center };
        var tools = directory == null && (!keys || drafts.Count == 0)
            ? Cells(new double[] { 600 }, Cell(connection, Soft), actions)
            : Cells(new double[] { 82, 341, 24, 145, 198 }, Cell("Search", Soft), filter, null, all,
                directory == null ? null : Lit(Server.Green, "Library connected"), actions);
        tools.Margin = new Thickness(0,0,0,18);
        list.Children.Add(tools);
        if (directory == null)
        {
            var box = new StackPanel();
            if (keys && drafts.Count > 0) Say(box, connection, 17);
            Say(box, keys ? "Only pending keys are visible. Activate them here once the library connects." :
                "Use Create key to prepare an invitation. You can activate keys and manage players once the library connects.", 15, true, 3);
            list.Children.Add(PanelBox(box));
        }
        if (!keys)
        {
            int waiting = drafts.Count(p => allGames || p.game == focusGame);
            if (waiting > 0) Act(list, "Review pending keys (" + waiting + ")", () => { section = "Keys"; search = ""; Dashboard(); }).Margin = new Thickness(0,0,0,14);
            if (directory == null) return;
        }
        else if (directory == null && drafts.Count == 0) return;
        var results = new StackPanel();
        list.Children.Add(results);
        Action show = () =>
        {
            results.Children.Clear();
            string q = find.Text.Trim();
            Func<string,bool> matches = str => (str ?? "").IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0;
            var rows = keys ? drafts.Concat(directory == null ? new List<GameAccess.Pass>() : directory.people)
                            : directory == null ? new List<GameAccess.Pass>() : directory.players;
            double[] widths = { 250, 184, 196, 285 };
            results.Children.Add(Top(widths, "Player", "Game", "Status", "Permissions", ""));
            int count = 0;
            foreach (var r in rows.Where(r => (all.IsChecked == true || r.game == focusGame) && (matches(r.label) || matches(r.person))))
            {
                count++;
                var who = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
                who.Children.Add(Cell(r.label));
                if (!string.IsNullOrEmpty(r.person)) who.Children.Add(Cell("ID  " + r.person.Substring(0,8), Soft));
                bool pending = r.fingerprint != null;
                int om = keys ? r.officialMask : r.officialMask & r.officialLimit;
                int tm = keys ? r.testMask : r.testMask & r.testLimit;
                var edit = Act(null, pending ? "Review" : keys ? "Edit key" : "Edit access", () => EditKey(r, !keys));
                string state = pending ? "Pending" : keys ? (r.status == "Waiting for code" ? "Unclaimed" : r.status) :
                    (r.officialLimit | r.testLimit) == 0 ? "Blocked" : (om | tm) == 0 ? "No access" : r.paid ? "Purchased" : r.itch ? "itch.io" : "Granted";
                var line = Cells(widths, who, Cell(Called(r.game)), Cell(state, pending ? Lamp(Server.Amber) : Soft),
                    Cell(Editions(r.game,om,tm)), edit);
                line.Margin = new Thickness(0,10,0,10);
                results.Children.Add(Rule()); results.Children.Add(line);
            }
            if (count == 0) Say(results, q.Length > 0 ? "No matches." : keys ? "No keys to show for this selection." :
                "No library players to show for this selection.", 15, true, 12);
        };
        find.TextChanged += (s,e) => { search = find.Text; show(); };
        all.Click += (s,e) => { allGames = all.IsChecked == true; show(); };
        show();
    }

    static readonly double[] ModeWidths = { 170, 148, 148, 180 };
    Func<int> ModeRow(StackPanel list, string title, int available, int chosen)
    {
        var cells = new List<UIElement> { Cell(title) };
        var boxes = new List<CheckBox>();
        for (int i = 0; i < modes.Length; ++i)
        {
            int flag = 1 << i;
            var box = new CheckBox { Content = modes[i], IsChecked = (chosen & flag) != 0,
                IsEnabled = (available & flag) != 0, VerticalAlignment = VerticalAlignment.Center };
            System.Windows.Automation.AutomationProperties.SetName(box, title + " " + modes[i]);
            boxes.Add(box);
            cells.Add(box.IsEnabled ? (UIElement)box : Cell("—", Soft));
        }
        var line = Cells(ModeWidths, cells.ToArray());
        line.MinHeight = 46; list.Children.Add(line);
        return () => boxes.Select((b,i) => b.IsEnabled && b.IsChecked == true ? 1 << i : 0).Sum();
    }

    Func<int> EditionChoice(StackPanel row, string game, bool test, int initial)
    {
        int full = Possible(game,test);
        var box = new CheckBox { Content = test ? "Test" : "Official", IsChecked = initial != 0,
            Margin = new Thickness(0,4,54,4) };
        row.Children.Add(box);
        // Preserve an older, limited key even when the other edition changes.
        return () => box.IsChecked == true ? (initial == 0 ? full : initial) : 0;
    }

    StackPanel Permissions(StackPanel list)
    {
        Say(list, "Permissions", 16, false, 18).FontWeight = FontWeights.SemiBold;
        var row = Row();
        var panel = PanelBox(row);
        panel.Margin = new Thickness(0,8,0,10);
        list.Children.Add(panel);
        return row;
    }

    void PlayerAccess(GameAccess.Pass p)
    {
        var list = Open("Player access", 670);
        Tint(Game(p.game));
        Word(list, "‹  Back to players", Dashboard);
        Say(list, p.label, 24, false, 6);
        Say(list, Called(p.game) + "   ·   PC " + p.person.Substring(0,8), 15, true, 2);
        Head(list, "Can play now", 20);
        Say(list, Editions(p.game,p.officialMask & p.officialLimit,p.testMask & p.testLimit),18).Foreground = (Brush)window.Resources["Accent"];
        if (p.paid) Say(list, "Purchased Official", 15, true, 4);
        if (p.itch) Say(list, "Owns Official on itch.io", 15, true, 4);
        bool limited = p.officialLimit != Possible(p.game,false) || p.testLimit != Possible(p.game,true);
        if (limited) Say(list, "This PC has restrictions. Use Advanced limits to change them.", 15, true, 6);
        Big(list, "Give access without a key", () => Give(p,p.game));
        if (directory != null)
            foreach (var entry in directory.people.Where(k => k.game == p.game && k.person == p.person))
                Word(list, "Edit or revoke   ·   " + Editions(p.game,entry.officialMask,entry.testMask) + "   ·   " + entry.label, () => EditKey(entry,false));
        Word(list, "Advanced limits and player name", () => Limits(p));
        if ((p.officialLimit | p.testLimit) != 0)
            Word(list, "Block this game on this PC", () => ConfirmAccess(p,true));
        else Word(list, "Restore access on this PC", () => Limits(p));
    }

    void Limits(GameAccess.Pass p)
    {
        var list = Open("Advanced limits", 934);
        Word(list, "‹  Back to player", () => PlayerAccess(p));
        Say(list, Called(p.game) + "   ·   PC " + p.person.Substring(0,8), 21, false, 8);
        Say(list, "Player name", 15, false, 12);
        var label = Field(list,p.label,60,"Player name");
        Say(list, "Checked modes are allowed if this player owns the edition. Uncheck a mode to block it on this PC, including for future keys.", 15, true, 15);
        var options = new StackPanel();
        var official = ModeRow(options,"Official",Possible(p.game,false),p.officialLimit);
        var test = ModeRow(options,"Test",Possible(p.game,true),p.testLimit);
        list.Children.Add(PanelBox(options));
        Act(list, "Allow all supported modes", () =>
        {
            foreach (Grid line in options.Children)
                foreach (var box in line.Children.OfType<CheckBox>()) box.IsChecked = true;
        });
        var info = Say(list,"",15,true,8);
        Big(list, "Save limits", () =>
        {
            string name = label.Text.Trim();
            if (name == "") { info.Text = "Enter a name."; return; }
            if ((official() | test()) == 0) { ConfirmAccess(p,true); return; }
            SaveRights(new { action="limit", p.game, p.person, label=name, officialLimit=official(), testLimit=test() },
                new GameAccess.Pass { game=p.game, label=name },info);
        });
    }

    internal void EditKey(GameAccess.Pass p, bool player)
    {
        if (owner == null) return;
        if (player) { PlayerAccess(p); return; }
        string game = p == null ? focusGame : p.game;
        bool pending = p != null && p.fingerprint != null;
        bool draft = pending || (p == null && directory == null);
        var list = Open(p == null ? "Create key" : pending ? "Pending key" : "Edit key", 620);
        Tint(Game(game));
        Word(list, "‹  Back to " + section.ToLowerInvariant(), Dashboard);
        Say(list, Called(game), 25, false, 5).Foreground = (Brush)window.Resources["Accent"];
        Say(list, "Player name", 16, false, 15).FontWeight = FontWeights.SemiBold;
        var label = Field(list, p == null ? "" : p.label, 60, "Player name");
        label.IsReadOnly = p != null;
        var options = Permissions(list);
        var official = EditionChoice(options,game,false,p == null ? 0 : p.officialMask);
        var test = EditionChoice(options,game,true,p == null ? 0 : p.testMask);
        options.IsEnabled = !pending;
        if (p != null && ((p.officialMask != 0 && p.officialMask != Possible(game,false)) ||
            (p.testMask != 0 && p.testMask != Possible(game,true))))
            Say(list, "This older key keeps its existing mode restrictions. Create a new key for full access.", 15, true);
        else if (!pending) Say(list, "Choose one or both. Each includes all supported ways to play.",15,true);
        if (pending) Say(list, directory == null ? "Connect the library to activate this key." : "Activate to start the 7-day redemption window.",15,true,5);
        else if (p == null) Say(list, draft ? "Library offline. Activate this key in Keys when connected, then share it." :
            "One PC per key. Redeem within 7 days.", 14, true, 5);
        var info = Say(list, "", 15, true, 8);
        var buttons = Row(); list.Children.Add(buttons);
        var save = Big(buttons, pending ? "Activate key" : p != null ? "Save key" : draft ? "Create pending key" : "Create key", async () =>
        {
            int o = official(), t = test();
            if (label.Text.Trim() == "") { info.Text = "Enter the player’s name."; return; }
            if ((o | t) == 0) { info.Text = "Choose Official, Test or both."; return; }
            var item = new GameAccess.Pass { game = game, official = o != 0, test = t != 0, officialMask = o, testMask = t, label = label.Text.Trim() };
            if (p == null && draft)
            {
                list.IsEnabled = false;
                try
                {
                    string code = await Task.Run(() => QueueKey(item));
                    drafts.Add(item);
                    KeyReady(item, code, true);
                }
                catch (Exception) { info.Text = "Could not save this key. Check your private home folder."; }
                finally { list.IsEnabled = true; }
                return;
            }
            SaveRights(new {action=pending ? "register" : p == null ? "issue" : "change", game,
                id=p == null ? null : p.id, fingerprint=pending ? p.fingerprint : null, item.label,
                item.official, item.test, item.officialMask, item.testMask}, pending ? p : item, info);
        });
        save.IsEnabled = !pending || directory != null;
        if (p != null) Word(list, pending ? "Discard pending key" : "Revoke key", () => ConfirmAccess(p,false));
    }

    void Give(GameAccess.Pass player, string game)
    {
        var list = Open("Give access", 670);
        Tint(Game(game));
        Say(list, player.label + "   /   " + Called(game), 22);
        var choose = new WrapPanel();
        choose.Margin = new Thickness(0,14,0,8);
        foreach (var g in Everything)
            Act(choose, g.name, () => Give(player, g.id)).IsEnabled = g.id != game;
        list.Children.Add(choose);
        var current = directory.players.FirstOrDefault(r => r.person == player.person && r.game == game);
        if (current != null)
        {
            Say(list,"Already owned on this PC   ·   " + Editions(game,current.officialMask,current.testMask),15,true,8);
            if (current.officialLimit != Possible(game,false) || current.testLimit != Possible(game,true))
                Word(list, "This PC has restrictions. Review limits", () => Limits(current));
        }
        bool canOfficial = current == null || (current.officialLimit != 0 && current.officialMask != Possible(game,false));
        bool canTest = current == null || (current.testLimit != 0 && current.testMask != Possible(game,true));
        if (!canOfficial && !canTest)
        {
            Say(list, "No additional editions are available for this game. Select another game above.", 15, true, 12);
            Word(list, "Back to player", () => PlayerAccess(player));
            return;
        }
        var options = Permissions(list);
        Func<int> o = () => 0, t = () => 0;
        if (canOfficial) o = EditionChoice(options,game,false,0);
        if (canTest) t = EditionChoice(options,game,true,0);
        Say(list, "Give a free copy directly to this PC. Existing restrictions still apply.",15,true,8);
        var info = Say(list, "", 15, true);
        Big(list, "Give access", () =>
        {
            if ((o() | t()) == 0) { info.Text = "Choose an edition to give."; return; }
            SaveRights(new {action="give", player.person, game, player.label, official=o()!=0, test=t()!=0,
                officialMask=o(),testMask=t()}, new GameAccess.Pass { game=game, label=player.label }, info);
        });
        Word(list, "Cancel", () => EditKey(player,true));
    }

    void ConfirmAccess(GameAccess.Pass p, bool block)
    {
        bool pending = p.fingerprint != null;
        var list = Open(block ? "Block access" : pending ? "Discard key" : "Revoke key", 610);
        Say(list, p.label + "   /   " + Called(p.game), 21);
        Say(list, block ? "Block this PC from launching any mode in this game? Purchases and saves stay intact." :
            pending ? "Discard this local key? If activation was interrupted, also check the online list." :
            "Remove this grant? Other keys, purchases and saves stay intact.", 16,true,12);
        var info = Say(list,"",15,true);
        Big(list, "Confirm", () =>
        {
            if (pending)
            {
                try { File.Delete(PendingPath(p)); drafts.Remove(p); Dashboard(); }
                catch (Exception) { info.Text = "Could not discard the key. Check the home folder."; }
            }
            else if (block) SaveRights(new {action="limit",p.game,p.person,p.label,officialLimit=0,testLimit=0},p,info);
            else SaveRights(new {action="remove",p.game,p.id},p,info);
        });
        Word(list,"Cancel",() => EditKey(p,block));
    }

    async void SaveRights(object request, GameAccess.Pass p, TextBlock info)
    {
        if (owner == null || directory == null) { info.Text = "Reconnect the library and try again."; return; }
        var list = Find<StackPanel>("PageList");
        list.IsEnabled = false;
        try
        {
            var result = await GameAccess.Ask(request,owner);
            if (result.registered && p.fingerprint != null)
            {
                File.Delete(PendingPath(p)); drafts.Remove(p);
            }
            if (!string.IsNullOrEmpty(result.code)) KeyReady(p,result.code,false);
            else if (list.Children.Contains(info))
            {
                OwnerAccess(p.game, section, true, "Change saved for " + p.label + ".");
            }
        }
        catch (Exception) { info.Text = "Change unconfirmed. Refresh the list before trying again."; }
        finally { list.IsEnabled = true; }
    }

    void KeyReady(GameAccess.Pass p,string code,bool pending)
    {
        var list = Open(pending ? "Pending key created" : "Key created",680);
        Say(list,p.label + "   /   " + Called(p.game),21);
        Say(list,Editions(p.game,p.officialMask,p.testMask),15,true,8);
        Say(list,pending ? "Copy it now. Activate it under Keys before you send it." :
            "Copy it now. Your player can use Settings → Redeem a code.",16,false,22);
        var field = Field(list,code,48,"One-time key"); field.IsReadOnly=true;
        var info = Say(list,"This key will only be displayed once.",14,true,10);
        Big(list,"Copy key", () =>
        {
            try { Clipboard.SetText(code); info.Text="Copied. Keep this key private."; }
            catch (System.Runtime.InteropServices.ExternalException) { field.Focus(); field.SelectAll(); info.Text="Press Ctrl+C to copy."; }
        });
        Word(list,"Done", () => OwnerAccess(p.game,"Keys"));
    }
}
