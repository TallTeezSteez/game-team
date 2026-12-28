#!/usr/bin/env python3
"""Is there a key, a code or a password in this file? One answer for everything that leaves a PC: the second copy and the launcher's packages.

    from keys_in import gives_away, holds_key
    gives_away(text, ".json")      # words
    holds_key(data, ".json")       # a file's bytes, however Windows wrote the words down

It doesn't know every way to write a password, so it asks the other way round: is there a name that speaks of one, and any value at all behind it?
Rather one file too many than one key: whoever asks names the file, and a person looks at it. Nothing in here ever shows the value it found.
A password without such a name beside it, or inside a packed file, can't be seen.
"""
import csv
import json
import re

# Keys that show by themselves. Every repeat in here has an end or can't start twice, so a long file takes no longer than its length
INSIDE = re.compile(r"-----BEGIN [A-Z ]{0,30}PRIVATE KEY|\bgh[oprsu]_\w{20}|\bgithub_pat_\w{20}|\bsk-(?:ant-|proj-)?[\w-]{20}|\bAKIA[0-9A-Z]{16}|\b[rs]k_(?:live|test)_\w{6}|\bwhsec_\w{6}"
                    r"|_authToken\s{0,9}=|\bglpat-[\w-]{16}|\bxox[a-z]-[\w-]{10}|\bAIza[\w-]{30}|discord(?:app)?\.com/api/webhooks/\d|hooks\.slack\.com/services/\w"
                    r"|(?i:\bbearer[ \t]{1,9}[\w.~+/-]{12})|(?i:authorization[\"']?\s{0,9}[:=]\s{0,9}[\"']?basic[ \t]{1,9}[\w+/=]{4})"
                    r"|(?i:[\"']auth[\"']\s{0,9}:\s{0,9}[\"'][\w+/=]{8})")
# https://name:password@place. A place where the password is only filled in later doesn't count
SIGNED = re.compile(r"://[^\s/:@\"'<>]{0,64}:(?!\$?\{[^{}\s]{0,64}\}{1,2}@|\$\([^()\s]{0,64}\)@|<[^<>\s]{0,64}>@|%\w{1,64}%@|\*{1,64}@)[^\s/@\"'<>]{1,128}@")

# Names that speak of a secret. "weak" ones also mean something in a game, so talk behind them is fine
STRONG = (r"(?:(?:api|auth|signing|client)[ _.-]?|access[ _.-]?|(?:secret|private|encryption|license|webhook|owner|account|session|consumer|bot|steam)[_.-]?)(?:keys?|tokens?|secrets?)"
          r"|passw(?:or)?ds?|passwort|kennwort|pass[ _-]?phrase|pass[_-]?code|pass[_-]word|pswd|(?<![a-z])(?:creds?|jwt)(?![a-z])|pwd|(?<![a-z])pw(?![a-z])|credentials?|(?:(?:(?<![a-z])|(?-i:(?=[A-Z])))(?:db|user|admin|root|smtp|ftp|mysql|pg|server|rcon|master|login|join|game|sv|cl)|postgres)[_.-]?pass(?![a-z])|setsteamaccount")
