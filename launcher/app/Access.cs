using System;
using System.Collections.Generic;
using System.Threading.Tasks;

/// What the website says about this player: which games they may open, and whether their own code still works.
/// Each friend has a code of their own. Without an answer everything stays as it was the last time, so a hiccup locks nobody out.
static class Access
{
    internal sealed class Answer { public bool right, own; public Dictionary<string, bool> games, shared; }

    static Answer Read(string text) { try { return Library.Json.Deserialize<Answer>(text); } catch (Exception) { return null; } }

    /// True when something is different now.
    internal static async Task<bool> Ask(string site, Settings mine, Library all)
    {
        Net.Reply said = await Net.Post(site + "may", Library.Json.Serialize(new Dictionary<string, string> { { "who", mine.Who } }));
        return said.Status == 200 && Hear(mine, Read(said.Text), DateTime.UtcNow, all);
    }

    internal static bool Hear(Settings mine, Answer said, DateTime now, Library all)
    {
        if (said == null || said.games == null) return false;
        string before = Library.Json.Serialize(mine);
        mine.may = said.games;
        mine.shared = said.shared ?? new Dictionary<string, bool>();
        // a launcher of before was here meanwhile and forgot whose code it is
        if (said.own && !mine.own && mine.code != "" && (all.salt == "" || !all.Opens(mine.code))) { mine.own = true; mine.ended = false; }
        if (said.own || !mine.own) mine.doubt = 0;
        else if (mine.doubt == 0) mine.doubt = now.Ticks; // said once it may be an old answer, right after the code was typed
        else if (now.Ticks - mine.doubt > TimeSpan.FromMinutes(5).Ticks) { mine.code = mine.Common; mine.own = false; mine.common = ""; mine.doubt = 0; mine.ended = true; }
        return before != Library.Json.Serialize(mine);
    }

    /// Tries a code: as the one everybody shared, then as one of their own. Nothing comes back when it was right, or else what to say.
    internal static async Task<string> Knock(string site, Settings mine, Library all, string typed)
    {
        if (all.salt != "" && await Task.Run(() => all.Opens(typed))) { Keep(mine, typed, false); return ""; }
        Net.Reply said = null;
        try { said = await Net.Post(site + "code", Library.Json.Serialize(new Dictionary<string, string> { { "who", mine.Who }, { "code", typed } })); } catch (Exception) { }
        if (said == null || said.Status >= 500) return "The internet doesn't answer. Try again in a minute.";
        if (said.Status == 429) return "Too many tries. Wait ten minutes, then try again.";
        Answer answer = said.Status == 200 ? Read(said.Text) : null;
        if (answer == null || !answer.right) return "That isn't the code. Look at your invite again, or ask whoever sent it. Is it brand new? Then try again in a minute.";
        Keep(mine, typed, true);
        Hear(mine, answer, DateTime.UtcNow, all);
        return "";
    }

    /// The one for everybody stays beside their own: a server on an older version knows no other, see For.
    static void Keep(Settings mine, string code, bool own)
    {
        if (!own && mine.own) { mine.common = code; return; }
        if (own) mine.common = mine.Common;
        mine.code = code; mine.own = own; mine.ended = false; mine.doubt = 0;
    }

    /// Which code opens this game's server for this player. Nothing when they may not play it. "opens" is the lock of the code for everybody.
    internal static string For(Settings mine, string game, bool codes, Func<string, bool> opens)
    {
        return Refused(mine, game) ? "" : Pick(mine, game, codes, mine.own ? mine.code : "", mine.Common != "" && opens(mine.Common) ? mine.Common : "");
    }

    /// Their own code comes first wherever the server knows it: then nobody notices when the one for everybody is switched off, not even in the
    /// middle of a round. "codes": the version that is out can do that. And the website only names a game once its server asks who may come in.
    /// Everywhere else the server knows nothing but the one for everybody.
    internal static string Pick(Settings mine, string game, bool codes, string own, string all)
    {
        own = own ?? ""; all = Shared(mine, game) ? all ?? "" : "";
        bool knows = codes && mine.shared.ContainsKey(game);
        return own != "" && (knows || all == "") ? own : all;
    }

    internal static bool Refused(Settings mine, string game) { bool may; return mine.may.TryGetValue(game, out may) && !may; }
    /// The code everybody shared goes away, one game after the other.
    internal static bool Shared(Settings mine, string game) { bool still; return !mine.shared.TryGetValue(game, out still) || still; }
}
