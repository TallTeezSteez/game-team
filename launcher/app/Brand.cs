using System;
using System.IO;
using System.Reflection;
using System.Web.Script.Serialization;

/// Whose launcher this is. Every name, address and folder comes from "brand.json" in the owner's own launcher folder, which the build puts in here.
static class Brand
{
    sealed class Back { public int days, hours; }
    sealed class Told { public Back refund = new Back(); public string name = "", company = "", word = "", accent = "#5B8DEF", site = "", service = "", releases = "", code = "", access = "open"; }
    static readonly Told told = Load();
    static Told Load()
    {
        using (var from = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("brand"))) return new JavaScriptSerializer().Deserialize<Told>(from.ReadToEnd());
    }

    internal static string Name { get { return told.name; } }        // "River Games Launcher"
    internal static string Company { get { return told.company == "" ? told.name : told.company; } }
    internal static string Word { get { return told.word; } }        // "River": folders, headers and the ticket are named after it
    internal static string Accent { get { return told.accent; } }
    internal static string Site { get { return told.site.TrimEnd('/'); } }       // a website for people. Empty: none
    internal static string Service { get { return told.service.TrimEnd('/'); } } // the owner's own server, service/library.py. Empty: none, and every game is simply there
    internal static string Code { get { return told.code; } }        // how the codes that unlock a game begin
    /// Only who bought a game or was invited may install it. Without it, every official version is free for everybody.
    internal static bool Locked { get { return Service != "" && told.access == "locked"; } }
    /// Where the official versions stand: a GitHub repo that holds finished games and nothing else, the owner's own server, or their home folder as long as nobody else plays.
    internal static string List { get { return told.releases == "" ? (Locked ? Service + "/library/list.json" : "{home}/official/index.json") : "https://raw.githubusercontent.com/" + told.releases + "/main/index.json"; } }
    internal static string Download { get { return told.releases != "" ? "https://github.com/" + told.releases + "/releases/latest" : Locked ? Service + "/library/launcher.exe" : ""; } }
    /// What a buyer is promised, in one line. Empty: nothing, and the law of their country counts alone.
    internal static string Refund { get { var back = told.refund; return back == null || back.days < 1 ? "" : "Full refund within " + back.days + " days" + (back.hours < 1 ? "." : ", as long as you played less than " + back.hours + (back.hours == 1 ? " hour." : " hours.")); } }
    internal static string Header(string what) { return "X-" + Word + "-" + what; }
    /// How a start ticket reaches the game. Never on a command line, where other programs can read it.
    internal static string Ticket { get { return Word.ToUpperInvariant() + "_LAUNCH"; } }
    internal static string Door { get { return Word.ToUpperInvariant() + "_DOOR"; } } // which private server the game asks. Never on a command line
}
