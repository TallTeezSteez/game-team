using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Shapes;

/// How the whole launcher looks. Everybody gets it with the list of games, and the owner changes it on a page of their own.
sealed partial class Launcher
{
    Library.Style worn = new Library.Style();
    Library.Style draft;       // while the owner tries something. Nobody else sees it, and closing the page puts everything back
    BitmapImage chosen;        // the picture they just picked, as it will be sent
    const string Yours = "Make it yours";

    Library.Style Wished { get { return tests != null && owner != null ? tests.look : library.look; } }

    static Library.Entry Scene(Library.Style look) { return new Library.Entry { id = "look", picture = look == null ? "" : look.background ?? "" }; }

    /// What lies behind everything: the game's own picture, or the owner's.
    BitmapImage Wall(Library.Entry game)
    {
        BitmapImage own = game == null ? null : Picture(game, 0);
        if (own != null && worn.behind != "all") return own;
        if (draft != null && chosen != null) return chosen;
        try { return Picture(Scene(worn), 0) ?? own; }
        catch (Exception) { return own; } // no picture after all
    }

    void Wear(Library.Style look)
    {
        worn = draft ?? look;
        Find<TextBlock>("Word").Text = string.IsNullOrWhiteSpace(worn.title) ? Brand.Word : worn.title;
        Find<TextBlock>("MessageText").Text = worn.message ?? "";
        Find<UIElement>("Message").Visibility = string.IsNullOrWhiteSpace(worn.message) ? Visibility.Collapsed : Visibility.Visible;
        var list = Find<StackPanel>("Links");
        list.Children.Clear();
        foreach (Library.Link one in worn.Safe)
        {
            string url = one.url;
            var made = new Button { Content = new TextBlock { Text = one.name, MaxWidth = 170, TextTrimming = TextTrimming.CharacterEllipsis }, HorizontalAlignment = HorizontalAlignment.Left, ToolTip = "Opens " + new Uri(url).Host + " in your browser" };
            made.Click += (s, e) => { try { Process.Start(url); } catch (Exception) { } };
            list.Children.Add(made);
        }
    }

    void Repaint()
    {
        Wear(Wished);
        Library.Entry game = now == null ? null : now.Entry;
        Tint(game);
        Find<Image>("Picture").Source = Wall(game);
    }

    /// Whatever wasn't saved is gone again.
    void Undress()
    {
        if (draft == null) return;
        draft = null;
        chosen = null;
        Repaint();
    }

    static readonly string[] Paints = { "#5B8DEF", "#6FB7A8", "#8DB85A", "#D9A441", "#E07A5F", "#D97BA6", "#A77BE0", "#C9B27C" };

