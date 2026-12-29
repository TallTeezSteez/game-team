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
    readonly Dictionary<string, Library.Cost> prices = new Dictionary<string, Library.Cost>(); // as the server that sells them says it
    long libraryRequest;
    static bool IsLibraryCode(string code) { return code.Trim().StartsWith(Brand.Code + "-", StringComparison.OrdinalIgnoreCase); }
    bool unavailable, sandbox;
    GameAccess.Shop itch = new GameAccess.Shop(); // empty as long as no game is sold on itch.io
    bool OnItch(Library.Entry game) { return owner == null && itch.pages.ContainsKey(game.id); }

    string ItchSays(Library.Entry game)
    {
        if (library.games.Any(one => one.id == game.id && one.Granted)) return itch.status == "linked" ? "This PC is signed in with itch.io, and the game is yours." : "This PC may play the game already.";
        switch (itch.status)
        {
            case "linked": return "Your itch.io account doesn't have this game, or the owner limited your access.";
            case "denied": return "Sign in with itch.io again, so this PC can be checked.";
            case "unavailable": return "itch.io didn't answer just now. Choose Check access in a moment.";
            default: return itch.buy.Contains(game.id) ? "Official is sold on itch.io for " + Cost(game) + ". Bought it already? Sign in to install it." : "Do you own it on itch.io? Sign in to install it.";
        }
    }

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
#if LAUNCHER_INVITE
        string kept = null;
#else
        string kept = owner == null ? Itch.Load() : null;