WEAK = r"token|secret|(?<![a-z])pass"
NAME = rf"(?P<word>{STRONG}|(?P<weak>{WEAK}))(?:[_-]?\d{{1,4}}|[_-](?:prod|production|live|dev|test|main|value|id|string|text|hash|b64|base64)|[_-]?(?:admin|server|user|rcon|root|game|join|player|client|spectator|operator|guest|master|db|database)(?![a-z])){{0,2}}"
NAMELESS = NAME.replace("?P<word>", "?:").replace("?P<weak>", "?:")
WORD = re.compile(rf"(?i){NAME}")
# What may stand between a name and its value in code: name: str = , name?: string = , name[32] = , name { get; set; } =
KIND = r"(?:\s{0,3}\??\s{0,3}:\s{0,3}[\w.\[\]|&<>, \t*?']{1,80}?(?=\s{0,3}=)|\[\w{0,20}\]|\s{0,3}\{[\w; \t]{1,60}\})?"
QUOTE = r"(?:\\{0,3}[\"'`]|\*\*)?"
# api_key = ..., "api_key": ..., <api_key>..., name="api_key" value="...", - name: API_KEY / value: ...
NAMED = re.compile(rf"(?i){NAME}{QUOTE}(?:\]?{KIND}\s{{0,9}}(?:[:=]|=>|:=)\s{{0,9}}(?:\*\*[ \t]{{0,3}})?[\[(]?\s{{0,9}}|(?P<tag>>)|\s{{0,9}},?\s{{1,40}}[\"']?value[\"']?\s{{0,3}}[:=]\s{{0,3}}|,[\"']value[\"']\s{{0,3}}:\s{{0,3}})")
TURNED = re.compile(rf"(?i)\bvalue\s{{0,3}}=\s{{0,3}}[\"'](?P<value>[^\"'<>]{{1,200}})[\"']\s{{1,9}}(?:key|name)\s{{0,3}}=\s{{0,3}}[\"'][\w.: -]{{0,60}}?{NAME}[\"']")
# tool --password ..., setx API_KEY ..., ENV API_KEY ...
OPTION = rf"(?:(?<![\w-])--?[\w-]{{0,30}}?|\b(?:setx?|env)[ \t]{{1,9}}\w{{0,30}}?){NAME}[\"']?"
SPOKEN = re.compile(rf"(?i){OPTION}(?:[ \t]{{0,9}}[\\^`]\n[ \t]{{0,40}}|[ \t]{{1,9}}(?![\\^`]\n))(?P<value>\\{{0,3}}\"[^\"\n]{{1,200}}|\\{{0,3}}'[^'\n]{{1,200}}|[^\s\"'-][^\s\"']{{0,200}})")
LISTED = re.compile(rf"(?i){OPTION}(?:\s{{0,9}},\s{{0,9}}|[ \t]{{0,9}}\n[ \t]{{0,40}}-[ \t]{{1,9}})(?P<value>\"[^\"\n]{{1,200}}|'[^'\n]{{1,200}}|[^\s\"',\])-][^\s\"',\])]{{0,200}})")  # ["--password", "..."] and the same as a list below each other
UNDER = re.compile(rf"(?im){NAME}[*`]{{0,3}}[ \t]{{0,3}}[:=][*`]{{0,3}}[ \t]{{0,9}}\n[ \t]{{0,20}}[\"'`*]{{0,3}}(?P<value>[^\s\"'`*]{{3,60}})[\"'`*]{{0,3}}[ \t]{{0,9}}$")  # Password:, and it stands alone below
PHRASE = re.compile(rf"(?im)^[ \t>*-]{{0,9}}[\w .'-]{{0,30}}?{NAME}[*`]{{0,3}}[ \t]{{0,3}}[:=][*`\"' \t]{{0,6}}(?P<value>[^\s,;:()|\"`]{{1,30}}(?:[ \t]{{1,3}}[^\s,;:()|\"`]{{1,30}}){{1,7}})[*`\"'. \t]{{0,6}}$")  # Password: correct horse battery
TALK = set("a an the and or not no is are was be to of in on at for from with without your you my our his her its it this that ask asks see same as only must need needs required optional when if any never always use uses used set change "
           "changed characters letters digits words min minimum max least hashed encrypted stored saved empty unknown later soon open todo tbd blank here below above".split())
COMMAND = re.compile(rf"(?im)(?:^|(?<=[\s;+\"']))(?P<first>(?<![^\n])[ \t]{{0,40}}(?:- )?(?:(?:set[a-z]?|export|exec[ \t]{{1,9}}[\w./-]{{1,60}}[ \t]{{0,9}};)[ \t]{{1,9}}|\+)?|(?<=\+)|(?<=;)[ \t]{{0,9}})?[\w.]{{0,30}}?{NAME}"
                     r"[\"']?[ \t]{1,9}(?:(?P<quote>\\{0,3}[\"'])(?P<text>[^\"'\n]{1,200})|(?P<value>[^\s=:;,(){}\[\]<>|&+\"'][^\s;]{0,200})(?=(?P<end>;|[ \t]{0,9}$|[ \t]{1,9}(?:\+|&))?))")  # password ..., also between other commands
