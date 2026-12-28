using System;
using System.Collections.Generic;
using System.IO;
using System.Windows;
using System.Windows.Documents;
using System.Windows.Media;
using System.Windows.Media.Imaging;

/// Draws the launcher into pictures without opening it, with made-up games in a folder of its own.
/// Look <folder for the pictures> tests/look-index.json tests/look-people.json tests/pictures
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
        Draw(shell, to, "4-ready"); shell.Choose(); Draw(shell, to, "4-saves");
        shell.Story(); Draw(shell, to, "5-story"); shell.News(); Draw(shell, to, "5-whats-new");
        shell.Private(); Draw(shell, to, "6-play-together"); shell.Private("ABC-NEA-8AY-UMC-25Z-VDU-CN6", true); Draw(shell, to, "6-other-game");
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
        shell.Take(made, tests); shell.Pick(shell.shelves[2]); Draw(shell, to, "9-new-game"); shell.Pick(shell.shelves[0]); Draw(shell, to, "9-test");
        shell.people = Person.Read(File.ReadAllText(words[2])); shell.rules = Rules.Read(File.ReadAllText(words[2]));
        shell.Manage("", DateTime.UtcNow); Draw(shell, to, "a-everybody"); shell.Manage("river-town", DateTime.UtcNow); Draw(shell, to, "a-game");
        shell.Given("Player Three", "maple-river-otter-candle-fern-4821", false); Draw(shell, to, "a-code");
        shell.Shut(); shell.Pick(shell.shelves[2]);
        shell.Dressing(); Draw(shell, to, "b-make-it-yours"); Down(shell, 560); Draw(shell, to, "b-make-it-yours-2"); Down(shell, 9999); Draw(shell, to, "b-make-it-yours-3"); shell.Shut();
        for (int at = 4; at < 12; ++at) tests.games.Add(new Library.Entry { id = "game-" + at, name = "Game " + at, line = "One of many.", accent = "#6C9BD9", build = "20260321-090000-0123abc", files = "{home}/x", exe = "x/x.exe", Tests = true });
        shell.Take(made, tests); Draw(shell, to, "c-many-games");
        Console.WriteLine("Drawn: " + Directory.GetFiles(to, "*.png").Length);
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
