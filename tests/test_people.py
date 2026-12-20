import re
import unittest

from test_team import ROOT, install


def section(text, heading):
    return text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]


class People(unittest.TestCase):
    def setUp(self):
        self.files = install.build()
        self.skill = self.files[".claude/skills/team-person/SKILL.md"]

    def test_both_sides_get_the_skill_and_its_pages(self):
        self.assertEqual(self.skill, self.files[".agents/skills/team-person/SKILL.md"])
        for page in ("people.md", "metahuman.md", "original-art.md"):
            self.assertIn(f".team/{page}", self.files)
            self.assertIn(f".team/{page}", self.skill)

    def test_everyone_who_starts_a_character_is_sent_to_it(self):
        for page in (".team/agents-block", ".team/roles/modeler.md", ".team/pipelines.md", ".claude/skills/team-variation/SKILL.md"):
            text = self.files.get(page) or install.agents_md("")
            self.assertIn("team-person", text, page)
        self.assertIn(".team/people.md", self.files[".team/lead.md"])

    def test_sections_that_are_named_exist(self):
        for page, name in ((".team/people.md", "Same family, new face"), (".team/people.md", "Good enough up close")):
            self.assertIn(f'"{name}"', self.skill)
            self.assertTrue(section(self.files[page], name))
        self.assertIn('"Tools" in `.team/original-art.md`', self.skill)
        self.assertTrue(re.search(r"^## Tools", self.files[".team/original-art.md"], re.M))

    def test_tables_are_whole(self):
        for page in ("people", "metahuman", "original-art", "tools", "pipelines"):
            width = None
            for line in self.files[f".team/{page}.md"].splitlines():
                width = (width or line.count("|")) if line.startswith("|") else None
                if width:
                    self.assertEqual(line.count("|"), width, f"{page}: {line}")


if __name__ == "__main__":
    unittest.main()