ASIDE_NOTE = re.compile(r"(?m)(?:(?<=[\s\"';,)}\]])(?://|#|;|--|<!--|/\*|&[ \t]{0,3}rem\b)|(?<=\S)<!--)[^\n]*$")  # // admin only
SIGN_IN = re.compile(r"(?i)\blogin[ \t]{1,9}\S{1,99}[ \t]{1,9}password[ \t]{1,9}(?P<value>\S{1,200})|\bcurl\b[^\n]{0,300}?[ \t](?:-u|--user)[ =]{0,3}[\"']?[^\s:\"']{1,99}:(?P<curl>[^\s\"']{1,200})"
                     r"|\becho[ \t]{1,9}[\"']?(?P<echo>[^\s\"'|]{1,200})[\"']?[ \t]{0,9}\|[^\n|]{1,200}--password-stdin|\bsshpass[ \t]{1,9}-p[ \t]{0,3}(?P<ssh>\S{1,200})|\bConvertTo-SecureString[ \t]{1,9}(?:-String[ \t]{1,9})?[\"'](?P<ps>[^\"']{1,200})"
                     r"|\b(?:identified[ \t]{1,9}by|with[ \t]{1,9}password)[ \t]{1,9}'(?P<sql>[^'\n]{1,200})|\bmysql\w{0,9}\b[^\n]{0,200}?[ \t](?-i:-p)(?P<my>[^\s\"'-]\S{0,200})")
TAGGED = re.compile(rf"(?i)<key>[\w. -]{{0,40}}?{NAME}</key>\s{{0,40}}<\w{{1,20}}>\s{{0,40}}(?P<plist>[^<>\s][^<>]{{0,200}})|<[\w:.]{{0,30}}?{NAMELESS}\s[^<>]{{1,200}}>\s{{0,40}}(?P<tag>[^<>\s][^<>]{{0,200}})</"
                    rf"|\"[\w-]{{0,40}}?{NAMELESS}\"\s{{0,9}}\{{[^{{}}]{{0,300}}?\b(?:default|value)\s{{0,9}}=\s{{0,9}}\"(?P<block>[^\"\n]{{1,200}})\"|\b(?:name|key)\s{{0,3}}=\s{{0,3}}[\"'][\w.: -]{{0,60}}?{NAMELESS}[\"'][^<>]{{0,200}}>\s{{0,40}}<value>\s{{0,40}}(?P<setting>[^<>\s][^<>]{{0,200}})")
TABLE = re.compile(rf"(?im)^[^\n]{{0,200}}?{NAME}[*`]{{0,3}}[ \t]{{0,30}}\|[ \t*`]{{0,30}}(?P<value>[^\s|`*]{{1,200}})[ \t*`]{{0,30}}(?:\||$)")  # | password | ... |
BELOW = re.compile(rf"(?im)^(?P<in>[ \t]{{0,40}})(?:- )?[\"']?[\w.-]{{0,30}}?{NAME}[\"']?[ \t]{{0,3}}[:=][ \t]{{0,9}}(?:#[^\n]{{0,200}})?\n(?P=in)[ \t]{{1,20}}(?:- )?(?P<in_it>[\w.-]{{1,40}}:[ \t]{{1,9}})?[\"']?(?P<value>[^\s#:\"'-][^\s:]{{0,200}})[ \t]{{0,9}}$")  # password:, and the value on the next line
SAID = re.compile(rf"(?i){NAME}(?:[*`]{{0,3}}[ \t]{{1,3}}(?:is|was)[: \t]{{1,3}}|[*`]{{1,3}}[ \t]{{1,3}}|[ \t]{{1,3}}(?=[*`])|[:=][ \t]{{0,9}}\n[ \t]{{0,20}})[\"'`*]{{0,3}}(?P<value>[^\s\"'`*]{{6,200}})")  # the password is ...
# What isn't a key yet: a place where one is filled in, or nothing
EMPTY = re.compile(r"(?i)\$\{\{.*\}\}|\$\{[^{}]*\}|\$\([^()]*\)|\{\{.*\}\}|\{[\w.]*\}|<(?=[^<>]*[ -]|[^\d<>]*>)[^<>]*>|%\w+%|\*+|\.{3}|=+|null|none|nil|true|false|yes|no|undefined|~|[{\[(]*")
NOTE = re.compile(r"[#;]\s.*|//\s.*")  # password=  # fill it in
CODE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".cs", ".cpp", ".cc", ".c", ".h", ".hpp", ".inl", ".java", ".kt", ".go", ".rs", ".lua",
        ".rb", ".php", ".swift", ".gd", ".ps1", ".psm1", ".usf", ".ush", ".hlsl", ".glsl", ".css", ".html"}
