using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;

/// Signing in with itch.io, for games that are sold there. The player does it on itch.io in their own browser, so this launcher never sees a password.
/// The browser brings back a code that works once, to a door that only this PC can reach. The owner's server swaps it for the sign-in, which stays here,
/// locked by Windows for this user, and is good for nothing but asking who they are and whether they own these games.
static class Itch
{
    static string Kept { get { return Path.Combine(Library.Root, "itch.dat"); } }

    internal static string Load()
    {
        try { if (File.Exists(Kept)) return Encoding.UTF8.GetString(ProtectedData.Unprotect(File.ReadAllBytes(Kept), null, DataProtectionScope.CurrentUser)); }
        catch (CryptographicException) { } // from another user or PC: sign in again
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
        return null;
    }

    internal static void Save(string token)
    {
        if (string.IsNullOrEmpty(token)) { File.Delete(Kept); return; }
        Directory.CreateDirectory(Library.Root);
        string part = Kept + ".part";
        File.WriteAllBytes(part, ProtectedData.Protect(Encoding.UTF8.GetBytes(token), null, DataProtectionScope.CurrentUser));
        if (File.Exists(Kept)) File.Replace(part, Kept, null); else File.Move(part, Kept);
    }

    static string Short(byte[] bytes) { return Convert.ToBase64String(bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_'); }
    static string Made()
    {
        var bytes = new byte[32];
        using (var random = RandomNumberGenerator.Create()) random.GetBytes(bytes);
        return Short(bytes);
    }

    /// Only a page on itch.io, whatever a server says.
    internal static bool Page(string address)
    {
        Uri page;
        return Uri.TryCreate(address ?? "", UriKind.Absolute, out page) && page.Scheme == "https" && page.IsDefaultPort && page.UserInfo == "" &&
            page.Host.EndsWith(".itch.io", StringComparison.OrdinalIgnoreCase);
    }

    internal static void Browse(string address) { Process.Start(new ProcessStartInfo(address) { UseShellExecute = true }); }

    /// What one caller brought: the code, "" when the player said no, null for anybody who isn't the answer to this sign-in.
    static string Heard(TcpClient caller, string state, int port)
    {
        caller.ReceiveTimeout = caller.SendTimeout = 2500;
        var line = caller.GetStream();
        var bytes = new byte[8192];
        var since = Stopwatch.StartNew();
        for (int count = 0; count < bytes.Length && since.ElapsedMilliseconds < 2500;)
        {
            int more = line.Read(bytes, count, bytes.Length - count);
            if (more == 0) return null;
            count += more;
            string asked = Encoding.ASCII.GetString(bytes, 0, count);
            int end = asked.IndexOf("\r\n\r\n", StringComparison.Ordinal);
            if (end < 0) continue;
            string[] lines = asked.Substring(0, end).Split(new[] { "\r\n" }, StringSplitOptions.None), first = lines[0].Split(' ');
            if (first.Length != 3 || first[0] != "GET" || !first[1].StartsWith("/callback?", StringComparison.Ordinal) ||
                !Array.Exists(lines, one => one.Equals("Host: 127.0.0.1:" + port, StringComparison.OrdinalIgnoreCase))) return null;
            var said = System.Web.HttpUtility.ParseQueryString(first[1].Substring("/callback?".Length));
            if (said["state"] != state) return null;
            string code = said["code"] ?? "";
            if (said["error"] != null || code.Length > 1024) code = "";
            byte[] answer = Encoding.UTF8.GetBytes("HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\nCache-Control: no-store\r\nReferrer-Policy: no-referrer\r\nConnection: close\r\n\r\n" +
                (code == "" ? "Nothing was changed. You can close this page." : "Go back to " + Brand.Name + ". You can close this page."));
            line.Write(answer, 0, answer.Length);
            return code;
        }
        return null;
    }

    /// The whole way: the browser, the code, the owner's server. "open" and "send" are named so that the checks can stand in for both.
    internal static async Task<GameAccess.Shop> SignIn(string client, bool move, Action<string> open, Func<object, Task<GameAccess.Reply>> send, int seconds = 180)
    {
        string verifier = Made(), state = Made(), code = null, challenge;
        using (var sha = SHA256.Create()) challenge = Short(sha.ComputeHash(Encoding.ASCII.GetBytes(verifier)));
        var door = new TcpListener(IPAddress.Loopback, 0) { ExclusiveAddressUse = true };
        door.Start();
        int port = ((IPEndPoint)door.LocalEndpoint).Port;
        try
        {
            open("https://itch.io/user/oauth?response_type=code&client_id=" + Uri.EscapeDataString(client) + "&scope=" + Uri.EscapeDataString("profile:me game:view:ownership") +
                "&code_challenge_method=S256&code_challenge=" + challenge + "&state=" + state + "&redirect_uri=" + Uri.EscapeDataString("http://127.0.0.1:" + port + "/callback"));
            Task late = Task.Delay(TimeSpan.FromSeconds(seconds));
            while (code == null)
            {
                var knock = door.AcceptTcpClientAsync();
                if (await Task.WhenAny(knock, late) == late) throw new TimeoutException();
                using (var caller = await knock)
                {
                    try { code = await Task.Run(() => Heard(caller, state, port)); }
                    catch (IOException) { }
                    catch (SocketException) { }
                }
            }
        }
        finally { door.Stop(); }
        if (code == "") return new GameAccess.Shop { status = "cancelled" };
        var reply = await send(new { action = "itch-login", code, verifier, port, move });
        return reply.itch ?? new GameAccess.Shop { status = "unavailable" };
    }
}
