using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;

sealed partial class Launcher
{
    readonly HashSet<string> forSale = new HashSet<string>();
    readonly HashSet<string> paidGames = new HashSet<string>();
    long libraryRequest;
    static bool IsLibraryCode(string code) { return code.Trim().StartsWith(Brand.Code + "-", StringComparison.OrdinalIgnoreCase); }
    bool unavailable, sandbox;
    bool AtHome(Library.Entry game)
    {
        return owner != null && !string.IsNullOrEmpty(owner.key) && !game.Granted
            && game.files.StartsWith("{home}/", StringComparison.Ordinal);
    }

    // Use the public catalog for cover art and descriptions only. Old caches never confer permission.
    async Task<bool> RefreshLibrary(Library fresh)
    {
        if (!Brand.Locked) { Take(fresh, owner == null ? null : tests); return true; }
        long request = ++libraryRequest;
        GameAccess.Reply answer = null;
        try { answer = await GameAccess.Ask(new { action = "catalog" }, owner); }
        catch (Exception) { }
        if (request != libraryRequest) return false;
        unavailable = answer == null || answer.games == null || answer.tests == null;
        sandbox = !unavailable && answer.sandbox;
        forSale.Clear();
        paidGames.Clear();
        Library previews = owner == null ? null : tests;
        if (!unavailable)
        {
            foreach (string game in answer.paid ?? new List<string>()) paidGames.Add(game);
            foreach (string game in answer.buy ?? new List<string>()) forSale.Add(game);
            foreach (Library.Entry offer in answer.games)
            {
                var index = fresh.games.FindIndex(g => g.id == offer.id);
                if (index < 0) continue;
                offer.Granted = true;
                offer.server = fresh.games[index].server;
                fresh.games[index] = offer;
            }
            if (owner == null && answer.tests.Count > 0)
            {
                previews = new Library { format = 1 };
                foreach (Library.Entry test in answer.tests)
                {
                    if (!fresh.games.Any(g => g.id == test.id)) continue;
                    test.Tests = test.Preview = test.Granted = true;
                    test.server = null;
                    test.before = "";
                    test.saves = "";
                    previews.games.Add(test);
                }
            }
        }
        Take(fresh, previews);
        return !unavailable;
    }

    async Task<bool> Permit(Library.Entry offer)
    {
        if (AtHome(offer)) return true;
        if (!Brand.Locked) return owner != null || !Access.Refused(Mine, offer.id);
        try { if (await GameAccess.CanPlay(offer, owner)) return true; }
        catch (Exception) { }
        await RefreshLibrary(Library.Last(Words("index")));
        return false;
    }

    async Task<string> Redeem(string code)
    {
        if (code.Trim().StartsWith(Brand.Code + "-move-", StringComparison.OrdinalIgnoreCase))
            return "Select your game, then Game access and Restore a purchase.";
        try
        {
            await GameAccess.Ask(new { action = "redeem", code = code.Trim() }, null);
            return await RefreshLibrary(Library.Last(Words("index"))) ? "" : "Code accepted. Reconnect to load your games.";
        }
        catch (Exception) { return "Check your connection and code. Each code works on one PC and expires after seven days if unused."; }
    }

    void Recovery(Library.Entry game, bool backup)
    {
        var list = Open(backup ? "Save a recovery code" : "Restore a purchase");
        Say(list, game.name + " Official", 20);
        Say(list, backup ? "Keep this code somewhere safe outside this PC. Anyone with it can move your purchase. Making a new code cancels your old one." :
            "Move this purchase here from your old PC. The old PC loses this purchase. Saves, Test and multiplayer invitations stay where they are. Make a fresh code after the move.", 15, true, 8);
        var field = Field(list, "", 48, "Purchase recovery code");
        field.IsReadOnly = backup;
        var info = Say(list, "", 15, true, 10);
        Button go = null;
        go = Big(list, backup ? "Make a new code" : "Move Official to this PC", async () =>
        {
            go.IsEnabled = false;
            try
            {
                var reply = await GameAccess.Ask(new { action = backup ? "backup" : "restore", game = game.id, code = field.Text.Trim() }, null);
                if (backup)
                {
                    field.Text = reply.code;
                    info.Text = "Copy this code now. It appears only once.";
                }
                else
                {
                    field.Clear();
                    info.Text = await RefreshLibrary(Library.Last(Words("index"))) ? "Purchase moved. Close this page to play." : "Purchase moved. Reconnect to refresh your games.";
                }
            }
            catch (Exception)
            {
                info.Text = "Couldn't confirm this change. Check access before trying again.";
                go.IsEnabled = true;
            }
        });
    }

    int checkoutAttempt;
    async Task WatchPayment(string game, TextBlock info)
    {
        int attempt = ++checkoutAttempt;
        for (int retry = 0; retry < 40; ++retry)
        {
            await Task.Delay(retry < 6 ? 5000 : 15000);
            if (attempt != checkoutAttempt || !window.IsVisible || owner != null || paidGames.Contains(game)) return;
            try
            {
                var reply = await GameAccess.Ask(new { action = "check", game }, null);
                if (!reply.play || attempt != checkoutAttempt) continue;
                if (await RefreshLibrary(Library.Last(Words("index"))) && paidGames.Contains(game))
                {
                    if (page == "Game access" && now.Entry.id == game && Find<StackPanel>("PageList").Children.Contains(info))
                        Shut();
                    return;
                }
            }
            catch (Exception) { } // A lost connection can be checked again without starting a new purchase.
        }
        if (attempt == checkoutAttempt) info.Text = "Still waiting for confirmation. Choose Check access before trying to pay again.";
    }

