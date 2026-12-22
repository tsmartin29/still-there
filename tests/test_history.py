"""Only words the app once had are reported, with the commit that took them away and what the app says now."""
import json
import unittest

from context import Repo


class WithARepo(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(self)
        self.app(save="Save draft", close="Close", out="Sign out")
        self.repo.write("docs/a.md", "# How to\n\nPress **Save draft**, then **Close**. **Please note** the time.\n")
        self.repo.commit("first")

    def app(self, path="app/en.json", **words):
        self.repo.write(path, json.dumps(words, indent=2) + "\n")

    def check(self, *options, words="app/en.json"):
        return self.repo.tool("docs", "--words", words, *options)


class Gone(WithARepo):
    def test_nothing_is_gone(self):
        code, said = self.check()
        self.assertEqual(code, 0, said)
        self.assertEqual(said, "still-there: 3 quoted, 2 in the app, 0 gone from it, 1 never the app's\n")

    def test_the_app_says_it_differently_now(self):
        self.app(save="Keep draft", close="Close", out="Sign out")
        commit = self.repo.commit("Say what happens")
        code, said = self.check()
        self.assertEqual(code, 1)
        self.assertIn('docs/a.md:3  "Save draft" is now "Keep draft"  (%s ' % commit[:9], said)
        self.assertIn(" Say what happens)", said)

    def test_the_app_dropped_it(self):
        self.app(close="Close", out="Sign out")
        commit = self.repo.commit("No more drafts")
        code, said = self.check()
        self.assertEqual(code, 1)
        self.assertIn('docs/a.md:3  "Save draft" is gone  (%s ' % commit[:9], said)

    def test_the_last_time_it_went_away_counts(self):
        self.app(close="Close")
        self.repo.commit("gone once")
        self.app(save="Save draft", close="Close")
        self.repo.commit("back")
        self.app(save="Store", close="Close")
        commit = self.repo.commit("gone for good")
        self.assertIn('"Save draft" is now "Store"  (%s ' % commit[:9], self.check()[1])

    def test_words_that_changed_twice(self):
        """The commit is the one that took the manual's words away. The new words are what the app says today."""
        self.app(save="Keep draft", close="Close")
        commit = self.repo.commit("once")
        self.app(save="Store", close="Close")
        self.repo.commit("twice")
        self.assertIn('"Save draft" is now "Store"  (%s ' % commit[:9], self.check()[1])

    def test_a_number_in_the_words(self):
        self.app(save="Delete {count} files", close="Close")
        self.repo.commit("count them")
        self.app(save="Move {count} files to the bin", close="Close")
        self.repo.write("docs/a.md", "Press **Delete 3 files**.\n")
        self.repo.commit("a bin")
        self.assertIn('"Delete 3 files" is now "Move {count} files to the bin"', self.check()[1])

    def test_plain_emphasis_is_never_reported(self):
        self.repo.write("docs/a.md", "**Never** do **this at home**.\n")
        self.repo.commit()
        code, said = self.check()
        self.assertEqual(code, 0)
        self.assertNotIn("Never", said)

    def test_all_shows_the_rest(self):
        self.repo.write("docs/a.md", "**Never** press **Sign Out**.\n")
        self.repo.commit()
        code, said = self.check("--all")
        self.assertEqual(code, 0)
        self.assertIn('docs/a.md:1  "Never" was never one of the app\'s words', said)
        self.assertIn('docs/a.md:1  "Sign Out" is written "Sign out" in the app', said)

    def test_other_capitals_are_counted_but_only_listed_when_asked(self):
        self.repo.write("docs/a.md", "Press **Sign Out**.\n")
        self.repo.commit()
        code, said = self.check()
        self.assertEqual((code, said), (0, "still-there: 1 quoted, 1 in the app (1 with other capitals), 0 gone from it, 0 never the app's\n"))

    def test_the_key_says_which_words_took_their_place(self):
        """Also when lines around it went away in the same commit, in a folder, with somebody's own git settings and an accent in the name."""
        self.repo.git("config", "diff.noprefix", "true")
        self.repo.git("config", "color.ui", "always")
        self.app("words/w\u00f6rter.json", a="One", save="Store it", b="Two", c="Three")
        self.repo.write("docs/a.md", "Press **Store it**.\n")
        self.repo.commit()
        self.app("words/w\u00f6rter.json", save="Put it away", c="Three")
        self.repo.commit()
        self.assertIn('"Store it" is now "Put it away"', self.check(words="words")[1])

    def test_an_accent_written_as_a_number(self):
        self.app(save="Caf\u00e9 list")                        # json.dumps writes \\u00e9
        self.repo.write("docs/a.md", "Open the **Caf\u00e9 list**.\n")
        self.repo.commit()
        self.app(save="Places")
        self.repo.commit()
        self.assertIn('is now "Places"', self.check()[1])

    def test_other_peoples_manuals_are_not_read(self):
        self.repo.write("docs/node_modules/x/README.md", "**Close**\n")
        self.repo.commit()
        self.assertIn("still-there: 3 quoted", self.check()[1])

    def test_a_word_that_moved_to_another_key_is_still_there(self):
        self.app(keep="Save draft", close="Close")
        self.repo.commit("another key")
        self.assertEqual(self.check()[0], 0)

    def test_the_file_with_the_words_was_moved(self):
        self.repo.git("mv", "app/en.json", "words.json")
        self.repo.commit("move the words")
        self.app("words.json", save="Keep draft", close="Close", out="Sign out")
        commit = self.repo.commit("other words")
        self.assertIn('"Save draft" is now "Keep draft"  (%s ' % commit[:9], self.check(words="words.json")[1])

    def test_words_changed_before_the_file_was_moved(self):
        self.app(save="Keep draft", close="Close", out="Sign out")
        commit = self.repo.commit("other words")
        self.repo.git("mv", "app/en.json", "words.json")
        self.repo.commit("move the words")
        self.assertIn('"Save draft" is now "Keep draft"  (%s ' % commit[:9], self.check(words="words.json")[1])

    def test_no_further_back_than_you_say(self):
        import os
        self.addCleanup(os.environ.pop, "GIT_COMMITTER_DATE", None)
        os.environ["GIT_COMMITTER_DATE"] = "2020-01-01T12:00:00"
        self.app(save="Keep draft", close="Close", out="Sign out")
        self.repo.commit("long ago")
        self.assertEqual(self.check()[0], 1)
        self.assertEqual(self.check("--since", "2021-01-01")[0], 0)

    def test_words_in_code(self):
        self.repo.write("src/page.tsx", "<button>Export all</button>\n")
        self.repo.write("docs/b.md", "Press **Export all**.\n")
        self.repo.commit("a key")
        self.repo.write("src/page.tsx", "<button>Export</button>\n")
        commit = self.repo.commit("a shorter key")
        code, said = self.repo.tool("docs/b.md", "--words", "src")
        self.assertEqual(code, 1)
        self.assertIn('docs/b.md:1  "Export all" is now "Export"  (%s ' % commit[:9], said)


class WhatItRefuses(WithARepo):
    def test_no_manual(self):
        code, said = self.repo.tool("no-such-folder", "--words", "app/en.json")
        self.assertEqual(code, 2)
        self.assertIn("no manual in no-such-folder", said)

    def test_no_words(self):
        code, said = self.check(words="no-such.json")
        self.assertEqual(code, 2)
        self.assertIn("no words in no-such.json", said)

    def test_words_it_cannot_read(self):
        self.repo.write("app/en.json", "{broken")
        code, said = self.check()
        self.assertEqual(code, 2)
        self.assertIn("could not read app/en.json", said)
        self.assertNotIn("Traceback", said)

    def test_a_copy_with_a_short_history_says_so(self):
        """A shallow clone knows nothing of words that went away before it starts: that is not a pass."""
        self.app(save="Keep draft", close="Close", out="Sign out")
        self.repo.commit("other words")
        self.repo.git("clone", "-q", "--depth", "1", "file://" + self.repo.dir, "shallow")
        import subprocess, sys
        from context import TOOL
        run = subprocess.run([sys.executable, TOOL, "docs", "--words", "app/en.json"], cwd=self.repo.dir + "/shallow", capture_output=True, text=True)
        self.assertEqual(run.returncode, 2, run.stdout)
        self.assertIn("short history", run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
