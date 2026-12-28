"""The second copy finds what GitHub doesn't have, never deletes, and never takes keys along."""
import io
import itertools
import os
import random
import struct
import sys
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from test_team import GameCase, git
import my_team
import keys_in
import second_copy


# Ways to write a password down. {n}: a name, {v}: the password
WAYS = {
        ".py": ['{n}: str = "{v}"', '{n}: Optional[str] = "{v}"', "{n}: str | None = '{v}'", '{n} = (\n    "{v}"\n)', '{n} = \\\n    "{v}"', '{n} = """{v}"""', '{n} = """\n{v}\n"""', '{n} = b"{v}"', '{n} = os.environ.get("X", "{v}")', '{n} = os.getenv("{n}") or "{v}"', 'def go(user, {n}="{v}"):', 'def go({n}: str = "{v}"):', 'login("sam", {n}="{v}")', 'run(["tool", "--{n}", "{v}"])', 'run("tool --{n}={v}")', 'parser.add_argument("--{n}", help="The one", default="{v}")', 'cfg["{n}"] = "{v}"', 'os.environ["{n}"] = "{v}"', 'os.environ.setdefault("{n}", "{v}")', 'db = connect("host=x;{n}={v}")', 'x = {{"user": "sam", "{n}": "{v}"}}', 'if {n} == "{v}":', 'self.{n}: str = "{v}"', '{n}: Final[str] = "{v}"', '{n} = SecretStr("{v}")', 'user, {n} = "sam", "{v}"', 'field({n}, "{v}")', '{n} = f"{v}"'],
        ".ts": ['const {n}: string = "{v}";', "private readonly {n}?: string = '{v}';", 'export const {n} = `{v}`;', '{{ {n}: "{v}" }}', 'const {n} = process.env.X ?? "{v}";', 'const {n} = process.env.X || "{v}";', 'set("{n}", "{v}")', 'headers: {{ "x-{n}": "{v}" }}', 'localStorage.setItem("{n}", "{v}");', 'fetch("https://x.example/a?{n}={v}")'],
        ".cs": ['public string {n} {{ get; set; }} = "{v}";', 'public const string {n} = "{v}";', 'private static readonly string {n} = @"{v}";', 'var c = new Client {{ {n} = "{v}" }};', 'new SqlConnection("Server=x;User=sa;{n}={v};")', 'string {n} => "{v}";', 'Set{n}("{v}");'],
        ".cpp": ['const char {n}[] = "{v}";', 'const char* {n} = "{v}";', 'std::string {n}{{"{v}"}};', 'std::string {n}("{v}");', '#define {n} "{v}"', 'const FString {n} = TEXT("{v}");', 'FString {n} = FString(TEXT("{v}"));', 'static constexpr std::string_view {n} = "{v}";', 'wchar_t {n}[32] = L"{v}";', 'UPROPERTY(Config) FString {n} = TEXT("{v}");'],
        ".ps1": ['tool.exe --{n} "{v}"', "tool.exe -{n} '{v}'", 'tool.exe --{n} {v}', '${n} = "{v}"', '[string]${n} = "{v}"', 'param([string]${n} = "{v}")', '$env:{n} = "{v}"', 'Start-Process x -ArgumentList "--{n}","{v}"', 'Start-Process x -ArgumentList "--{n} {v}"', '$s = ConvertTo-SecureString "{v}" -AsPlainText -Force', '${n} = @"\n{v}\n"@', '@{{ {n} = "{v}" }}', '[Environment]::SetEnvironmentVariable("{n}", "{v}")', 'tool --{n} `\n  "{v}"'],
        ".sh": ['tool --{n} "{v}"', 'tool --{n}="{v}"', "export {n}='{v}'", '{n}={v} ./run', 'curl -u sam:{v} https://x', 'tool --{n} \\\n  {v}', 'tool -{n} {v}'],
        ".bat": ['set "{n}={v}"', 'tool --{n} "{v}"', 'tool /{n}:{v}'],
        ".go": ['var {n} string = "{v}"', '{n} := "{v}"'], ".rs": ['const {n}: &str = "{v}";', "static {n}: &'static str = \"{v}\";", 'let {n} = String::from("{v}");'],
        ".java": ['private static final String {n} = "{v}";', 'props.setProperty("{n}", "{v}");'], ".kt": ['val {n}: String = "{v}"'], ".swift": ['let {n}: String = "{v}"'], ".gd": ['var {n} := "{v}"', 'const {n}: String = "{v}"'], ".lua": ['local {n} = "{v}"', '["{n}"] = "{v}"'], ".php": ["define('{n}', '{v}');","'{n}' => '{v}', "], ".rb": ['{n} = "{v}"', ':{n} => "{v}"'], ".html": ['<input type="hidden" name="{n}" value="{v}">', '<meta name="{n}" content="{v}">'],
        ".json": ['{{"{n}": "{v}"}}', '{{"{n}": ["{v}"]}}', '{{"args": ["--{n}", "{v}"]}}', '{{"args": ["--{n}={v}"]}}', '{{"a": [{{"key":"{n}","value":"{v}"}}]}}', '{{\n "{n}"\n :\n "{v}"}}', '{{"cmd":"tool --{n} \\"{v}\\""}}', '{{"inner":"{{\\"{n}\\":\\"{v}\\"}}"}}', '{{"{n}": "\\"{v}"}}', '{{"{n}": "\\\\{v}"}}', '{{"{n}": "\\u0022{v}"}}'],
        ".yaml": ['{n}: "{v}"', '{n}: |\n  {v}', '{n}: >-\n  {v}', '{n}:\n  {v}', 'args:\n  - --{n}\n  - {v}', 'args: ["--{n}", "{v}"]', '- {n}={v}', '? {n}\n: {v}', '{n}: !!str {v}', '{n}: &a {v}'],
        ".ini": ['{n}={v}', '{n} {v}', '{n} : {v}', '; {n}={v}', '{n}="{v}"'], ".conf": ['{n} {v}', '{n} "{v}";'], "": ['machine x login sam password {v}', '{n} {v}'], ".cfg": ['set {n} "{v}"', '{n} "{v}"'], ".csv": ['user,{n}\nsam,{v}'],
        ".xml": ['<{n}>{v}</{n}>', '<{n} value="{v}"/>', '<x {n}="{v}"/>', '<setting name="{n}"><value>{v}</value></setting>', '<key>{n}</key>\n<string>{v}</string>', '<setting name="{n}" serializeAs="String">\n<value>{v}</value>'],
        ".md": ['`--{n} {v}`', '{n} = {v}'], ".toml": ['{n} = """\n{v}"""', 'x = {{ {n} = "{v}" }}'],
}
# And some that stand alone
MORE = [
    ('.py', 'PASSWORDS = {{"sam": "{v}"}}'), ('.py', 'PASSWORDS = ["{v}"]'), ('.py', 'credentials = ("sam", "{v}")'), ('.py', 'auth = HTTPBasicAuth("sam", password="{v}")'), ('.py', 'client = Client(api_key="{v}", x=1)'),
    ('.py', 'password: Annotated[str, Field(min_length=1)] = "{v}"'), ('.py', 'class A:\n    api_key: str = Field(default="{v}")'), ('.py', 'password = ("Sword"\n   "{v}")'), ('.py', 'if not password:\n    password = "{v}"'),
    ('.py', 'os.putenv("DB_PASSWORD", "{v}")'), ('.py', "'password': '{v}'"), ('.py', '# password = {v}'), ('.py', 'password="{v}"if x else None'), ('.py', 'PASSWORD: str\nPASSWORD = "{v}"'),
    ('.py', 'password, user = "{v}", "sam"'), ('.py', 'password = str("{v}")'), ('.py', 'password = base64.b64decode("{v}")'), ('.py', 'password = "{v}".strip()'), ('.py', 'x.password = r"{v}"'),
    ('.ps1', '$Password = ConvertTo-SecureString -String "{v}" -AsPlainText -Force'), ('.ps1', "$cred = New-Object PSCredential('sam', (ConvertTo-SecureString '{v}' -AsPlainText -Force))"), ('.ps1', 'tool.exe --password:"{v}"'),
    ('.ps1', 'tool.exe /password "{v}"'), ('.ps1', '& tool @("--password", "{v}")'), ('.ps1', '$args = @{{ Password = "{v}" }}'), ('.ps1', '$env:API_KEY="{v}"; tool'), ('.ps1', 'tool.exe --password "{v}" --user sam'),
    ('.ps1', 'tool.exe --password="{v}"'), ('.ps1', 'Set-Item env:API_KEY "{v}"'), ('.ps1', '[string]\n$Password = "{v}"'), ('.ps1', 'param(\n  [Parameter(Mandatory=$false)]\n  [string]$Password = "{v}"\n)'),
    ('.json', '{{"password":"\\"{v}\\""}}'), ('.json', '{{"password":"\'{v}"}}'), ('.json', '{{"password":" {v}"}}'), ('.json', '{{"password":\n\n"{v}"}}'), ('.json', '{{"p\\u0061ssword":"{v}"}}'),
    ('.json', '{{"credentials":{{"user":"sam","value":"{v}"}}}}'), ('.json', '{{"password":{{"value":"{v}"}}}}'), ('.json', '{{"password":{{"text":"{v}","x":1}}}}'), ('.json', '// note\n{{"password":"\\"{v}"}}'),
    ('.json', '{{"password":"\\t{v}"}}'), ('.json', '{{"passwords":{{"sam":"{v}"}}}}'), ('.json', '{{"password":"\\n{v}"}}'), ('.json', '{{"password":"#{v}"}}'), ('.json', '{{"password":"{{{v}"}}'),
    ('.json', '{{"password":"null{v}"}}'), ('.json', '{{"password":"; {v}"}}'), ('.json', '{{"password":"// {v}"}}'), ('.json', '{{"password":"<{v}>"}}'), ('.ini', 'password=# {v}'), ('.ini', "password = '{v}'"),
    ('.ini', 'password\t=\t{v}'), ('.ini', 'password="\\"{v}"'), ('.ini', 'Password=<{v}>'), ('.ini', '\npassword=\n  {v}'), ('.ini', '+Password="{v}"'), ('.ini', 'Login=(User="sam",Password="{v}")'),
    ('.yaml', 'password: "\\"{v}"'), ('.yaml', "password: '''{v}'"), ('.yaml', 'db: {{user: sam, password: {v}}}'), ('.yaml', 'password: # note\n  {v}'), ('.yaml', 'password: "{v}" # x'), ('.yaml', 'password:\n  - {v}'),
    ('.yaml', 'passwords:\n  sam: {v}'), ('.xml', '<password type="text">{v}</password>'), ('.xml', '<x password = "{v}" />'), ('.xml', '<add key="Db" connectionString="Server=x;Pwd={v}"/>'),
    ('.cs', '[DllImport("x")] static string password="{v}";'), ('.cs', 'var password = $"{v}";'), ('.cs', 'var password = """\n{v}\n""";'), ('.cs', 'Password: "{v}"'), ('.cpp', 'static const char* const kApiKey = "{v}";'),
    ('.cpp', 'TEXT("Password={v}")'), ('.cpp', 'auto Password = FString{{TEXT("{v}")}};'), ('.cpp', 'Options += TEXT("?Password={v}");'), ('.cpp', "char password[] = {{'S','w','9'}};"), ('.js', "const password = '{v}'"),
    ('.js', 'password: () => "{v}"'), ('.js', 'process.env.API_KEY ||= "{v}"'), ('.js', 'const [user, password] = ["sam", "{v}"]'), ('.js', '{{apiKey:`{v}`}}'), ('.js', 'export default {{ password /* x */ : "{v}" }}'),
    ('.js', 'let password /*: string */ = "{v}"'), ('.sh', 'PGPASSWORD="{v}" psql'), ('.sh', 'mysql -u sam -p{v}'), ('.sh', 'curl -H "X-Api-Key: {v}" x'), ('.bat', 'set password={v}\r\ntool'),
    ('.bat', 'tool.exe --password ^\r\n "{v}"'), ('.txt', 'Password:\n{v}'), ('.txt', 'my password is {v}'), ('.md', 'Password: `{v}`'), ('.md', '**Password** {v}'), ('', 'password={v}'), ('.log', 'login with password {v}'),
    ('.properties', 'db.password={v}'), ('.reg', '"Password"="{v}"'), ('.sql', "CREATE USER sam WITH PASSWORD '{v}';"), ('.sql', "IDENTIFIED BY '{v}'"), ('.vbs', 'password = "{v}"'),
    ('.tf', 'variable "password" {{\n default = "{v}"\n}}'), ('.cs', 'optionsBuilder.UseSqlServer(@"Server=x;Password={v}");')
]


