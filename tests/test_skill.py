from pathlib import Path
import re
import unittest


class SkillTests(unittest.TestCase):
    def test_skill_frontmatter(self):
        text = Path(__file__).parents[1].joinpath("skill/SKILL.md").read_text()
        self.assertTrue(text.startswith("---\n"))
        match = re.search(r"\n---\n", text[4:])
        self.assertIsNotNone(match)
        frontmatter = text[4:match.start() + 4]
        self.assertIsNotNone(re.search(r"^name:\s+google-calendar\s*$", frontmatter, re.MULTILINE))
        self.assertIsNotNone(re.search(r"^description:\s+Use when", frontmatter, re.MULTILINE))


if __name__ == "__main__":
    unittest.main()