SHELLS = {".ps1", ".psm1"}
PROSE = {".md", ".txt", ".rst"}
STEMS = ("key", "token", "secret", "pass", "pwd", "pw", "pswd", "kennwort", "cred", "jwt", "steamaccount")  # a file without any of them is done quickly
SAME = {**dict.fromkeys((0xa0, 0x1680, *range(0x2000, 0x200b), 0x202f, 0x205f, 0x3000), " "), **dict.fromkeys((0x200b, 0x200c, 0x200d, 0x2060, 0xfeff)), **dict.fromkeys((0x201c, 0x201d, 0x201e), '"'), 0x2018: "'", 0x2019: "'"}  # only looks different
SPELLED = re.compile(r"\\u00([2-7][0-9A-Fa-f])")  # p\u0061ssword
PICTURE = re.compile(r"(?<=;base64,)[\w+/=]{40,}|\bsha\d{3}-[\w+/=]{40,}")  # a picture written as letters says anything by chance

# Code: every piece of text in quotes, and what it is there for
STRING = re.compile(r"\"\"\"(?P<a>.*?)\"\"\"|'''(?P<b>.*?)'''|@\"\n(?P<c>.*?)\n\"@|\"(?P<d>(?:\\.|[^\"\\\n]){0,2000})\"|'(?P<e>(?:\\.|[^'\\\n]){0,2000})'|`(?P<f>(?:\\.|[^`\\]){0,2000})`", re.S)
LOOKS_UP = re.compile(r"(?i)(?<![A-Za-z0-9_])(?:environ|env\w*|get\w*|find\w*|read\w*|load\w*|fetch\w*|query\w*|quer\w*|has\w*|contains\w*|input|prompt\w*|ask\w*|open|require|import|include|param\w*|arg\w*|option\w*|header\w*|config\w*|settings|secrets"
                      r"|(?:starts|ends)_?with|startswith|endswith|split|strip|replace|join|match\w*|test|index_?of|includes|encode|decode|tostring|digest|log|debug|info|warn\w*|error|print\w*|exception|raise|throw|assert\w*)[?!]?\s{0,3}[(\[]\s{0,9}\w{0,2}$")
ASIDE = re.compile(r"(?i)(?:\b(?:help|action|dest|type|metavar|name|id|label|title|class|classname|for|placeholder|autocomplete|encoding|algorithm|description|message|role|rel|href|src|typeof[^=]{0,60})\s{0,3}[:=]{1,3}\s{0,3})\w{0,2}$")
FORMATS = {"string", "str", "text", "required", "optional", "number", "object", "function", "boolean", "bigint", "symbol", "utf8", "utf-8", "utf-16-le", "utf-16", "ascii", "latin1", "latin-1", "hex", "base64", "base64url", "binary", "sha1", "sha256", "sha512", "md5", "rb", "wb", "r", "w", "store_true", "store_false"}
FILLED = re.compile(r"(?i)%[-\d.]*[sdvqr@]|\$\{.*|\{.*|\$\(.*|<[^<>]*>?|\\[nrt].*")  # "password=%s"
CONSOLE = re.compile(rf"(?i)[+-]{{0,2}}[\w.]{{0,30}}?{NAME}[ \t]{{1,9}}(?P<value>[^\s\\\"']{{1,200}})")  # "rcon_password ..."
TELLS = re.compile(rf"(?i)(?:^|[\s;&?,\"'{{(-]){{0,3}}[\w.-]{{0,40}}?{NAME}[\"'\\]{{0,3}}\s{{0,3}}(?P<op>[=:])\s{{0,3}}[\"'\\]{{0,3}}(?P<value>[^\s;&,\"'\\)}}]{{1,200}})")


def counted(word, digits, weak, kind, alone):
    """All digits. A key can be that, also a short one. What a game counts isn't: "secretKeys": 3, an enum's SecretKey = 3, a parser's token = 4."""
    item = re.match(r"(?:secret|access)[_.-]?key", word)
    if item and (word.endswith("s") or kind in CODE):
        return digits < (4 if word.endswith("s") else 3)
    return bool(weak and kind in CODE and digits < 4 and not alone)


def bare(text, at):
    """Just "token", not "myToken" or "GAME_TOKEN"."""
    return not re.search(r"[A-Za-z0-9][_-]?$", text[max(0, at - 2):at])


def like_a_key(value):
    return len(value) >= 6 and not re.search(r"\s", value) and bool(re.search(r"\d", value) and re.search(r"[A-Za-z]", value))