#endif
        try { answer = await (kept == null ? GameAccess.Ask(new { action = "catalog" }, owner) : GameAccess.Ask(new { action = "catalog", itchToken = kept }, null)); }
        catch (Exception) { }
        if (request != libraryRequest) return false;
        return ApplyCatalog(fresh, answer);
    }

    internal bool ApplyCatalog(Library fresh, GameAccess.Reply answer)
    {
        unavailable = answer == null || answer.games == null || answer.tests == null;
        sandbox = !unavailable && answer.sandbox;
        forSale.Clear();
        paidGames.Clear();
        prices.Clear();
        itch = new GameAccess.Shop();
        Library previews = owner == null ? null : tests;
        if (!unavailable)
        {
            foreach (string game in answer.paid ?? new List<string>()) paidGames.Add(game);
            foreach (var one in answer.prices ?? new Dictionary<string, Library.Cost>()) prices[one.Key] = one.Value;
            foreach (string game in answer.buy ?? new List<string>()) forSale.Add(game);
#if !LAUNCHER_INVITE
            if (answer.itch != null && !string.IsNullOrEmpty(answer.itch.client) && answer.itch.pages != null)
            {
                itch = answer.itch;
                itch.buy = itch.buy ?? new List<string>();
                foreach (string game in itch.pages.Where(one => !Itch.Page(one.Value)).Select(one => one.Key).ToList()) itch.pages.Remove(game);
            }
#endif
            Library invited = GameAccess.Merge(fresh, answer);
            if (owner == null) previews = invited;
        }
        AddHomeOfficial(fresh);
        library = fresh;
        forSale.RemoveWhere(game => Price(game) == null || Price(game).amount == 0); // nothing is for sale at a price nobody knows
        Take(fresh, previews);
        return !unavailable;
    }

    // Keep the owner's original release available while the player library is still empty.
    // Only use metadata read directly from the trusted owner folder. A protected offer wins.
    void AddHomeOfficial(Library fresh)
    {
#if LAUNCHER_OWNER
        if (owner == null || owner.originals == null) return;
        foreach (var original in owner.originals.games)
        {
            int index = fresh.games.FindIndex(g => g.id == original.id);
            if (index < 0 || fresh.games[index].Granted || !original.HomeOfficial) continue;
            // Keep the archived release paired with its trusted server and invite.
            fresh.games[index] = original;
        }
#endif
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
            return "This is a recovery code. Select your game, open Settings and Redeem a code, then choose Restore a purchase instead.";
        try
        {
            var receipt = await GameAccess.Ask(new { action = "redeem", code = code.Trim() }, null);
            if (!await RefreshLibrary(Library.Last(Words("index")))) return "Code accepted. Reconnect to load your games.";
            var unlocked = shelves.FirstOrDefault(s => s.Entry.id == receipt.game);
            if (unlocked != null)
            {
                Pick(unlocked);
                if (receipt.test && !receipt.official && !now.Tests && now.Other != null) Switch(true);
                if (receipt.official && !receipt.test && now.Tests && now.Other != null) Switch(false);
            }
            if (unlocked == null || !new[] { unlocked, unlocked.Other }.Any(s => s != null &&
                s.Entry.Granted && (s.Tests ? receipt.test : receipt.official)))
                return "Code accepted for " + Called(receipt.game) + " (" +
                    (receipt.official && receipt.test ? "Official and Test" : receipt.test ? "Test" : "Official") +
                    "). No download is available for this PC yet.";
            return "";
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

#if !LAUNCHER_INVITE
    bool signingIn;
    async Task SignInItch(Library.Entry game, StackPanel list, TextBlock info, bool move)
    {
        if (signingIn) { info.Text = "Finish in the browser window that is open already."; return; }
        signingIn = true;
        list.IsEnabled = false;
        info.Text = "Say yes in your browser, then come back here.";
        Func<bool> here = () => page == "Game access" && list.Children.Contains(info);
        try
        {
            var found = await Itch.SignIn(itch.client, move, Itch.Browse, ask => GameAccess.Ask(ask, null));
            if (found.status == "linked")
            {
                Itch.Save(found.token);
                bool ok = await RefreshLibrary(Library.Last(Words("index")));
                if (!here()) return;
                if (!ok) info.Text = "You are signed in. Choose Check access when the library answers again.";
                else if (now.Entry.id == game.id && library.games.Any(one => one.id == game.id && one.Granted)) { if (now.Tests && now.Other != null) Switch(false); Shut(); }
                else Unlock();
                return;
            }
            if (!here()) return;
            if (found.status == "different" && !OnThisPc()) { itch.linked = true; Word(list, "Disconnect itch.io from this PC", () => LeaveItch(list, info)); }
            if (found.status == "move") Big(list, "Sign in again and move it here", async () => await SignInItch(game, list, info, true));
            info.Text = found.status == "move" ? "This itch.io account is in use on another PC. You can move your games here, then they don't start there any more. Saves, Test and server invitations stay on the other PC." :
                found.status == "missing" ? "This itch.io account doesn't have the game. Claim it there with the same account, then sign in again." :
                found.status == "different" ? "This PC is signed in with another itch.io account. Disconnect that one first." :
                found.status == "cancelled" ? "You said no on itch.io. Nothing was changed." :
                found.status == "denied" ? "itch.io didn't accept that sign-in. Try again." : "itch.io didn't answer. Try again in a moment.";
        }
        catch (TimeoutException) { info.Text = "Nothing came back from the browser. Try again."; }
        catch (Exception) { info.Text = "Couldn't sign in with itch.io. Check your connection and try again."; }
        finally { signingIn = false; list.IsEnabled = true; }
    }

    /// The server may know a sign-in whose answer never got here. Then this PC has to be able to let go of it too.
    bool OnThisPc() { return Itch.Load() != null || itch.linked; }

    void ItchPart(Library.Entry game, StackPanel list, TextBlock info)
    {
        bool known = Itch.Load() != null;
        if (itch.buy.Contains(game.id))
            Big(list, "Buy on itch.io  ·  " + Cost(game), () =>
            {
                try
                {
                    Itch.Browse(itch.pages[game.id]);
                    info.Text = known && itch.status == "linked" ? "Buy it with the same itch.io account, then choose Check access." : "Buy it and claim it on your itch.io account. Then come back and sign in.";
                }
                catch (Exception) { info.Text = "Couldn't open your browser."; }
            });
        if (!known || itch.status != "linked") Big(list, "Sign in with itch.io", async () => await SignInItch(game, list, info, false));
        if (OnThisPc()) Word(list, "Disconnect itch.io from this PC", () => LeaveItch(list, info));
    }

    /// It ends the access that came from itch.io, for all games. The games, saves and invitations on this PC stay.
    async void LeaveItch(StackPanel list, TextBlock info)
    {
        string at = page;
        list.IsEnabled = false;
        try
        {
            await GameAccess.Ask(new { action = "itch-logout" }, null);
            Itch.Save(null);
            await RefreshLibrary(Library.Last(Words("index")));
            if (page == at && list.Children.Contains(info)) { if (at == "Game access") Unlock(); else info.Text = "Disconnected. Your saves are still here."; }
        }
        catch (Exception) { info.Text = "Couldn't disconnect. Try again when the library answers."; }
        finally { list.IsEnabled = true; }
    }
#endif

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

    internal void RedeemPage()
    {
        var list = Open("Redeem a code");
        Say(list, "Paste the game invitation you received. It unlocks the versions included by the owner on this PC.", 16, true);
        Say(list, "Game invitation", 16, false, 22);
        var field = Field(list, "", 48, "Game invitation");
        var info = Say(list, "Enter server invitations under Multiplayer.", 14, true, 8);
        var redeem = Big(list, "Redeem code", async () =>
        {
            if (!IsLibraryCode(field.Text)) { info.Text = "Enter a game code beginning with " + Brand.Code + "-."; return; }
            list.IsEnabled = false;
            string why = await Redeem(field.Text);
            list.IsEnabled = true;
            if (page != "Redeem a code" || !list.Children.Contains(info)) return;
            if (why != "") { info.Text = why; return; }
            Shut();
        });
        if (now != null) Word(list, "Restore a purchase instead", () => Recovery(now.Entry, false));
        Enter(redeem, field);
        field.Focus();
    }

    internal void Unlock()
    {
        var game = now.Entry;
        if (!Brand.Locked)
        {
            var closed = Open("Not open for you");
            Say(closed, game.name + " isn't open for you just now. Ask whoever invited you. Your saves stay here.", 17);
            Big(closed, "I have a code", Code);
            return;
        }
        if (owner != null) { OwnerAccess(game.id); return; }
        var list = Open("Game access");
        Say(list, game.name, 20);
#if LAUNCHER_INVITE
        Say(list, "Connect to the private library and enter your invitation. Downloads appear when the owner makes a version available.", 15, true, 8);
#else
        if (forSale.Contains(game.id))
            Say(list, "Official costs " + Cost(game) + " once for this game. A purchase unlocks Official only. Each game is sold separately." + (Brand.Refund == "" ? "" : " " + Brand.Refund), 15, true, 8);
        bool there = OnItch(game);
        if (there) Say(list, ItchSays(game) + (Brand.Refund == "" ? "" : " " + Brand.Refund), 15, true, 8);
        if (!there && !unavailable && !forSale.Contains(game.id) && !library.games.Any(g => g.id == game.id && g.Granted))
            Say(list, "This game is not on sale yet.", 15, false, 12);
#endif
        var info = Say(list, unavailable ? "Game downloads, purchases and code redemption are currently unavailable." : "", 14, true, 10);
#if LAUNCHER_INVITE
        if (unavailable) info.Text = "The private library is unavailable. Check your connection before redeeming a key.";
#else
        if (owner == null)
        {
            bool paid = paidGames.Contains(game.id);
            if (there) ItchPart(game, list, info);
            if (paid || !there) Word(list, paid ? "Save a recovery code" : "Restore a purchase", () => Recovery(game, paid));
        }
#endif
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
                    else if (ok && OnItch(game)) Unlock();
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

#if LAUNCHER_OWNER
    async void ConnectHome(TextBlock help)
    {
        string folder = Library.Share;
        if (string.IsNullOrEmpty(folder))
        {
            using (var picker = new System.Windows.Forms.FolderBrowserDialog {
                Description = "Select the folder your own PCs share. It is called " + Brand.Word + ".", ShowNewFolderButton = false })
            {
                if (picker.ShowDialog() != System.Windows.Forms.DialogResult.OK) return;
                folder = picker.SelectedPath;
            }
        }
        help.Text = "Checking the home folder…";
        try
        {
            var keys = await Task.Run(() =>
            {
                var dir = new System.IO.DirectoryInfo(folder);
                var found = Library.ReadOwner(folder);
                if (found == null || dir.Parent == null || !dir.Name.Equals(Brand.Word, StringComparison.OrdinalIgnoreCase)
                    || !System.IO.File.Exists(System.IO.Path.Combine(folder, "index.json"))) return null;
                if (Library.Share == "")
                {
                    string note = System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".game-builds");
                    using (var file = new System.IO.FileStream(note, System.IO.FileMode.CreateNew, System.IO.FileAccess.Write))
                    using (var writer = new System.IO.StreamWriter(file)) writer.Write(dir.Parent.FullName);
                }
                return found;
            });
            if (keys == null) throw new System.IO.IOException();
            var home = await Task.Run(() => Library.AskTests());
            if (home == null) throw new System.IO.IOException();
            owner = keys;
            AddHomeOfficial(library);
            Take(library, home);
            if (page == "Settings" && Find<StackPanel>("PageList").Children.Contains(help)) Shut();
        }
        catch (Exception) { help.Text = "Can't open the private folder. Check your home connection and your folder access, then try again."; }
    }
#endif

    // Owner controls live in OwnerDesk.
}
