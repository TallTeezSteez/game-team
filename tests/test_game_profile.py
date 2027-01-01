"""Only game descriptions and pictures belong in a launcher."""
import json
import tempfile
import unittest
from pathlib import Path

from team.game_profile import profile


class Profile(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'blue-bay'
        self.root.mkdir()

    def put(self, name, text):
        file = self.root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding='utf-8')

    def test_only_game_prose_and_only_from_known_files(self):
        self.put('AGENTS.md', '# Story\nA plan.')
        self.put('.team/story.md', 'Internal.')
        self.put('README.md', '# Blue Bay\nRun this first.\n## Story\nThe **tide** turns.\n\n'
                 '```python\n# About\nprint(123)\n```\n\nA ship\nreturns.\n## About this game\n'
                 'Map the coast. Build a fleet.\n## Setup\nRun the installer.')
        self.put('images/title-screen.png', 'art')
        game = profile(self.root)
        self.assertEqual(('blue-bay', 'Blue Bay', 'images/title-screen.png'), (game['id'], game['name'], game['picture']))
        self.assertEqual(['The tide turns.', 'A ship returns.'], game['story'])
        self.assertEqual('Map the coast.', game['line'])
        self.assertEqual('Map the coast. Build a fleet.', game['about'])
        self.put('STORY.md', '# Blue Bay\nA bell rings.\n\n<!-- earlier draft -->\n\n# Private\n## Story\nThe ending.')
        self.assertEqual(['A bell rings.'], profile(self.root)['story'])
        public = profile(self.root, public=True)
        self.assertFalse(any(public[k] for k in ('about', 'line', 'story', 'picture')))

    def test_precedence_and_limits(self):
        self.put('STORY.md', 'Old.')
        self.put('launcher/story.md', 'The fog lifts.')
        self.put('launcher/background.png', 'art')
        self.put('launcher.json', json.dumps({'line': '  ', 'story': [''], 'about': 'Sail the bay. ' * 80}))
        game = profile(self.root)
        self.assertEqual('launcher/background.png', game['picture'])
        self.assertEqual(['The fog lifts.'], game['story'])
        self.assertLessEqual(len(game['about']), 400)
        self.assertEqual('Sail the bay.', game['line'])
        self.put('art/moon.jpg', 'art')
        explicit = dict(id='night', name='Night', line='Look up', story=['Night falls.'], about='Watch.',
                        accent='#ff3344', face='Georgia', picture='art/moon.jpg')
        self.put('launcher.json', json.dumps(explicit))
        self.assertEqual(explicit, profile(self.root))

    def test_stays_in_the_game(self):
        (self.root.parent / 'outside.jpg').write_text('no')
        self.put('launcher.json', json.dumps({'picture': '../outside.jpg'}))
        self.assertEqual('', profile(self.root)['picture'])
        self.put('launcher.json', json.dumps({'id': '../outside', 'picture': str(self.root.parent / 'outside.jpg')}))
        self.assertEqual('blue-bay', profile(self.root)['id'])
        self.assertEqual('', profile(self.root)['picture'])

    def test_links_cannot_bring_in_other_files(self):
        (self.root.parent / 'outside.jpg').write_text('no')
        try:
            (self.root / 'title.jpg').symlink_to(self.root.parent / 'outside.jpg')
        except OSError:
            self.skipTest('Cannot make links on this computer')
        self.assertEqual('', profile(self.root)['picture'])
