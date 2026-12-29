using System;
using System.Collections.Generic;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;

/// Asks a game's server whether it is open and how many play, in the few words the game itself uses for that.
static class Server
{
    internal sealed class State { internal bool Open, Asked; internal int Players, Most, Ping = -1; internal string Version = ""; }

    /// How a server stands, in the words every game uses for it. TOGETHER.md says when each of them is right.
    internal sealed class Stand { internal string Word, Why; internal string Light = Grey; internal bool In; }
    internal const string Green = "#7FD88F", Amber = "#E9B65C", Grey = "#8A7FA6", Red = "#EE8E82";

    /// official: the version friends have. opened and had: when it was last seen open, and with which version.
    internal static Stand Say(State there, string official, DateTime opened, string had, DateTime now, bool refused, bool internet)
    {
        Func<string, bool> old = version => version != "" && official != "" && string.CompareOrdinal(version, official) < 0;
        if (refused) return new Stand { Word = "Not let in", Light = Red, Why = "You aren't on the list for this game just now. Ask whoever invited you." };
        if (!internet && !there.Open) return new Stand { Word = "No internet", Why = "Check your internet connection." };
        if (!there.Asked) return new Stand { Word = "Looking", In = true, Why = "One moment." };
        if (there.Open)
        {
            if (old(there.Version)) return new Stand { Word = "Updating", Light = Amber, Why = "It is about to get the new version. That takes a few minutes, or up to half an hour while somebody still plays there." };
            if (there.Version != "" && official != "" && there.Version != official) return new Stand { Word = "Different version", Light = Amber, Why = "It has a newer version than your game. Yours comes by itself within ten minutes." };
            if (there.Most > 0 && there.Players >= there.Most) return new Stand { Word = "Full, " + there.Players + " playing", Light = Amber, Why = "Everybody who fits is there already. Somebody has to leave first." };
            return new Stand { Word = there.Players == 0 ? "Open, nobody there yet" : "Open, " + there.Players + " playing", Light = Green, In = true, Why = "" };
        }
        TimeSpan silent = now - opened;
        if (old(had) && silent < TimeSpan.FromMinutes(15)) return new Stand { Word = "Updating", Light = Amber, Why = "It is getting the new version. That takes a few minutes." };
        if (silent < TimeSpan.FromMinutes(4)) return new Stand { Word = "Starting", Light = Amber, Why = "It was open a moment ago and is starting again. That takes a minute or two." };
        return new Stand { Word = "Closed", Why = "Nobody answers there. The server may be off just now." };
    }

    /// Takes up to three seconds. Never call it from the window's own thread.
    internal static State Ask(string address, string game)
    {
        var made = new State { Asked = true };
        int cut = address.LastIndexOf(':'), port;
        if (cut < 1 || !int.TryParse(address.Substring(cut + 1), out port)) return made;
        try
        {
            IPAddress there = Dns.GetHostAddresses(address.Substring(0, cut)).FirstOrDefault(one => one.AddressFamily == AddressFamily.InterNetwork);
            if (there == null) return made;
            string word = Guid.NewGuid().ToString("N").Substring(0, 8).ToUpperInvariant();
            byte[] call = Encoding.UTF8.GetBytes(game + " who is open?|" + word);
            using (var line = new UdpClient(AddressFamily.InterNetwork))
            {
                line.Client.ReceiveTimeout = 1000;
                line.Connect(there, port);
                for (int turn = 0; turn < 3; ++turn) // one gets lost now and then
                {
                    var elapsed = System.Diagnostics.Stopwatch.StartNew();
                    line.Send(call, call.Length);
                    try
                    {
                        IPEndPoint from = null;
                        byte[] reply = line.Receive(ref from);
                        elapsed.Stop();
                        if (Hear(Encoding.UTF8.GetString(reply), word, made, game))
                        {
                            made.Ping = Math.Max(1, (int)Math.Round(elapsed.Elapsed.TotalMilliseconds));
                            return made;
                        }
                    }
                    catch (SocketException) { }
                }
            }
        }
        catch (SocketException) { }
        return made;
    }

    /// Nine parts, and one day a tenth: how many fit in.
    internal static bool Hear(string said, string word, State into, string game)
    {
        string[] part = said.Split('|');
        if (part.Length < 9 || part[0] != game + " open" || part[1] != word) return false;
        into.Open = true;
        into.Version = part[4];
        int.TryParse(part[6], out into.Players);
        if (part.Length > 9) int.TryParse(part[9], out into.Most);
        return true;
    }
}