def asked_for(value):
    """--password PASSWORD in a help text, --password $Password in a script."""
    return bool(EMPTY.fullmatch(value) or ((value.isupper() or re.fullmatch(r"\$[A-Za-z_]\w*", value)) and WORD.search(value) and not re.search(r"\d", value)))


def in_json(node):
    """Names and values as the program reads them, with every \\" and \\u0070 already turned into what it stands for."""
    if isinstance(node, list):
        told = [bool(isinstance(one, str) and re.match("--?[A-Za-z]", one) and WORD.search(one) and "=" not in one) for one in node]
        return any(before and isinstance(one, str) and one.strip() and not one.startswith("-") and not asked_for(one.strip()) for before, one in zip(told, node[1:])) or any(map(in_json, node))
    if isinstance(node, str):
        return ("=" in node or "--" in node) and in_words(node, "")
    if not isinstance(node, dict):
        return False
    pairs = list(node.items())
    named = next((node[key] for key in ("name", "Name", "key", "Key", "id") if isinstance(node.get(key), str)), None)
    if named:
        pairs += [(named, node[key]) for key in ("value", "Value", "val", "content", "default") if key in node]
    for name, value in pairs:
        hit = next((one for one in WORD.finditer(name) if one.end() == len(name)), None)
        if hit:
            weak = hit["weak"] and bare(name, hit.start())
            for one in value if isinstance(value, list) else [value]:
                if isinstance(one, str) and not EMPTY.fullmatch(one.strip()) and not (weak and re.search(r"\s", one.strip())):
                    return True
                if isinstance(one, (int, float)) and not isinstance(one, bool) and not counted(hit["word"].lower(), len(str(one)), hit["weak"], "", False):
                    return True
        elif isinstance(value, str) and any(not one["weak"] for one in WORD.finditer(name)) and like_a_key(value):  # passwordForTheServer
            return True
    return any(in_json(one) for _, one in pairs)


def in_table(text):
    """A column called password, or lines like password,abc1. Every sign that may part the columns is tried: a list inside a cell can hold more | than the table has commas."""
    said = re.match(r"\s{0,9}sep=(.)[ \t]*\n", text)  # how Excel is told
    lines = text[said.end() if said else 0:].splitlines()
    return any(in_columns(lines, sign) for sign in dict.fromkeys((said[1] if said else ",") + ",;\t|") if sign in text)


def in_columns(lines, sign):
    try:
        rows = [[one.strip() for one in row] for row in csv.reader(lines, delimiter=sign, skipinitialspace=True) if len(row) > 1]
    except (csv.Error, ValueError):
        return False
    heads = [next((one for one in WORD.finditer(cell) if one.end() == len(cell) < 40), None) for cell in rows[0]] if rows else []
    for row in rows[1:]:
        if any(hit and cell and not EMPTY.fullmatch(cell) and not (hit["weak"] and re.search(r"\s", cell)) for hit, cell in zip(heads, row)):
            return True
    return any(WORD.search(row[0]) and re.search(r"\d|[^\w\s.!?'-]", row[1]) and not re.search(r"\s", row[1]) for row in rows)


def in_drawn_table(text):
    """A table in notes or any other text: a line of short headings, one of them password, and under it a value that looks like one."""
    lines = text.split("\n")
    for at, line in enumerate(lines):
        if len(line) > 400 or not WORD.search(line):
            continue
        for sign in (one for one in ",;\t|" if one in line):
            heads = [one.strip(" \t*`\"'") for one in line.split(sign)]
            spots = [spot for spot, head in enumerate(heads) if len(head) < 40 and any(one.end() == len(head) for one in WORD.finditer(head))]
            if not spots or any(len(head.split()) > 4 for head in heads):
                continue
            for row in lines[at + 1:at + 30]:
                cells = [one.strip(" \t*`\"'") for one in row[:2000].split(sign)]
                if len(cells) < len(heads):
                    break
                if any(like_a_key(cells[spot]) and not asked_for(cells[spot]) and not re.search(r"\s", cells[spot]) for spot in spots):
                    return True
    return False


def closes(text, at, quote):
    """input("Password: ") - this quotation mark is the end of a text, no value starts there."""
    begin = max(text.rfind("\n", 0, at) + 1, at - 400)
    return any(begin + one.start() < at and begin + one.end() == quote + 1 for one in STRING.finditer(text[begin:quote + 1]))