class SecondCopy(GameCase):
    def setUp(self):
        super().setUp()
        self.home = self.game.parent / "home server"
        self.film = self.game.parent / "film"
        for folder in (self.home, self.film):
            folder.mkdir()
        self.settings(self.home, self.film)
        self.put(".gitignore", "Saved/\n*.blend\n.env\n__pycache__/\n")
        self.put("Game.uproject", "{}")
        self.put("Source/ship.cpp", "old")
        git(self.game, "add", "-A")
        git(self.game, "commit", "-m", "start")
        git(self.game, "update-ref", "refs/remotes/origin/main", "HEAD")

    def settings(self, home, film="none"):
        self.put(my_team.PAGE, f"| Second copy | {home} | |\n| Also copy | {film} | |\n")

    def run_it(self, *args):
        """(what it said, how it ended)"""
        here = Path.cwd()
        os.chdir(self.game)
        try:
            with redirect_stdout(io.StringIO()) as said, mock.patch.object(sys, "argv", ["second_copy.py", *args]):
                try:
                    second_copy.main()
                    ended = 0
                except SystemExit as stop:
                    ended = stop.code
            return said.getvalue(), ended
        finally:
            os.chdir(here)

    def there(self):
        return sorted(p.relative_to(self.home).as_posix().split("/", 2)[2] for p in self.home.rglob("*") if p.is_file() and p.name != second_copy.RECORD)

    def test_it_finds_changed_new_ignored_and_filmed_files(self):
        self.put("Source/ship.cpp", "new")
        self.put("Notes/idea.txt", "x")
        self.put("Art/hat.blend", "x")
        self.put("Saved/Runs/film.mp4", "x")
        self.put(".cache/old.blend", "x")
        (self.film / "take 1.mov").write_text("x")
        said, ended = self.run_it()
        self.assertEqual((ended, self.there()), (0, []))
        self.assertIn("Without a second copy: 4,", said)
        self.assertIn("Nothing was copied", said)
        said, ended = self.run_it("--copy")
        self.assertEqual(ended, 0, said)
        self.assertEqual([place.split("/", 1)[1] for place in self.there()], ["take 1.mov", "Art/hat.blend", "Notes/idea.txt", "Source/ship.cpp"])
        self.assertIn("Without a second copy: 0,", self.run_it()[0])

    def test_a_replaced_file_moves_to_older_and_a_deleted_one_stays(self):
        self.put("Art/hat.blend", "first")
        self.put("Art/gone.blend", "still wanted")
        self.run_it("--copy")
        self.put("Art/hat.blend", "second one")
        (self.game / "Art/gone.blend").unlink()
        self.run_it("--copy")
        texts = {p.read_text() for p in self.home.rglob("*.blend")}
        self.assertEqual(texts, {"first", "second one", "still wanted"})
        self.assertTrue(any("/older/" in p.as_posix() and p.read_text() == "first" for p in self.home.rglob("hat.blend")))

    def test_keys_stay_home_and_a_secret_door_goes_along(self):
        kept = ("Art/SecretDoor.blend", "Art/keyframes.json", "Art/monkey.txt", "Notes/plan.txt")
        for name in (".env.local", "server.pem", "passwords.txt", "api-key.txt", "keys.json", ".npmrc", "ApiKey.cs", ".ssh/config", *kept):
            self.put(name, "x")
        self.put("Notes/how to sign in.txt", "use github_pat_" + "a" * 40)
        said, _ = self.run_it("--copy")
        self.assertEqual([place.split("/", 1)[1] for place in self.there()], sorted(kept))
        self.assertIn("passwords.txt", said)
        self.assertIn("how to sign in.txt", said)

    def test_a_key_folder_or_a_key_in_any_settings_file_stays_home(self):
        docker = self.game.parent / ".docker"
        docker.mkdir()
        (docker / "config.json").write_text('{"auths": {"example.com": {"auth": "ZHVtbXk6ZHVtbXk="}}}')
        self.settings(self.home, docker)
        for name, words in (("Config/settings.json", '{"api_key": "abcdefgh12345678"}'), ("Config/live.ini", "ClientSecret=abcdefgh12345678\n"),
                            ("Config/a.yaml", "password: 'hunter2hunter2'"), ("Config/b.json", '{"auth": "ZHVtbXk6ZHVtbXk="}')):
            self.put(name, words)
        kept = {"Source/door.cpp": 'const FString Token = ReadToken();\nif (Password == Typed) Open("secret door");', "Config/game.ini": "KeyColor=Red\nTokens=12\n"}
        for name, words in kept.items():
            self.put(name, words)
        said, _ = self.run_it("--copy")
        self.assertEqual([place.split("/", 1)[1] for place in self.there()], [".team/my-team.md", *sorted(kept)])
        self.assertIn("settings.json", said)

    def test_what_is_a_key_and_what_only_sounds_like_one(self):
        """Short keys, keys with signs in them, keys in any kind of settings file. A story, an empty place and code that looks one up stay."""
        for text, kind in (('{"api_key": "abc1234"}', ".json"), ('{"password": "abc$def$ghi$jkl"}', ".json"), ("password=pa$$word\n", ".ini"), ("- password: hunter2\n", ".md"),
                           ('{"password": 12345678}', ".json"), ("<password>abc123</password>", ".xml"), ('<add key="ApiKey" value="abc1234"/>', ".config"),
                           ('{\\"password\\":\\"abc\\"}', ".json"), ("db: postgres://sam:pw1@host/x", ".yaml"), ('string ApiKey = "abc1234";', ".cs"),
                           ("password: correct horse battery", ".yaml"), ('{"token": "abc1234"}', ".json"), ("Authorization: Bearer abcdefghijkl123", ".txt"),
                           ("API_KEY=12345\n", ".ini"), ('{"api_key":12345}', ".json"), ('{"api_key": 12345, "user": 1}', ".json"), ("client_secret: 987 # mine", ".yaml"), ("TOKEN=12345678", ".ini"),
                           ("<apiKey>12345</apiKey>", ".xml"), ("module.exports = {apiKey: 12345}", ".js"), ('{"password":1234,"x":1}', ".json"), ("API key: 12345", ".md")):
            self.assertTrue(keys_in.gives_away(text, kind), text)
        for text, kind in (('{"secret": "The well is deep"}', ".json"), ('{"api_key": "${API_KEY}"}', ".json"), ("token: ${{ secrets.X }}", ".yml"), ("password: \nuser: x", ".yaml"),
                           ('{"password": ""}', ".json"), ('{"maxTokens": 4096}', ".json"), ('{"secretKeys": 3}', ".json"), ("if (Token == 3) return;", ".cs"), ("password=  # fill it in", ".ini"), ("url: https://sam:${PASS}@host/x", ".yaml"), ("enum Item { SecretKey = 3, Lamp = 4 }", ".cs"), ("Password: ask the owner", ".md"), ("Password: 3 tries and the door locks", ".md"), ("token: coin", ".md"),
                           ('password = input("Type it")', ".py"), ('api_key = os.environ["X"]', ".py"), ("see https://example.com:8080/a", ".md")):
            self.assertFalse(keys_in.gives_away(text, kind), text)

    def test_no_way_to_write_a_key_gets_through(self):
        """Every name with every value, in every way a file has to write them."""
        ways = {".json": ('{{"{0}": "{1}"}}', '{{"{0}":"{1}","x":1}}', '{{"env": [{{"name": "{0}", "value": "{1}"}}]}}'), ".ini": ("{0}={1}", "{0} = {1}", "[x]\n{0}={1} ; mine\ny=2", "{0}: {1}"), ".env": ("export {0}={1}",),
                ".yaml": ("{0}: {1}", "a:\n  {0}: '{1}'\n", "- name: {0}\n  value: {1}\n"), ".toml": ('{0} = "{1}"',), ".py": ('{0} = "{1}"', "d = dict({0}='{1}')", 'd["{0}"] = "{1}"'), ".cs": ('string {0} = "{1}";',),
                ".xml": ("<{0}>{1}</{0}>", "<{0}>\n  {1}\n</{0}>", "<{0}><![CDATA[{1}]]></{0}>", '<add key="{0}" value="{1}"/>', '<add value="{1}" key="{0}"/>'), ".cmd": ("set {0}={1}", "setx {0} {1}", "tool --{0} {1}"), ".md": ("- {0}: {1}", "**{0}:** {1}")}
        names = ("API_KEY", "apiKey", "api-key", "password", "Passwd", "PWD", "DB_PASS", "client_secret", "accessToken", "bot_token", "SECRET_KEY", "API_KEY_2", "GAME_API_KEY_PROD")
        for value in ("7", "123", "12345", "abc", "$ecret", "$9x!", "p#ss", "x{y", "%41b", "a-b_c", "correct-horse"):
            for kind, forms in ways.items():
                for form in forms:
                    for name in names:
                        if kind == ".cs" and "-" in name:
                            continue
                        self.assertTrue(keys_in.gives_away(form.format(name, value), kind), (kind, form.format(name, value)))
        for text, kind in (("API_KEY=123", ".py"), ("token=12345", ".ini"), ("TOKEN=7", ".ini"), ("api_key=7", ".ini"), ('{"token":123}', ".json"), ("TOKEN = 123", ".py"), ("const apiKey = 7;", ".js"),
                           ("url=https://sam:$ecret@host/x", ".ini"), ("url=https://sam:p(w@host/x", ".ini"), ("Authorization: Basic c2FtOnB3", ".txt")):
            self.assertTrue(keys_in.gives_away(text, kind), text)

    def test_a_value_behind_a_name_counts_whatever_stands_between_them(self):
        """Codex got three through here: a name with its type, a script's --password, and a password that starts with a quotation mark."""
        for kind, form in ((kind, form) for kind, some in WAYS.items() for form in some):
            for name in ("API_KEY", "password", "clientSecret", "DbPassword", "AUTH_TOKEN"):
                for value in ("DemoCredentialsAbc123", "TestOnly_Example123!", "swordfish", "correct-horse"):
                    self.assertTrue(keys_in.gives_away(form.format(n=name, v=value), kind), (kind, form.format(n=name, v=value)))
        for kind, form in MORE:
            self.assertTrue(keys_in.gives_away(form.format(v="Swordfish_Example9!"), kind), (kind, form))
        for name in ("token", "secret"):
            for kind, form in ((kind, form) for kind, some in WAYS.items() for form in some):
                self.assertTrue(keys_in.gives_away(form.format(n=name, v="DemoCredentialsAbc123"), kind), (kind, form.format(n=name, v="DemoCredentialsAbc123")))

    def test_a_comment_or_another_command_beside_it_changes_nothing(self):
        """A server's settings with "// admin only" behind the password went along. So every form is tried again with things around it."""
        notes = {**dict.fromkeys((".py", ".sh", ".rb", ".yaml", ".toml", ".ps1", ".gd"), ("# admin only",)), **dict.fromkeys((".ini", ".cfg", ".conf", ""), ("# admin only", "// don't share", "; admin only")),
                 **dict.fromkeys((".ts", ".cs", ".cpp", ".go", ".rs", ".java", ".kt", ".swift", ".php", ".json"), ("// don't share", "/* admin only */")), ".lua": ("-- admin only",), ".bat": ("& rem admin only",), ".xml": ("<!-- admin only -->",)}
        for kind, forms in WAYS.items():
            for form in forms:
                for name, value in (("rcon_password", "DemoRiver2026!"), ("API_KEY", "swordfish")):
                    text = form.format(n=name, v=value)
                    around = [text.replace("\n", "\r\n") + "\r\n", "x = 1\n" + text + "\ny = 2\n", *([] if '@"' in text else ["\n".join("    " + line for line in text.split("\n"))]),
                              *([text + space + note for note in notes.get(kind, ()) for space in (" ", "\t", "  ")] if '"""' not in text and "|" not in text and ">-" not in text and "@" not in text else [])]
                    if kind in (".cfg", ".conf", ".ini", ""):
                        around += [f"seta {text}", f"+{text}", f"exec x; {text}", f'sv_name "River"; {text}; sv_max 8', text + ";"]
                    for one in around:
                        self.assertTrue(keys_in.gives_away(one, kind), (kind, one))
        for text, kind in (("user, password\nsam, correct horse battery", ".csv"), ('"user"; "password"\n"sam"; "swordfish"', ".csv"), ("Password: correct horse battery", ".txt"), ("- **Admin password:** correct horse battery staple", ".md"),
                           ('rcon_password "correct horse battery" // admin only', ".cfg"), ('{"p\\u0061ssword": "swordfish"} // mine', ".json")):
            self.assertTrue(keys_in.gives_away(text, kind), text)
        for text, kind in (("sep=;\r\nuser;password\r\nsam;swordfish\r\n", ".csv"), ("Password: Blue Horse $2026!", ".txt"), ("Password:\r\nswordfish\r\n", ".txt"), ("# rcon_password swordfish\r\nsv_max 8", ".cfg"), ("# password = swordfish\n", ".py")):
            self.assertTrue(keys_in.gives_away(text, kind), text)
        # as games really write them
        for text, kind in (('hostname = "River";\npasswordAdmin = "lake";  // DayZ, Arma', ".cfg"), ('"rcon_password"\t\t"lake"', ".vdf"), ("sv_setsteamaccount 0123456789ABCDEF // mine", ".cfg"), ("ServerPass=lake", ".ini"), ("RconPass = lake", ".ini"),
                           ("[/Script/Engine.GameSession]\nAdminPassword=lake", ".ini"), ("Server.exe Map?listen?ServerPassword=lake?ServerAdminPassword=sea -log", ".bat"), ("Server.exe +rcon_password lake +map x", ".bat"), ("rcon.password=lake", ".properties"),
                           ('<property name="ServerPassword"\t\t\tvalue="lake"/>  <!-- to join -->', ".xml"), ('set steam_webApiKey "ABCDEF0123"', ".cfg"), ("environment:\n  RCON_PASSWORD: lake  # mine", ".yml"), ('game.ConsoleCommand("rcon_password DemoRiver2026!\\n")', ".lua")):
            self.assertTrue(keys_in.gives_away(text, kind), text)
        for text, kind in (('<property name="ServerPassword" value=""/>  <!-- to join -->', ".xml"), ("bUsePassword=False\nPasswordAttempts=3\nRenderPass=Base\nMaxKeys=4\nJumpKey=Space", ".ini"), ("rcon.password=\nenable-rcon=false", ".properties"),
                           ("; the admin password is asked for at the start\nsv_max 8 // players", ".cfg"), ('rcon_password "" // fill it in', ".cfg"), ("rcon_password // none yet", ".cfg"), ("Key,SourceString\nmenu.password,Password\nmenu.go,Go on", ".csv"),
                           ("Password: at least ten characters", ".txt")):
            self.assertFalse(keys_in.gives_away(text, kind), text)

    def test_a_table_with_a_password_column_is_found_whatever_else_is_in_it(self):
        """A list inside a cell can hold more of another sign than the table has of its own. And not every table is a .csv."""
        for sign, inside in itertools.permutations(",;\t|", 2):
            for ends in ("\n", "\r\n"):
                text = ends.join((sign.join(("user", "password", "roles")), sign.join(("sam", "Lake2026!", inside.join("owner admin player host local moderator".split()))))) + ends
                for kind in (".csv", ".tsv", ".txt", ".md", ".log"):
                    self.assertTrue(keys_in.gives_away(text, kind), (kind, text))
        self.assertTrue(keys_in.gives_away("# Server\n\n| user | password |\n|---|---|\n| sam | `Lake2026!` |\n", ".md"))
        for text in ("| Field | Password |\n|---|---|\n| Length | 8-20 |\n| Rule | at least 12 |\n", "name, password\nasked for, when it starts\n"):
            self.assertFalse(keys_in.gives_away(text, ".md"), text)

    def test_several_things_at_once_change_nothing_either(self):
        """Windows line ends and a comment, each alone, were fine. Together they weren't. So: everything mixed by chance, the same chance every time."""
        chance = random.Random(2026)
        note = {".ini": "// admin only", ".cfg": "# don't share", ".conf": '; the "real" one', "": "// see http://a/b", ".yaml": "# admin only", ".sh": "# = mine", ".cs": "// admin only", ".cpp": "/* don't share */", ".ts": "// admin only", ".xml": "<!-- admin only -->"}
        forms = [(kind, form) for kind, some in WAYS.items() if kind not in (".csv", ".md") for form in some if '"\"\"' not in form and "@" not in form and "|\n" not in form and ">-" not in form]
        for _ in range(6000):
            kind, form = chance.choice(forms)
            text = form.format(n=chance.choice(("rcon_password", "PASSWORD", "ServerPassword", "AdminPass", "apiKey", "CLIENT_SECRET", "passwordAdmin")), v=chance.choice(("BlueRiver!", "Blue_River", "swordfish", "p@ss#1", "Zx9$k2")))
            if kind in (".cfg", ".conf", ".ini", ""):
                text = chance.choice(("", "seta ", "+", "exec a; ", "  ")) + text + chance.choice(("", ";", "; sv_max 8"))
            if kind in note and chance.random() < .5:
                text += chance.choice((" ", "\t", "   ")) + note[kind]
            if chance.random() < .5 and kind not in (".json", ".toml"):
                text = "\n\nfirst line\n" + text + "\nlast line"
            text = (text + chance.choice(("", " ", "\t", "\n\n"))).replace("\n", chance.choice(("\n", "\r\n", "\r\n", "\r")))
            text = text.replace(" ", chance.choice((" ", " ", "\u00a0")), 1)
            how = chance.choice(("utf-8", "utf-8-sig", "utf-16", "utf-16-le"))
            self.assertTrue(keys_in.holds_key(text.encode(how), kind), (kind, how, text))

    def test_code_that_only_talks_about_a_password_goes_along(self):
        for text, kind in (('password: str = ""', ".py"), ('API_KEY: str = os.environ["API_KEY"]', ".py"), ('password = getpass.getpass("Password: ")', ".py"), ('parser.add_argument("--password", help="The password", action="store_true")', ".py"),
                           ('if typeof apiKey === "string"', ".js"), ('<input type="password" id="field" placeholder="Password">', ".html"), ("const {password} = form;", ".js"), ('run(f"--password={password}")', ".py"),
                           ('Said == NoPassword ? TEXT("no-password") : TEXT("full")', ".cpp"), ('token.type == "name"', ".py"), ('key = crypto.importKey("raw", encode(pw), "PBKDF2", false)', ".ts"), ("--pw: 24px; --ph: 12px", ".css"),
                           ("tool.exe --password $Password", ".md"), ("TOKEN: ${{ github.token }}\nPRIVATE_KEY: ${{ secrets.PRIVATE_KEY }}", ".yml"), ("for (const page of ['/etc/passwd', 'C:/x.ini'])", ".js"), ("Pass\nfound = Read(4)", ".py"),
                           ("| Sonnet | PASS | abc1234 |", ".md"), ('{"picture": "data:image/png;base64,' + "pwd/key=a1" * 9 + '"}', ".json"), ("| password | string |", ".md")):
            self.assertFalse(keys_in.gives_away(text, kind), text)

    def test_every_way_windows_writes_words_down(self):
        english, russian = "[Client]\r\nName=Sam\r\nPassword=Swordfish\r\n", "[Клиент]\r\nИмя=Сэм Иванов\r\nPassword=Тайна\r\n"
        for how in ("utf-8", "utf-8-sig", "cp1252", "utf-16", "utf-16-le", "utf-16-be", "utf-32", "utf-32-le"):
            for text in (english, russian if how != "cp1252" else english):
                for data in (text.encode(how), text.encode(how) + b"\0", ("; a line\r\n" * 2000 + text).encode(how)):
                    self.assertTrue(keys_in.holds_key(data, ".ini"), (how, data[:20]))
        for data in (bytes(range(256)) * 90, b"\0" * 9000, b"".join(struct.pack("<fH", one / 7, one * 7 % 60000) for one in range(9000))):
            self.assertIsNone(keys_in.words(data))
            self.assertFalse(keys_in.holds_key(data, ".dat"))
        self.assertTrue(keys_in.holds_key(bytes(range(256)) * 90 + english.encode("utf-16-le"), ".sav", blobs=True))

    def test_a_long_file_takes_no_longer_than_its_length(self):
        """A picture inside a settings file once made this take four times as long for twice the length."""
        for piece in ("QUJDRA+/", "token", "api_", "a.b-c_", "password= ", "-----BEGIN ", "://a:", "api_key ", "--", "set ", "value='a' name='", "password value ", "- name: token\n", "password is ", "<password x='", "mysql a ", "login a password ", "curl a ", "password:\n ", "password | ", '"password" {', "user,password\n", "'password'", "\\u0070", "x // password ", "rcon_password a b ", "password: a b c ", '\\"', "pw,", "f(password, "):
            begun = time.perf_counter()
            for kind in (".json", ".py", ".md"):
                keys_in.gives_away('{"img": "' + piece * ((1 << 16) // len(piece)) + '"}', kind)
            self.assertLess(time.perf_counter() - begun, 5, piece)

    def test_a_damaged_copy_is_noticed_and_made_again(self):
        self.put("Art/hat.blend", "first")
        self.run_it("--copy")
        copy = next(self.home.rglob("hat.blend"))
        when = copy.stat()
        copy.write_text("fxrst")
        os.utime(copy, ns=(when.st_atime_ns, when.st_mtime_ns))
        said, ended = self.run_it("--copy")
        self.assertEqual(ended, 0, said)
        self.assertIn("Copied and read back: 1 files", said)
        self.assertEqual(copy.read_text(), "first")

    def test_a_file_that_has_our_records_name_is_left_alone(self):
        self.put("Art/hat.blend", "first")
        self.run_it("--copy")
        record = next(self.home.rglob(second_copy.RECORD))
        for words in ("my own list", '{"Art": ["not", "ours"]}'):
            record.write_text(words)
            self.put("Art/hat.blend", words)
            said, ended = self.run_it("--copy")
            self.assertEqual((ended, record.read_text()), (0, words), said)
            self.assertIn("Copied and read back: 0 files", self.run_it("--copy")[0])

    def test_every_work_copy_and_unpushed_step_counts(self):
        other = self.game.parent / "other"
        git(self.game, "worktree", "add", "-q", "-b", "job/hat", str(other))
        (other / "Art").mkdir()
        (other / "Art/hat.blend").write_text("x")
        self.put("Art/hat.blend", "y")
        git(self.game, "commit", "--allow-empty", "-m", "only here")
        said, _ = self.run_it("--copy")
        self.assertEqual(len(self.there()), 2)
        self.assertRegex(said, r"(?m)^  \S+: 1$")
        self.assertNotIn("job/hat: ", said)

    def test_no_place_or_a_bad_one_copies_nothing(self):
        self.put("Art/hat.blend", "x")
        for place, says in (("none", "No second copy is set"), (self.home / "off", "Can't reach"), ("Saved", "Can't reach"),
                            (self.game / "Art", "can't be inside"), (self.game.parent, "can't be inside")):
            self.settings(place)
            said, ended = self.run_it("--copy")
            self.assertIn(says, said)
            self.assertEqual((ended, self.there()), (1, []))

    def test_a_file_that_changes_meanwhile_is_not_half_copied(self):
        self.put("Art/hat.blend", "first")
        self.run_it("--copy")
        self.put("Art/hat.blend", "second one")
        with mock.patch.object(second_copy, "fingerprint", side_effect=[b"a", b"b"]):
            said, ended = self.run_it("--copy")
        self.assertEqual(ended, 1)
        self.assertIn("it changed while it was copied", said)
        self.assertEqual([p.read_text() for p in self.home.rglob("*.*") if p.is_file() and p.name != second_copy.RECORD], ["first"])

    def test_a_change_with_the_same_size_and_date_is_copied(self):
        hat = self.put("Art/hat.blend", "one")
        when = hat.stat()
        self.run_it("--copy")
        for record in (True, False):  # also when its own list is gone
            hat.write_text("two" if record else "six")
            os.utime(hat, ns=(when.st_atime_ns, when.st_mtime_ns))
            if not record:
                next(self.home.rglob(second_copy.RECORD)).unlink()
            said, ended = self.run_it("--copy")
            self.assertEqual(ended, 0, said)
            self.assertIn("Copied and read back: 1 files", said)
        self.assertEqual({p.read_text() for p in self.home.rglob("*.blend")}, {"one", "two", "six"})
        self.assertIn("Copied and read back: 0 files", self.run_it("--copy")[0])

    def test_a_link_in_the_second_copy_leads_nowhere(self):
        self.put("Art/hat.blend", "first")
        self.run_it("--copy")
        art = next(self.home.rglob("hat.blend")).parent
        elsewhere = self.game.parent / "elsewhere"
        art.rename(elsewhere)
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(elsewhere), str(art))
        else:
            art.symlink_to(elsewhere, target_is_directory=True)
        self.put("Art/hat.blend", "second one")
        self.put("Art/new/coat.blend", "x")
        said, ended = self.run_it("--copy")
        self.assertEqual(ended, 1)
        self.assertIn("leads somewhere else", said)
        self.assertEqual([(p.name, p.read_text()) for p in elsewhere.rglob("*") if p.is_file()], [("hat.blend", "first")])
        self.assertFalse((elsewhere / "new").exists())

    def test_a_file_called_half_is_just_a_file(self):
        self.put("Art/hat.blend", "first")
        self.put("Art/hat.blend.half.blend", "mine")
        self.put("Notes/plan.txt", "x")
        self.put("Notes/plan.txt.half", "mine too")
        self.run_it("--copy")
        self.put("Art/hat.blend", "second one")
        self.put("Notes/plan.txt", "changed")
        self.run_it("--copy")
        self.assertEqual([p.read_text() for p in self.home.rglob("*.half")], ["mine too"])
        self.assertEqual([p.name for p in self.home.rglob(".copying-*")], [])


if __name__ == "__main__":
    unittest.main()