    void Unlock()
    {
        var game = now.Entry;
        if (!Brand.Locked)
        {
            var closed = Open("Not open for you");
            Say(closed, game.name + " isn't open for you just now. Ask whoever invited you. Your saves stay here.", 17);
            Big(closed, "I have a code", Code);
            return;
        }
        var list = Open("Game access");
        Say(list, game.name, 20);
        Say(list, "Official is a one-time purchase for this game on this PC. A free copy or Test access takes an invitation. Multiplayer invitations are separate.", 15, true, 8);
        var info = Say(list, unavailable ? "The library isn't answering. Try again shortly." : "", 14, true, 10);
        if (owner == null)
        {
            bool paid = paidGames.Contains(game.id);
            Word(list, paid ? "Save a recovery code" : "Restore a purchase", () => Recovery(game, paid));
        }
        if (forSale.Contains(game.id) && !library.games.Any(g => g.id == game.id && g.Granted))
            Big(list, sandbox ? "Test checkout (no charge)" : "Buy Official  ·  " + Cost(game), async () =>
            {
                bool opened = false;
                list.IsEnabled = false;
                try
                {
                    var reply = await GameAccess.Ask(new { action = "buy", game = game.id }, null);
                    Uri url;
                    if (Uri.TryCreate(reply.url, UriKind.Absolute, out url) && url.Scheme == "https" &&
                        url.Host == "checkout.stripe.com" && url.IsDefaultPort && url.UserInfo == "")
                    {
                        Process.Start(new ProcessStartInfo(url.AbsoluteUri) { UseShellExecute = true });
                        info.Text = "Finish in your browser. The launcher will check for your payment automatically.";
                        opened = true;
                    }
                    else info.Text = "Choose Check access to refresh your purchase.";
                }
                catch (Exception) { info.Text = "Checkout is unavailable. Check access before trying again."; }
                finally { list.IsEnabled = true; }
                if (opened) await WatchPayment(game.id, info);
            });
        Word(list, "Check access", async () =>
        {
            list.IsEnabled = false;
            try
            {
                if (forSale.Contains(game.id)) await GameAccess.Ask(new { action = "check", game = game.id }, null);
                bool ok = await RefreshLibrary(Library.Last(Words("index")));
                if (page == "Game access" && list.Children.Contains(info))
                {
                    if (ok && !Out(now)) Shut();
                    else if (ok && forSale.Contains(game.id))
                    {
                        Unlock();
                        Say(list, "If you paid, give it a moment and check again. There is no need to pay twice.", 14, true, 10);
                    }
                    else info.Text = ok ? "No available version for this PC yet." : "The library did not answer. Try again shortly.";
                }
            }
            catch (Exception) { info.Text = "Couldn't check the payment. Try again shortly."; }
            finally { list.IsEnabled = true; }
        });
        Say(list, "Invitation code", 15, false, 16);
        var field = Field(list, "", 48, "Game invitation code");
        Big(list, "Redeem code", async () =>
        {
            list.IsEnabled = false;
            string result = await Redeem(field.Text);
            list.IsEnabled = true;
            if (page != "Game access" || !list.Children.Contains(info)) return;
            if (result == "") Shut(); else info.Text = result;
        });
    }

    static CheckBox Permission(StackPanel list, string label, bool value)
    {
        var box = new CheckBox { Content = label, IsChecked = value, Margin = new Thickness(0, 8, 0, 2) };
        list.Children.Add(box);
        return box;
    }

    async void Grants(string game, object action)
    {
        if (owner == null) return;
        var list = Open("Game invitations", 610);
        Say(list, Called(game), 20);
        Say(list, "Grant either version or both. Removing a free invitation leaves purchases and saves alone. Server access is separate.", 15, true, 6);
        var info = Say(list, "Checking invitations…", 14, true, 10);
        GameAccess.Reply reply;
        try { reply = await GameAccess.Ask(action, owner); }
        catch (Exception) { info.Text = "Could not confirm this change. Refresh the list before trying again."; return; }
        if (page != "Game invitations" || !list.Children.Contains(info)) return;
        info.Text = "Codes work once and expire after seven days. Make a separate one for another PC.";
        if (!string.IsNullOrEmpty(reply.code))
        {
            Say(list, "Copy this code now. It appears only once.", 15, false, 14);
            Field(list, reply.code, 48, "New invitation").IsReadOnly = true;
        }
        Say(list, "New invitation", 17, false, 18);
        var label = Field(list, "", 60, "Name for your list");
        var official = Permission(list, "Official at no charge", false);
        var test = Permission(list, "Test builds", false);
        Big(list, "Create code", () =>
        {
            if (label.Text.Trim() == "" || (official.IsChecked != true && test.IsChecked != true))
            { info.Text = "Enter a name and choose at least one version."; return; }
            Grants(game, new { action = "issue", game, label = label.Text.Trim(), official = official.IsChecked == true, test = test.IsChecked == true });
        });
        foreach (var pass in reply.people)
        {
            var person = pass;
            Say(list, person.label + "   ·   " + person.status, 17, false, 24);
            var free = Permission(list, "Free Official", person.official);
            var preview = Permission(list, "Test", person.test);
            Word(list, "Save access", () => Grants(game, new { action = "change", game, person.id, official = free.IsChecked == true, test = preview.IsChecked == true }));
            Word(list, "Remove invitation", () =>
            {
                var confirm = Open("Remove invitation");
                Say(confirm, "Remove free access to " + Called(game) + " for " + person.label + "? This ends future launcher access. Existing files stay on their PC.");
                Big(confirm, "Remove", () => Grants(game, new { action = "remove", game, person.id }));
                Word(confirm, "Cancel", () => Grants(game, new { action = "list", game }));
            });
        }
    }
}