def commanded(hit):
    """rcon_password "..." counts anywhere. Without quotation marks it has to be a command of its own: "; the password is asked for" is talk."""
    value = (hit["text"] or hit["value"]).strip()
    if not value or asked_for(value):
        return False
    if hit["text"]:
        return not hit["weak"] or like_a_key(value) or (hit["first"] is not None and not re.search(r"\s", value))
    if re.match(r"[\w:.-]{1,40}=[\"']", value):  # name="ServerPassword" value=""
        return False
    if like_a_key(value):
        return True  # behind a comment sign only what a program calls something: "# rcon_password river", not "# password required"
    return not hit["weak"] and hit["end"] is not None and value.lower() not in FORMATS and (hit["first"] is not None or bool(re.search(r"[a-z\d][_.]\w|(?-i:[a-z][A-Z])", hit[0][:hit.start("value") - hit.start()])))


def in_words(text, kind):
    """A name with a value behind it, in settings, scripts, notes or one piece of text."""
    if any(not EMPTY.fullmatch(hit["value"]) for hit in TURNED.finditer(text)):
        return True
    shell = kind not in CODE or kind in SHELLS
    for form in (SPOKEN, LISTED):
        for hit in form.finditer(text):
            value = hit["value"].strip("\\\"'").strip()
            if value and not asked_for(value) and ((shell and kind not in PROSE) or (hit[0].startswith("--") and (like_a_key(value) or (kind in PROSE and (value.endswith("`") or re.match(r"[ \t]{0,9}(?:`|\n|$)", text[hit.end():hit.end() + 12])))))):
                return True
    if kind not in PROSE and kind not in CODE and any(not asked_for(hit["value"].strip("\"'")) and (not hit["weak"] or like_a_key(hit["value"].strip("\"'"))) for hit in BELOW.finditer(text) if not hit["in_it"] or like_a_key(hit["value"]) or (hit["word"].lower().endswith("ds") and hit["value"].lower() not in FORMATS)):
        return True
    if shell and kind not in PROSE and any(map(commanded, COMMAND.finditer(text))):
        return True
    if kind in PROSE and any(not hit["weak"] and like_a_key(hit["value"].rstrip(".,;:)")) for hit in SAID.finditer(text)):
        return True
    if kind in PROSE and any(not hit["weak"] and hit["value"].lower() not in FORMATS | TALK for hit in UNDER.finditer(text)):
        return True
    if kind in PROSE and any(not hit["weak"] and not TALK & set(hit["value"].lower().split()) for hit in PHRASE.finditer(text)):
        return True
    if any(not asked_for((hit["plist"] or hit["tag"] or hit["block"] or hit["setting"]).strip()) for hit in TAGGED.finditer(text)):
        return True
    if kind in PROSE and any(not asked_for(hit["value"]) and (like_a_key(hit["value"]) and hit["word"].lower() != "pass" if hit["weak"] else hit["value"].lower() not in FORMATS and not re.fullmatch(r"[-:]+", hit["value"])) for hit in TABLE.finditer(text)):
        return True
    for hit in NAMED.finditer(text):
        rest, word = text[hit.end():hit.end() + 400], hit["word"].lower()
        rest = re.sub(r"""^(["'])\1\1\s{0,99}""", r"\1", rest)  # three of them
        quoted = re.match(r"""(?P<away>\\{1,3})(?P<q>["'`])(?P<value>(?:(?!(?P=away)(?P=q)).){0,390})|(?P<Q>["'`])(?P<Value>(?:\\.|(?!(?P=Q))[^\\]){0,390})""", rest, re.S)
        weak = hit["weak"] and bare(text, hit.start())
        if quoted and kind in CODE and closes(text, hit.start(), hit.end()):
            continue
        if quoted:
            value = (quoted["value"] or quoted["Value"] or "").strip()
            if not EMPTY.fullmatch(value) and not (weak and re.search(r"\s", value)) and not (word == "pw" and kind in CODE and not like_a_key(value)):  # "secret": "The well is deep" is a story
                return True
            continue
        if re.search(r"\n[^:=]*$", hit[0]):  # nothing on its own line
            continue
        if hit["tag"]:
            rest = rest.lstrip()
        before = re.split(r"\n", text[max(0, hit.start() - 200):hit.start()])[-1]
        number = re.match(r"\d+(?=\s{0,99}(?:[,;}\])<\"'*`#/\n]|$))", rest)
        if number:
            if not (word == "pw" and kind in CODE) and not counted(word, len(number[0]), hit["weak"], kind, not before.strip() and hit["word"].isupper()):
                return True
            continue
        if (hit[0][-1:].isspace() and NOTE.fullmatch(re.split(r"\n", rest, maxsplit=1)[0])) or EMPTY.fullmatch(re.split(r"\n|[ \t][#;]", rest, maxsplit=1)[0].strip().strip(",;\"'")):
            continue
        value = re.split(r"\n|</|[ \t][#;]|[,;}\])]*[ \t]*(?:\n|$)", rest, maxsplit=1)[0].strip().strip("*`").strip()
        if EMPTY.fullmatch(value):
            continue
        if kind in CODE:  # Token = ReadToken() only looks it up
            if re.fullmatch(r"[ \t]*(?:export[ \t]+)?[\w.-]*", before) and re.fullmatch(r"[\w+/=-]{16,}", value) and re.search(r"\d", value):
                return True
            if re.match(r"\s*(?:#|//|\*|/\*|<!--)", before) and not re.search(r"\s", value) and value.lower() not in FORMATS and (not hit["weak"] or re.search(r"\d", value)):  # noted beside the code
                return True
        elif kind in PROSE:
            if not re.search(r"\s", value) and (not hit["weak"] or re.search(r"\d", value)):
                return True
        elif not (weak and re.search(r"\s", value) and not any(map(like_a_key, value.split()[:3]))):
            return True
    return False