    internal void Dressing(string said = "")
    {
        StackPanel list = Open(Yours, 560);
        Find<Shape>("PageOut").Fill = new SolidColorBrush(Color.FromArgb(1, 0, 0, 0)); // so the owner sees what they do
        Library.Style kept = Wished;
        draft = Library.Json.Deserialize<Library.Style>(Library.Json.Serialize(kept));
        draft.links = draft.Safe.ToList();
        chosen = null;
        string file = null; // null: the picture stays. Empty: none
        Say(list, "Try things: the launcher behind this page changes as you go. Nobody else sees it until you give it to everybody.", 15, true);

        Say(list, "Background picture", 19, false, 24);
        TextBlock which = Say(list, "", 13, true, 2);
        var row = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 10, 0, 0) };
        list.Children.Add(row);
        RadioButton empty = Either(list, "Only where a game has no picture of its own", draft.behind != "all"), all = Either(list, "Behind every game", draft.behind == "all");
        Action told = () => which.Text = file == "" || (file == null && string.IsNullOrEmpty(draft.background)) ? "None yet. A wide one works best, like 1920 by 1080." : "You have one.";
        Small(row, "Choose a picture", () =>
        {
            var ask = new Microsoft.Win32.OpenFileDialog { Title = "The launcher's background", Filter = "Pictures|*.jpg;*.jpeg;*.png;*.bmp;*.webp;*.tif;*.tiff" };
            if (ask.ShowDialog(window) != true) return;
            try { file = Fit(ask.FileName, out chosen); told(); }
            catch (Exception) { which.Text = "Windows can't open that picture. Save it as a JPG or PNG first."; return; }
            Repaint();
        });
        Small(row, "No picture", () => { file = ""; chosen = null; draft.background = ""; told(); Repaint(); });
        told();
        empty.Checked += (s, e) => { draft.behind = "empty"; Repaint(); };
        all.Checked += (s, e) => { draft.behind = "all"; Repaint(); };

        Say(list, "Color", 19, false, 28);
        var paints = new WrapPanel { Margin = new Thickness(-6, 8, 0, 4) };
        list.Children.Add(paints);
        TextBox color = Field(list, draft.accent, 7, "Color, like #5B8DEF");
        color.Width = 130;
        color.HorizontalAlignment = HorizontalAlignment.Left;
        color.TextChanged += (s, e) => { draft.accent = color.Text.Trim(); Repaint(); };
        foreach (string one in Paints)
        {
            string paint = one;
            var dot = new Button { Padding = new Thickness(6), Content = new Ellipse { Width = 28, Height = 28, Fill = Lamp(paint) } };
            System.Windows.Automation.AutomationProperties.SetName(dot, "Color " + paint);
            dot.Click += (s, e) => color.Text = paint;
            paints.Children.Add(dot);
        }
        var same = new CheckBox { Content = "The same color in every game", IsChecked = draft.one, Margin = new Thickness(0, 14, 0, 0) };
        same.Click += (s, e) => { draft.one = same.IsChecked == true; Repaint(); };
        list.Children.Add(same);

        Say(list, "Name at the top left", 15, false, 28);
        TextBox title = Field(list, draft.title, 14, "Name at the top left");
        title.TextChanged += (s, e) => { draft.title = title.Text.Trim(); Repaint(); };
        Say(list, "A line everybody sees, like \"Playtest on Saturday at 7\"", 15, false, 18);
        TextBox line = Field(list, draft.message, 120, "A line everybody sees");
        line.TextChanged += (s, e) => { draft.message = line.Text.Trim(); Repaint(); };

        Say(list, "Your own buttons", 19, false, 28);
        Say(list, "They open a website, like your Discord. Up to four.", 13, true, 2);
        var names = new List<TextBox>();
        var sites = new List<TextBox>();
        Action linked = () =>
        {
            draft.links = names.Select((one, at) => new Library.Link { name = one.Text.Trim(), url = Web(sites[at].Text) }).Where(one => one.name != "" || one.url != "").ToList();
            Repaint();
        };
        for (int at = 0; at < 4; ++at)
        {
            var both = new Grid { Margin = new Thickness(0, 4, 0, 0) };
            both.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(160) });
            both.ColumnDefinitions.Add(new ColumnDefinition());
            var left = new StackPanel { Margin = new Thickness(0, 0, 10, 0) };
            var right = new StackPanel();
            Grid.SetColumn(right, 1);
            both.Children.Add(left);
            both.Children.Add(right);
            Library.Link one = at < draft.links.Count ? draft.links[at] : new Library.Link();
            names.Add(Field(left, one.name, 20, "Name of button " + (at + 1)));
            sites.Add(Field(right, one.url, 300, "Website of button " + (at + 1)));
            list.Children.Add(both);
        }
        foreach (TextBox one in names.Concat(sites)) one.TextChanged += (s, e) => linked();

        TextBlock state = null;
        Button save = null, give = null;
        bool sure = false;
        Func<bool, Task> send = async everybody =>
        {
            string wrong = draft.accent != "" && !draft.Colored ? "The color looks like #5B8DEF." : draft.links.Any(one => one.name == "" || one.url.Length < 12) ? "Each button needs a name and a website." : "";
            if (wrong != "") { state.Text = wrong; return; }
            save.IsEnabled = give.IsEnabled = false;
            state.Text = "One moment";
            var words = new Dictionary<string, object> { { "behind", draft.behind }, { "accent", draft.accent }, { "one", draft.one }, { "title", draft.title }, { "message", draft.message }, { "links", draft.links.Select(one => new Dictionary<string, string> { { "name", one.name }, { "url", one.url } }).ToArray() } };
            if (file != null) words["background"] = file == "" ? "none" : file;
            string trouble = await Task.Run(() => Tool.Look(Library.Json.Serialize(words), everybody));
            if (trouble == "")
            {
                try { tests = await Task.Run(() => Library.AskTests()) ?? tests; await Fetch(tests); } catch (Exception) { } // it comes by itself in a moment
                if (everybody) library.look = Wished;
                if (page != Yours) { Repaint(); return; }
                Dressing(everybody ? "Everybody gets it within ten minutes, by itself." : "Saved on your own PCs.");
                return;
            }
            save.IsEnabled = give.IsEnabled = true;
            state.Text = trouble;
        };
        save = Big(list, "Save for me", async () => await send(false));
        state = Say(list, said, 14, true, 8);
        give = Word(list, "Give it to everybody", async () =>
        {
            if (!sure) { sure = true; give.Content = "Yes, everybody who has my launcher"; state.Text = "They all see this look, the line and the buttons. Sure?"; return; }
            await send(true);
        });
        if (said == "" && library.look.Same != kept.Same) state.Text = "You have a look that the others don't have yet.";
        if (said != "") Find<ScrollViewer>("PageScroll").ScrollToEnd();

        if (Brand.Download != "")
        {
            Say(list, "Your download link", 19, false, 28);
            Say(list, "It never changes and always brings the newest launcher.", 13, true, 2);
            Field(list, Brand.Download, 300, "Your download link").IsReadOnly = true;
            var copy = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 10, 0, 0) };
            list.Children.Add(copy);
            Small(copy, "Copy the link", () => { try { Clipboard.SetText(Brand.Download); } catch (Exception) { } });
        }
        Say(list, "The icon and the program's own name", 19, false, 28);
        Say(list, "Those are built into the program. Tell your AI: \"Give my launcher a new icon and bring it out.\" Everybody's launcher then updates itself.", 15, true, 4);
    }

    RadioButton Either(StackPanel to, string words, bool on)
    {
        var made = new RadioButton { Style = (Style)window.Resources["Either"], Content = new TextBlock { Text = words, FontSize = 15 }, IsChecked = on, GroupName = "behind", Margin = new Thickness(0, 10, 0, 0) };
        to.Children.Add(made);
        return made;
    }

    void Small(StackPanel to, string words, Action press)
    {
        var made = new Button { Style = (Style)window.Resources["Act"], Content = words, Margin = new Thickness(0, 0, 10, 0) };
        made.Click += (s, e) => press();
        to.Children.Add(made);
    }

    static string Web(string typed)
    {
        typed = typed.Trim();
        return typed == "" || typed.StartsWith("https://") ? typed : "https://" + (typed.StartsWith("http://") ? typed.Substring(7) : typed);
    }

    /// Any picture Windows can read, made into a JPG that isn't bigger than a screen needs. Nothing else from the file goes along, like where a photo was taken.
    static string Fit(string from, out BitmapImage made)
    {
        BitmapSource picture;
        using (var stream = File.OpenRead(from)) picture = BitmapFrame.Create(stream, BitmapCreateOptions.PreservePixelFormat, BitmapCacheOption.OnLoad);
        double share = Math.Min(1, Math.Max(1920.0 / picture.PixelWidth, 1080.0 / picture.PixelHeight));
        if (share < 1) picture = new TransformedBitmap(picture, new ScaleTransform(share, share));
        var jpg = new JpegBitmapEncoder { QualityLevel = 88 };
        jpg.Frames.Add(BitmapFrame.Create(new FormatConvertedBitmap(picture, PixelFormats.Bgr24, null, 0), null, null, null));
        string to = System.IO.Path.Combine(System.IO.Path.GetTempPath(), Brand.Word + "-background.jpg");
        using (var stream = File.Create(to)) jpg.Save(stream);
        made = new BitmapImage();
        made.BeginInit();
        made.CacheOption = BitmapCacheOption.OnLoad;
        made.StreamSource = new MemoryStream(File.ReadAllBytes(to));
        made.EndInit();
        return to;
    }
}

