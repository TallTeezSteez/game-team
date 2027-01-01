"""Read a game's launcher details without changing its files or running its code."""
import json
import re
from pathlib import Path


def _file(root, name):
    """Use plain files inside the game. A link may point to private material, even inside the game."""
    if not name or ':' in name or any(not part or part.startswith('.') for part in name.split('/')):
        return None
    path = root / name
    try:
        if path.resolve() == path and path.is_file():
            return path
    except (OSError, RuntimeError, ValueError):
        pass


def _read(root, name):
    path = _file(root, name)
    if path:
        try:
            with path.open('rb') as source:
                data = source.read(256 * 1024 + 1)
            if len(data) <= 256 * 1024:
                return data.decode('utf-8-sig')
        except (OSError, UnicodeError):
            pass
    return ''


def _sections(text, section, name):
    """Take only player-facing paragraphs. A new heading ends the preceding section."""
    paragraphs = {'story': [], 'about': [], 'line': []}
    headings = {'story': 'story', 'the story': 'story', 'premise': 'story', 'about': 'about',
                'about this game': 'about', 'about the game': 'about', 'tagline': 'line', 'pitch': 'line'}
    text = re.sub(r'<!--.*?(?:-->|\Z)', '', text, flags=re.S)
    text = re.sub(r'(?ms)^ {0,3}(```|~~~).*?(?:^ {0,3}\1[^\n]*|\Z)', '\n\n', text)
    private = 0
    for chunk in re.split(r'\n\s*\n|(?=^#{1,6} )', text, flags=re.M):
        if chunk.startswith('#'):
            title, _, chunk = chunk.partition('\n')
            depth = len(title) - len(title.lstrip('#'))
            if private and depth > private:
                continue
            title = title.strip('# :\r').lower()
            private = depth if re.search(r'\b(?:private|internal|spoilers?|drafts?)\b', title) else 0
            if title != name.lower():
                section = headings.get(title, '')
        if private or not section or re.search(r'(?im)^(?:    |\t|[-+*>|#]|\d+\. |run |install |build with |npm |python )|'
                                    r'`|!\[|https?://|<[^>]+>|\b(?:private|spoiler|TODO|FIXME)\b', chunk):
            continue
        words = ' '.join(chunk.replace('**', '').replace('__', '').split())
        if words and words.isprintable():
            paragraphs[section].append(words)
    return paragraphs


def _short(text, size):
    return text if len(text) <= size else text[:size].rsplit(' ', 1)[0][:size - 1].rstrip() + '…'


def profile(root: Path, *, public=False):
    """Return the game's presentation. Only launcher/ and launcher.json are intended for public builds."""
    root = Path(root).resolve()
    try:
        game = json.loads(_read(root, 'launcher.json') or '{}')
    except (ValueError, RecursionError):
        game = {}
    if not isinstance(game, dict):
        game = {}

    def field(key):
        value = game.get(key)
        return ' '.join(value.split()) if isinstance(value, str) else ''

    slug = re.sub('[^a-z0-9]+', '-', root.name.lower()).strip('-')[:40].rstrip('-') or 'game'
    if re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*', field('id')) and len(field('id')) <= 40:
        slug = field('id')
    name = field('name') or slug.replace('-', ' ').title()
    sources = [('launcher/story.md', 'story'), ('launcher/about.md', 'about'), ('launcher/line.txt', 'line')]
    if not public:
        sources += [('STORY.md', 'story'), ('README.md', '')]
    sections = [_sections(_read(root, path), section, name) for path, section in sources]

    def prose(key):
        return next((s[key] for s in sections if s[key]), [])

    story = game.get('story')
    if isinstance(story, str):
        story = story.splitlines()
    story = [p.strip() for p in story if isinstance(p, str) and p.strip()] if isinstance(story, list) else []
    story = story or prose('story')
    about = field('about') or ' '.join(prose('about')) or (story[0] if story else '')
    line = field('line') or ' '.join(prose('line')) or re.split(r'(?<=[.?!])\s', about, maxsplit=1)[0]
    accent = field('accent')
    folders = ['launcher/'] if public else ['launcher/', '', 'art/', 'images/', 'assets/', 'screenshots/']
    exts = ('.jpg',) if public else ('.jpg', '.png', '.jpeg')
    candidates = [field('picture').replace('\\', '/')]
    candidates += [folder + name + ext for folder in folders
                   for name in ('background', 'title-screen', 'title', 'cover') for ext in exts]
    picture = next((p for p in candidates if p.lower().endswith(exts) and _file(root, p)), '')
    return {'id': slug, 'name': name[:60], 'line': _short(line, 140), 'story': story,
            'about': _short(about, 400), 'accent': accent if re.fullmatch('#[0-9a-fA-F]{6}', accent) else '#8C8C96',
            'picture': picture, 'face': field('face') or 'Segoe UI'}