def in_code(text):
    """Any text in quotes that belongs to a name: behind it in the same statement, whatever stands between, or together with it in one text."""
    ends = 0
    for hit in WORD.finditer(text):
        if hit.start() < ends:
            continue
        begin = max(text.rfind("\n", 0, hit.start()), hit.start() - 400) + 1
        end = text.find("\n", hit.end())
        line = text[begin:min(end if end >= 0 else len(text), hit.end() + 600)]
        while end >= 0 and end - begin < 1200 and (re.search(r"[=(\[{,\\`+|:?]\s*$|=>\s*$|@[\"']\s*$|@[\"']\n(?:(?!\n[\"']@)[\s\S]){0,1000}$|\"\"\"[^\"]*$|'''[^']*$|\b(?:or|return)\s*$", line) or re.fullmatch(r"\\?[\"'][)\]\s]*", line[hit.end() - begin:])):
            last, end = end, text.find("\n", end + 1)  # goes on below
            line = text[begin:min(end if end >= 0 else len(text), last + 600)]
            if end < 0 or text[last + 1:end].strip() == "":
                break
        ends = begin + len(line)
        if in_line(line):
            return True
    return False


def in_line(line):
    strings = [(one.start(), one.end(), next(part for part in one.groups() if part is not None)) for one in STRING.finditer(line)]
    for start, end, inner in strings:  # "Server=x;Password=abc"
        for hit in TELLS.finditer(inner):
            value = hit["value"]
            if not FILLED.match(value) and not asked_for(value) and (like_a_key(value) or (hit["op"] == "=" and len(value) >= (5 if hit["weak"] else 1) and not value.startswith("=")) or (hit["op"] == ":" and not hit["weak"] and re.search(r"\d", value))):
                return True
        hit = CONSOLE.match(inner)
        if hit and not hit["weak"] and not FILLED.match(hit["value"]) and like_a_key(hit["value"]):
            return True
    for hit in WORD.finditer(line):
        around = next((one for one in strings if one[0] < hit.start() < one[1]), None)
        if around and (re.search(r"[^\w.:$/\\-]", around[2]) or len(re.findall(r"[/\\]+", around[2])) > 1 or re.search(r"(?i)(?:\btype[\"']?\s{0,3}[:=]|\?)[\s{]{0,3}$", line[max(0, around[0] - 12):around[0]])):
            continue  # "Wrong password for you" is talk, "a/secret/place" a folder, type="password" a field on a page
        at = around[1] if around else hit.end()
        tail = re.match(r"\w{0,30}", line[hit.end():])[0]
        plain = not tail or (around and hit.end() >= around[1] - 1)  # nothing more in the name behind the word
        weak = bool(hit["weak"]) or hit["word"].lower() == "pw"
        depth, now, given, more = int(bool(around) and line[at:at + 1] == "]"), at, False, False  # settings["password"] = ...
        for start, end, inner in [one for one in strings if one[0] >= at][:6]:  # its value isn't further away
            gap = line[now:start]
            for sign in re.finditer(r"[()\[\]{};]|,(?=\s{0,9}[\"']?[\w.-]{1,60}[\"']?\s{0,3}[:=](?!=))|(?<![=!<>+*/-])=(?![=>])", gap):
                depth += 1 if sign[0] in "([{" else -1 if sign[0] in ")]}" else 0
                given = given or (sign[0] == "=" and not more)
                more = more or sign[0] == ","
                if (sign[0] in ";," and depth <= 0 and (given or sign[0] == ";" or ":" in line[at:now + sign.start()][:3])) or depth < 0:
                    break
            else:
                now, value, before = end, inner.strip(), line[max(0, start - 80):start]
                if not value or EMPTY.fullmatch(value) or FILLED.fullmatch(value) or re.match(r"\s{0,3}[\"'`]?\s{0,3}(?::|=(?![=>]))", line[end:end + 4]) and "," in gap:
                    continue
                if LOOKS_UP.search(before) or ASIDE.search(before) or value.lower() in FORMATS:
                    continue
                if like_a_key(value) and (not weak or (plain and re.fullmatch(r"[\w.+/=$!@#%^&*~-]+", value))):
                    return True
                if re.search(r"(?<!\?)\?(?![?.:=])", line[at:start]):  # Password ? "locked" : "open"
                    continue
                if plain and (not weak or (given and not more and not around)) and not re.search(r"\s", value) and not (WORD.search(value) and not re.search(r"\d", value)):
                    return True
                continue
            break
    return False


