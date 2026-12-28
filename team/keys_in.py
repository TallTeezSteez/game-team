#!/usr/bin/env python3
"""Is there a key, a code or a password in this text? One answer for everything that leaves a PC: the second copy and the launcher's packages.

    from keys_in import gives_away
    gives_away(text, ".json")

Rather one file too many than one key: whoever asks names the file, and a person looks at it. Nothing in here ever shows the value it found.
"""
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
          r"|passw(?:or)?ds?|passwort|passphrase|passcode|pwd|credentials?|(?<![a-z])(?:db|user|admin|root|smtp|ftp|mysql|pg|postgres)[_.-]?pass")
WEAK = r"token|secret|(?<![a-z])pass"
NAME = rf"(?P<word>{STRONG}|(?P<weak>{WEAK}))(?:[_-]?\d{{1,4}}|[_-](?:prod|production|live|dev|test|main|value|id|string|text|hash|b64|base64)){{0,2}}"
QUOTE = r"(?:\\?[\"'`]|\*\*)?"
# api_key = ..., "api_key": ..., <api_key>..., name="api_key" value="...", - name: API_KEY / value: ...
NAMED = re.compile(rf"(?i){NAME}{QUOTE}(?:\]?\s{{0,9}}(?:[:=]|=>|:=)\s{{0,9}}(?:\*\*[ \t]{{0,3}})?[\[(]?\s{{0,9}}|(?P<tag>>)|\s{{0,9}},?\s{{1,40}}[\"']?value[\"']?\s{{0,3}}[:=]\s{{0,3}}|,[\"']value[\"']\s{{0,3}}:\s{{0,3}})")
TURNED = re.compile(rf"(?i)\bvalue\s{{0,3}}=\s{{0,3}}[\"'](?P<value>[^\"'<>]{{1,200}})[\"']\s{{1,9}}(?:key|name)\s{{0,3}}=\s{{0,3}}[\"'][\w.: -]{{0,60}}?{NAME}[\"']")
# tool --password ..., setx API_KEY ..., ENV API_KEY ...
SPOKEN = re.compile(rf"(?i)(?:(?<![\w-])--?[\w-]{{0,30}}?|\b(?:setx?|env)[ \t]{{1,9}}\w{{0,30}}?){NAME}[\"']?[ \t]{{1,9}}[\"']?(?P<value>[^\s\"'-][^\s\"']{{0,200}})")
# What isn't a key yet: a place where one is filled in, or nothing
EMPTY = re.compile(r"(?i)\$\{\{.*\}\}|\$\{[^{}]*\}|\$\([^()]*\)|\{\{.*\}\}|\{[\w.]*\}|<[^<>]*>|%\w+%|\*+|\.{3}|null|none|nil|true|false|yes|no|undefined|~|[{\[(]*|[#;]\s.*|//\s.*")
CODE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".cs", ".cpp", ".cc", ".c", ".h", ".hpp", ".inl", ".java", ".kt", ".go", ".rs", ".lua",
        ".rb", ".php", ".swift", ".gd", ".ps1", ".psm1", ".usf", ".ush", ".hlsl", ".glsl", ".css", ".html"}
PROSE = {".md", ".txt", ".rst"}


def counted(word, digits, weak, kind, alone):
    """All digits. A key can be that, also a short one. What a game counts isn't: "secretKeys": 3, an enum's SecretKey = 3, a parser's token = 4."""
    item = re.match(r"(?:secret|access)[_.-]?key", word)
    if item and (word.endswith("s") or kind in CODE):
        return digits < (4 if word.endswith("s") else 3)
    return bool(weak and kind in CODE and digits < 4 and not alone)


def gives_away(text, kind=""):
    """kind: the file's ending. In code only what stands in quotes, a number, or what is alone on its line, is one."""
    if INSIDE.search(text) or SIGNED.search(text):
        return True
    text = text.replace("<![CDATA[", "")
    if any(not EMPTY.fullmatch(hit["value"]) for hit in TURNED.finditer(text)):
        return True
    if kind not in PROSE and kind not in CODE and any(not EMPTY.fullmatch(hit["value"]) for hit in SPOKEN.finditer(text)):
        return True
    for hit in NAMED.finditer(text):
        rest, word = text[hit.end():hit.end() + 400], hit["word"].lower()
        quoted = re.match(r"""\\?(["'`])((?:(?!\\?\1).){0,398})""", rest, re.S)
        weak = hit["weak"] and not re.search(r"[A-Za-z0-9][_-]?$", text[max(0, hit.start() - 2):hit.start()])  # just "token", not "myToken"
        if quoted:
            value = quoted[2].strip()
            if not EMPTY.fullmatch(value) and not (weak and re.search(r"\s", value)):  # "secret": "The well is deep" is a story
                return True
            continue
        if re.search(r"[\r\n][^:=]*$", hit[0]):  # nothing on its own line
            continue
        if hit["tag"]:
            rest = rest.lstrip()
        before = re.split(r"[\r\n]", text[max(0, hit.start() - 200):hit.start()])[-1]
        number = re.match(r"\d+(?=\s{0,99}(?:[,;}\])<\"'*`#/\r\n]|$))", rest)
        if number:
            if not counted(word, len(number[0]), hit["weak"], kind, not before.strip() and hit["word"].isupper()):
                return True
            continue
        value = re.split(r"[\r\n]|</|[ \t][#;]|[,;}\])]*[ \t]*(?:[\r\n]|$)", rest, maxsplit=1)[0].strip().strip("*`").strip()
        if EMPTY.fullmatch(value):
            continue
        if kind in CODE:  # Token = ReadToken() only looks it up
            if re.fullmatch(r"[ \t]*(?:export[ \t]+)?[\w.-]*", before) and re.fullmatch(r"[\w+/=-]{16,}", value) and re.search(r"\d", value):
                return True
        elif kind in PROSE:
            if not re.search(r"\s", value) and (not hit["weak"] or re.search(r"\d", value)):
                return True
        elif not (weak and re.search(r"\s", value)):
            return True
    return False
