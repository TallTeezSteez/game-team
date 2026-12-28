using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;

/// For a game whose list entry says "pipe": here the launcher makes the code, and hands a key made from it to the game through its input.
/// The usual way is Invite.cs: the game makes the code itself.
static class Session
{
    internal static bool PrivateAddress(IPAddress address, bool tail)
    {
        if (address == null || address.AddressFamily != AddressFamily.InterNetwork) return false;
        byte[] b = address.GetAddressBytes();
        return tail ? b[0] == 100 && b[1] >= 64 && b[1] < 128 :
            b[0] == 10 || b[0] == 172 && b[1] >= 16 && b[1] < 32 || b[0] == 192 && b[1] == 168;
    }

    internal static string Host(bool tail, string letter)
    {
        IPAddress ip = NetworkInterface.GetAllNetworkInterfaces()
            .Where(n => n.OperationalStatus == OperationalStatus.Up && n.NetworkInterfaceType != NetworkInterfaceType.Loopback
                && (tail ? n.Description.IndexOf("tailscale", StringComparison.OrdinalIgnoreCase) >= 0 ||
                           n.Name.IndexOf("tailscale", StringComparison.OrdinalIgnoreCase) >= 0 :
                           n.GetIPProperties().GatewayAddresses.Count > 0))
            .SelectMany(n => n.GetIPProperties().UnicastAddresses).Select(a => a.Address)
            .FirstOrDefault(a => PrivateAddress(a, tail));
        if (ip == null) throw new IOException(tail ? "Connect Tailscale before hosting." : "Connect to your home network before hosting.");
        byte[] random = new byte[5];
        using (var rng = RandomNumberGenerator.Create()) rng.GetBytes(random);
        using (var socket = new UdpClient(new IPEndPoint(ip, 0)))
            return Invite.Write(letter[0], ip.GetAddressBytes(), ((IPEndPoint)socket.Client.LocalEndPoint).Port, random);
    }

    internal static string Prepare(ProcessStartInfo how, Library.Entry game, Install.Way way, string code)
    {
        var read = Invite.From(code);
        IPAddress address;
        if (game.pipe == "" || read.Wrong != "" || read.Game != game.id ||
            !IPAddress.TryParse(read.Address, out address) || !(PrivateAddress(address, false) || PrivateAddress(address, true))
            || read.Port < 1024 || (way != Install.Way.Host && way != Install.Way.Invite))
            throw new IOException("Use a code for " + game.name + " from a friend on your home network or Tailscale.");
        how.Arguments = how.Arguments.Replace("{interface}", read.Address).Replace("{port}", read.Port.ToString())
            .Replace("{friend}", read.Address + ":" + read.Port);
        how.RedirectStandardInput = true;
        // Both ends must be running the same edition. The invitation never goes in process arguments.
        using (var hash = SHA256.Create())
        {
            var bytes = hash.ComputeHash(Encoding.ASCII.GetBytes(Brand.Word + "/" + game.name + "/" + game.Place + "/" + game.build + "/" + Invite.Tidy(code)));
            return game.pipe + " " + BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant();
        }
    }

    internal static Process Start(ProcessStartInfo how, Library.Entry game, Install.Way way, string code)
    {
        string line = Prepare(how, game, way, code);
        Process run = Process.Start(how);
        try
        {
            using (var pipe = run.StandardInput) pipe.WriteLine(line);
            return run;
        }
        catch (IOException)
        {
            // The game refuses both launch modes without a valid key.
            run.Dispose();
            throw new IOException(game.name + " couldn't open this invitation. Try again.");
        }
    }
}
