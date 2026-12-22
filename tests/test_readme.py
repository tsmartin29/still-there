"""The example in the README is what the tool really prints."""
import json
import os
import re
import unittest

from context import ROOT, Repo


class TheExample(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            self.readme = f.read()

    def test_what_it_prints(self):
        repo = Repo(self)

        def words(message, date, **now):
            repo.write("app/i18n/en.json", json.dumps(now, indent=2) + "\n")
            os.environ["GIT_COMMITTER_DATE"] = date + "T12:00:00"
            repo.commit(message)

        self.addCleanup(os.environ.pop, "GIT_COMMITTER_DATE", None)
        repo.write("docs/share.md", re.search(r"^```markdown\n(.*?)^```", self.readme, re.S | re.M).group(1))
        words("start", "2026-10-01", save="Save draft", export="Export all", share="Share", out="Sign out")
        words("One export is enough", "2026-10-14", save="Save draft", share="Share", out="Sign out")
        words("Say what the key does", "2026-11-02", **json.loads(re.search(r"^```json\n(.*?)^```", self.readme, re.S | re.M).group(1)))
        code, said = repo.tool("docs", "--words", "app/i18n/en.json")
        self.assertEqual(code, 1)
        command, _, shown = re.search(r"^```\n(\$ python3 still_there.py .*?)^```", self.readme, re.S | re.M).group(1).partition("\n")
        self.assertEqual(command, "$ python3 still_there.py docs --words app/i18n/en.json")
        self.assertEqual(re.sub(r"\([0-9a-f]{9} ", "(abc ", said), re.sub(r"\([0-9a-f]{9} ", "(abc ", shown))

    def test_the_number_of_tests(self):
        said = int(re.search(r"^(\d+) tests, no packages", self.readme, re.M).group(1))
        self.assertEqual(said, unittest.defaultTestLoader.discover(os.path.join(ROOT, "tests")).countTestCases())


if __name__ == "__main__":
    unittest.main()