/// The owner's own command, launcher.py. Setup wrote down where it lies. One place that checks and writes, whether the owner presses a button or their AI types.
static class Tool
{
    sealed class Note { public string tool = "", python = ""; }
    static Note Told()
    {
        try
        {
            string file = Environment.GetEnvironmentVariable("LAUNCHER_NOTE") ?? System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".game-launcher");
            Note note = Library.Json.Deserialize<Note>(File.ReadAllText(file));
            return note != null && File.Exists(note.tool) ? note : null;
        }
        catch (Exception) { return null; }
    }
    internal static bool Here { get { return Told() != null; } }

    /// Empty: it worked. Otherwise what was wrong, in plain words.
    internal static string Look(string json, bool everybody)
    {
        Note note = Told();
        if (note == null) return "This PC doesn't have your launcher's tools. Do it on the PC you build on.";
        string file = System.IO.Path.GetTempFileName();
        try
        {
            File.WriteAllText(file, json, new UTF8Encoding(false));
            var how = new ProcessStartInfo(File.Exists(note.python) ? note.python : "py", "\"" + note.tool + "\" look --from \"" + file + "\"" + (everybody ? " --everybody" : "")) { UseShellExecute = false, CreateNoWindow = true, RedirectStandardError = true, RedirectStandardOutput = true, StandardErrorEncoding = Encoding.UTF8 };
            how.EnvironmentVariables["PYTHONUTF8"] = "1";
            using (Process run = Process.Start(how))
            {
                Task<string> rest = run.StandardOutput.ReadToEndAsync();
                string wrong = run.StandardError.ReadToEnd();
                run.WaitForExit();
                rest.Wait();
                return run.ExitCode == 0 ? "" : wrong.Trim() == "" ? "It didn't work. Try again in a minute." : wrong.Trim().Split('\n').Last().Trim();
            }
        }
        catch (System.ComponentModel.Win32Exception) { return "Python isn't on this PC any more. Ask your AI to install it."; }
        finally { File.Delete(file); }
    }
}
