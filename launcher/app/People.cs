using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;

/// Who may play what, as the owner decided. It comes from the website along with the list of who played.
sealed class Rules
{
    public sealed class Rule { public bool open = true, shared = false; }
    public sealed class One
    {
        public string id = "", name = "", since = "", coded = "";
        public List<string> who = new List<string>();                                // the numbers their launchers made up
        public Dictionary<string, string> games = new Dictionary<string, string>();  // "in" or "out". Not named: as everybody
        public Dictionary<string, string> used = new Dictionary<string, string>();   // on which PCs their code was typed, and when
        public bool own, me;
    }
    public Dictionary<string, Rule> games = new Dictionary<string, Rule>();
    public Dictionary<string, bool> servers = new Dictionary<string, bool>(); // whose server reads this list
    public List<One> people = new List<One>();

    internal Rule For(string game) { Rule made; return games.TryGetValue(game, out made) && made != null ? made : new Rule(); }
    internal bool Reads(string game) { return servers.ContainsKey(game); }
    /// Does the code everybody shared still open this game's server, for anybody who knows it? Whatever stands here, it does as long as the
    /// version that is out knows no other, or the server doesn't read this list. Then nobody can be kept out of there either.
    internal bool Old(Library.Entry game) { return !game.Codes || !Reads(game.id) || For(game.id).shared; }
    /// Only people who were let in: that ends the code everybody shared. With a version that knows no other it would lock out everybody, the owner too.
    internal static bool Locks(Library.Entry game) { return !game.Codes && game.server != null && game.server.address != ""; }

    sealed class All { public Rules access = null; }
    /// Nothing when the website is still an older one, which knows no such list.
    internal static Rules Read(string text)
    {
        var made = Library.Json.Deserialize<All>(text);
        Rules rules = made == null ? null : made.access;
        if (rules == null) return null;
        rules.games = rules.games ?? new Dictionary<string, Rule>();
        rules.servers = rules.servers ?? new Dictionary<string, bool>();
        rules.people = rules.people ?? new List<One>();
        foreach (One one in rules.people) { one.who = one.who ?? new List<string>(); one.games = one.games ?? new Dictionary<string, string>(); one.used = one.used ?? new Dictionary<string, string>(); }
        return rules;
    }
}

/// Somebody as the owner thinks of them: what they did on all of their PCs, and what they may do.
sealed class Friend
{
    internal enum Door { Mine, Open, In, Out, Shut } // the owner. As everybody. Let in. Taken out. Never let in, and the game is only for people who were

    internal Rules.One may;                            // nothing: the owner never decided anything about them
    internal readonly List<Person> pcs = new List<Person>();

    internal static List<Friend> All(List<Person> people, Rules rules)
    {
        var made = new List<Friend>();
        var left = new List<Person>(people);
        foreach (Rules.One one in rules == null ? new List<Rules.One>() : rules.people)
        {
            var friend = new Friend { may = one };
            friend.pcs.AddRange(left.Where(each => one.who.Contains(each.who)));
            left.RemoveAll(each => friend.pcs.Contains(each));
            made.Add(friend);
        }
        foreach (Person one in left) { var friend = new Friend(); friend.pcs.Add(one); made.Add(friend); }
        return made.OrderByDescending(one => one.Mine).ThenByDescending(one => one.Last).ThenBy(one => one.Name).ToList();
    }

    internal bool Mine { get { return may != null && may.me; } }
    internal string Id { get { return may != null ? may.id : pcs[0].who; } }
    internal string Name { get { return may != null && may.name != "" ? may.name : pcs.Select(one => one.name).Concat(pcs.SelectMany(one => one.letters).Select(one => one.name)).FirstOrDefault(one => !string.IsNullOrEmpty(one)) ?? "No name yet"; } }
    /// The name they gave themselves, when it is another one than the owner's for them.
    internal string Called { get { string own = pcs.Select(one => one.name).FirstOrDefault(one => one != "") ?? ""; return string.Equals(own, Name, StringComparison.OrdinalIgnoreCase) ? "" : own; } }
    internal int Codes { get { return may == null || !may.own ? 0 : may.used.Count; } }

    internal static bool Of(string place, string game) { return game == "" || place == game || place == game + "-test"; }
    internal List<Person.Go> Rounds(string game) { return pcs.SelectMany(one => one.played).Where(one => Of(one.game, game)).OrderBy(one => one.At).ToList(); }
    internal IEnumerable<Person.Letter> Letters(string game) { return pcs.SelectMany(one => one.letters).Where(one => Of(one.game, game)); }
    internal DateTime Last { get { return Latest(""); } }
    internal DateTime Latest(string game) { return Rounds(game).Select(one => one.At).Concat(Letters(game).Select(one => one.At)).DefaultIfEmpty(DateTime.MinValue).Max(); }
    internal DateTime Since { get { return pcs.Select(one => Person.Clock(one.since)).Concat(pcs.SelectMany(one => one.played).Select(one => one.At)).Concat(new[] { may == null ? DateTime.MinValue : Person.Clock(may.since) }).Where(one => one != DateTime.MinValue).DefaultIfEmpty(DateTime.MinValue).Min(); } }

    internal Door At(string game, Rules rules)
    {
        string said = "";
        if (may != null) { if (may.me) return Door.Mine; may.games.TryGetValue(game, out said); }
        return said == "in" ? Door.In : said == "out" ? Door.Out : rules == null || rules.For(game).open ? Door.Open : Door.Shut;
    }
    internal bool May(string game, Rules rules) { Door at = At(game, rules); return at != Door.Out && at != Door.Shut; }

    /// Does the owner see them on this game's page?
    internal bool Here(string game, Rules rules)
    {
        return Rounds(game).Count > 0 || Letters(game).Any() || (may != null && (may.me || may.games.ContainsKey(game)));
    }
}