def gives_away(text, kind=""):
    """kind: the file's ending."""
    text = re.sub(r"\r\n?|[\x0b\x0c\x85\u2028\u2029]", "\n", text).translate(SAME)
    text = SPELLED.sub(lambda hit: {'"': '\\"', "\\": "\\\\"}.get(chr(int(hit[1], 16)), chr(int(hit[1], 16))), text)
    text = PICTURE.sub("", text.lstrip("\ufeff").replace("<![CDATA[", ""))
    if INSIDE.search(text) or SIGNED.search(text) or any(not asked_for(next(filter(None, hit.groups()))) for hit in SIGN_IN.finditer(text)):
        return True
    small = text.lower()
    if not any(one in small for one in STEMS):
        return False
    plain = ASIDE_NOTE.sub("", text)
    if any(in_words(one, kind) or (kind in CODE and in_code(one)) for one in ([text] if plain == text else [text, plain])) or (in_table(text) if kind in (".csv", ".tsv") else kind not in CODE and in_drawn_table(text)):
        return True
    return kind not in CODE and in_parsed(text)


def in_parsed(text):
    if text.lstrip()[:1] not in ("{", "["):
        return False
    try:
        return in_json(json.loads(text))
    except (ValueError, RecursionError):
        return False


def words(data):
    """The text in a file, or None for a picture, a sound or a program. Windows writes text down in several ways, and not every file says which."""
    if data[:4] in (b"\xff\xfe\0\0", b"\0\0\xfe\xff"):
        return data.decode("utf-32", "replace")
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace")
    signs = bytes(set(range(32)) - {9, 10, 12, 13, 27}) + b"\x7f"
    if b"\0" in data:
        for how in ("utf-32-le", "utf-32-be", "utf-16-le", "utf-16-be"):  # Russian or Chinese words have few zeros in them
            try:
                text = data[:len(data) // 4 * 4 if "32" in how else len(data) & ~1].decode(how)
            except UnicodeDecodeError:
                continue
            some = text[:20000]
            if sum(one.isprintable() or one.isspace() for one in some) >= 0.98 * len(some) and sum(one < "\x7f" for one in some) * 20 >= len(some):
                return text
    left = data.replace(b"\0", b"")
    if len(left) - len(left.translate(None, signs)) > len(left) // 50 or len(left) * 8 < len(data):
        return None
    return left.decode("utf-8", "replace")


def holds_key(data, kind="", blobs=False):
    """blobs: also look at the words inside a file that isn't text."""
    text = words(data)
    if text is not None:
        return gives_away(text, kind)
    left = data.replace(b"\0", b"")
    return bool(INSIDE.search(left.decode("latin-1"))) or (blobs and gives_away("\n".join(one.decode() for one in re.findall(rb"[\t -~]{5,}", left)), ""))
