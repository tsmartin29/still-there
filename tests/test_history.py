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
        self.assertEqual(said, "still-there: 3 quoted, 2 in the app, 0 gone from it, 1 not found in it, now or before\n")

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
        self.repo.write("docs/a.md", "**Never** do **this at home**, press **Close**.\n")
        self.repo.commit()
        code, said = self.check()
        self.assertEqual(code, 0)
        self.assertNotIn("Never", said)

    def test_all_shows_the_rest(self):
        self.repo.write("docs/a.md", "**Never** press **Sign Out**.\n")
        self.repo.commit()
        code, said = self.check("--all")
        self.assertEqual(code, 0)
        self.assertIn('docs/a.md:1  "Never" was not found in the app, now or before', said)
        self.assertIn('docs/a.md:1  "Sign Out" is written "Sign out" in the app', said)

    def test_other_capitals_are_counted_but_only_listed_when_asked(self):
        self.repo.write("docs/a.md", "Press **Sign Out**.\n")
        self.repo.commit()
        code, said = self.check()
        self.assertEqual((code, said), (0, "still-there: 1 quoted, 1 in the app (1 with other capitals), 0 gone from it, 0 not found in it, now or before\n"))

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

    def test_the_folder_with_the_words_was_moved(self):
        """Twice, and in the second move one text changed as well. What it said in the older folders still counts."""
        self.app("app/more.json", all="Export all", note="A note", more="More", less="Less")
        self.repo.commit("more words")
        self.app(save="Keep draft", close="Close", out="Sign out")
        renamed = self.repo.commit("other words")
        self.repo.git("mv", "app", "locales")
        self.repo.commit("move the words")
        self.app("tools/a.json", wait="Please note", b="B", c="C", d="D")
        self.repo.commit("words of something else")
        self.repo.git("mv", "tools/a.json", "tools/b.json")
        self.app("tools/b.json", wait="Please wait", b="B", c="C", d="D")
        self.repo.write("src/x.txt", "")
        self.repo.git("mv", "locales", "src/words")
        self.app("src/words/more.json", all="Export", note="A note", more="More", less="Less")
        moved = self.repo.commit("move them again")
        self.repo.write("docs/a.md", "Press **Save draft**, **Export all** or **Close**. **Please note** this.\n")
        said = self.check(words="src/words")[1]
        self.assertIn('"Save draft" is now "Keep draft"  (%s ' % renamed[:9], said)
        self.assertIn('"Export all" is now "Export"  (%s ' % moved[:9], said)
        self.assertIn("still-there: 4 quoted, 1 in the app, 2 gone from it", said)

    def test_the_last_time_counts_also_in_an_older_folder(self):
        import os
        self.addCleanup(os.environ.pop, "GIT_COMMITTER_DATE", None)
        for n, step in enumerate((lambda: self.app("new/b.json", x="Save draft"), lambda: self.app("new/b.json", x="Store"), lambda: self.app(save="Keep draft", close="Close"),
                                  lambda: self.repo.git("mv", "app/en.json", "new/en.json"))):
            os.environ["GIT_COMMITTER_DATE"] = "2030-01-0%dT12:00:00" % (n + 1)
            step()
            commit = self.repo.commit("step %d" % n)
        self.assertIn('"Save draft" is now "Keep draft"', self.check(words="new")[1])

    def rename(self, path, before, after, words="Save draft"):
        """One commit with the old words in this file, one with the new. -> what the tool prints"""
        self.repo.write(path, before)
        self.repo.write("docs/a.md", "Press **%s**.\n" % words)
        self.repo.commit("before")
        self.repo.write(path, after)
        self.repo.commit("after")
        return self.check(words=path)[1]

    def test_text_on_its_own_line_between_tags(self):
        for path in ("page.tsx", "page.html", "page.vue"):
            with self.subTest(path=path):
                page = '<p>Hello</p>\n<button\n  class="big"\n>\n  %s\n</button>\n'
                self.assertIn('"Save draft" is now "Keep draft"', self.rename(path, page % "Save draft", page % "Keep draft"))

    def test_text_beside_a_value(self):
        page = "<p>Hello</p>\n<button>%s {name}</button>\n"
        self.assertIn('"Save draft" is now "Keep draft"', self.rename("page.tsx", page % "Save draft", page % "Keep draft"))

    def test_json_on_one_line(self):
        self.assertIn('"Save draft" is now "Keep draft"', self.rename("w.json", '{"a": "Share", "save": "Save draft"}', '{"b": "New", "a": "Share", "save": "Keep draft"}'))

    def test_gettext_with_keys(self):
        page = 'msgid ""\nmsgstr "Language: en\\n"\n\nmsgid "draft.save"\nmsgstr "%s"\n\nmsgid "share"\nmsgstr "Share"\n'
        self.assertIn('"Save draft" is now "Keep draft"', self.rename("en.po", page % "Save draft", page % "Keep draft"))

    def test_the_same_key_in_two_places(self):
        self.assertIn('"Two" is now "Zwei"', self.rename("w.json", '{"a": {"title": "One"}, "b": {"title": "Two"}}', '{"a": {"title": "One"}, "b": {"title": "Zwei"}}', "Two"))
        self.assertIn('"Two" is now "Zwei"', self.rename("w.yml", "a:\n  title: One\nb:\n  title: Two\n", "a:\n  title: One\nb:\n  title: Zwei\n", "Two"))

    def test_the_key_counts_and_not_the_place(self):
        """Other lines came in before it, or the order changed."""
        self.assertIn('"Two" is now "Zwei"', self.rename("w.yml", "a: One\nb: Two\n", "new:\n  x: Y\na: One\nb: Zwei\n", "Two"))
        entry = 'msgid "%s"\nmsgstr "%s"\n\n'
        self.assertIn('"Save draft" is now "Keep draft"', self.rename("en.po", entry % ("k.save", "Save draft") + entry % ("k.close", "Close"),
                                                                       entry % ("k.close", "Shut") + entry % ("k.save", "Keep draft")))

    def test_signs_the_screen_cannot_show(self):
        """Half of an emoji in the code, or an old console that knows no Greek. Neither may end in an error."""
        import os
        self.addCleanup(os.environ.pop, "PYTHONIOENCODING", None)
        os.environ["PYTHONIOENCODING"] = "ascii"
        said = self.rename("w.json", '["Save draft", "Share"]', '["Keep draft \\ud83c \u03b1", "Share"]')
        self.assertIn('"Save draft" is now "Keep draft ? ?"', said)

    def test_a_key_that_every_entry_has(self):
        """Then the place in the file says what the new words are."""
        page = "- id: save\n  text: %s\n- id: share\n  text: Share\n"
        self.assertIn('"Save draft" is now "Keep draft"', self.rename("list.yml", page % "Save draft", page % "Keep draft"))

    def test_a_key_that_stands_there_twice_says_nothing(self):
        said = self.rename("w.ini", "[a]\ntitle = One\n[b]\ntitle = Two\n", "[a]\ntitle = One\n[b]\ntitle = Zwei\n[c]\ntitle = Three\n", "Two")
        self.assertIn('"Two" is gone', said)

    def test_a_curly_apostrophe_is_an_apostrophe(self):
        self.app(save="Don't save")
        self.repo.write("docs/a.md", "Press **Don\u2019t save**.\n")
        self.repo.commit()
        self.assertIn("1 in the app", self.check()[1])

    def test_a_change_that_is_not_committed_yet(self):
        """The words went away on disk. An older commit that took them out, and was undone since, has nothing to do with it."""
        self.app(save="Store", close="Close")
        self.repo.commit("renamed")
        self.app(save="Save draft", close="Close")
        self.repo.commit("undone")
        self.app(save="Keep draft", close="Close")
        code, said = self.check()
        self.assertEqual(code, 1)
        self.assertIn('"Save draft" is now "Keep draft"  (not committed yet)', said)
        self.repo.write("src/page.tsx", "<b>Export all</b>\n")
        self.repo.write("docs/a.md", "**Export all**\n")
        self.repo.commit("a page")
        self.repo.write("src/page.tsx", "<b>Export</b>\n")
        self.assertIn('"Export all" is now "Export"  (not committed yet)', self.check(words="src")[1])

    def test_history_that_was_cut_off_is_said(self):
        import os
        self.addCleanup(os.environ.pop, "GIT_COMMITTER_DATE", None)
        os.environ["GIT_COMMITTER_DATE"] = "2020-01-01T12:00:00"
        self.app(save="Keep draft", close="Close", out="Sign out")
        self.repo.commit("long ago")
        code, said = self.check("--since", "2021-01-01", "--all")
        self.assertEqual(code, 0)
        self.assertNotIn("or before", said)
        self.assertIn('docs/a.md:3  "Save draft" was not found in the app since 2021-01-01', said)
        self.assertIn("2 not found in it since 2021-01-01\n", said)
        self.assertIn('looked no further back than "2021-01-01", so words that went away earlier are among those not found', said)

    def test_since_a_day_before_the_first_commit_cuts_nothing_off(self):
        self.assertIn("now or before", self.check("--since", "2001-01-01")[1])

    def test_capitals_do_not_matter_in_the_past_either(self):
        self.app(save="Keep draft", close="Close")
        self.repo.write("docs/a.md", "Press **save Draft**.\n")
        self.repo.commit("other words")
        self.assertIn('"save Draft" is now "Keep draft"  (', self.check()[1])

    def test_a_name_in_the_code_is_no_text(self):
        """Manuals say **Warning** and **Note** in bold, and code is full of names such as 'warning'."""
        self.repo.write("src/icons.ts", "export const icons = ['warning', 'note', 'Close'];\n")
        self.repo.write("docs/a.md", "**Warning**: press **Close**. **Note** this.\n")
        self.repo.commit("icons")
        self.repo.write("src/icons.ts", "export const icons = ['Close'];\n")
        self.repo.commit("fewer icons")
        code, said = self.check(words="src")
        self.assertEqual(code, 0, said)
        self.assertIn("0 gone from it, 2 not found", said)

    def test_marked_letters_in_the_past(self):
        for path, line in (("w.resx", "<data><value>%s</value></data><data><value>S&amp;hare</value></data>\n"), ("w.po", 'msgid "%s"\nmsgstr ""\n\nmsgid "S&hare"\nmsgstr ""\n')):
            with self.subTest(path=path):
                mark = "&amp;" if path == "w.resx" else "_"
                said = self.rename(path, line % (mark + "Save draft"), line % (mark + "Keep draft"))
                self.assertIn('"Save draft" is now "Keep draft"  (', said)
        self.assertIn('"Delete 3 files" is now "&Move {n} files"  (', self.rename("w.json", '["&Delete {n} files", "Share"]', '["&Move {n} files", "Share"]', "Delete 3 files"))

    def test_files_in_other_encodings(self):
        """Apple's genstrings and older Windows tools write UTF-16, some editors put a mark in front, and older Java files have one byte for each letter."""
        for encoding, path, line in (("utf-16", "a.strings", '"a" = "%s";\n'), ("utf-16-le", "b.strings", '"a" = "%s";\n'), ("utf-16-be", "c.strings", '"a" = "%s";\n'),
                                     ("utf-8-sig", "d.json", '{"a": "%s"}'), ("cp1252", "e.properties", "a=%s\n"), ("utf-8", "f.properties", "a=%s\n")):
            with self.subTest(encoding=encoding):
                self.repo.write("docs/a.md", "Press **Caf\u00e9 list**.\n")
                for words in ("Caf\u00e9 list", "Caf\u00e9s"):
                    self.repo.write_bytes(path, (line % words).encode(encoding))
                    self.repo.commit(words)
                self.assertIn('"Caf\u00e9 list" is now "Caf\u00e9s"', self.check(words=path)[1])

    def test_an_app_in_a_folder_of_a_larger_repository(self):
        self.app("shop/words/en.json", save="Save draft")
        self.repo.commit("a shop")
        self.app("shop/words/en.json", save="Keep draft")
        self.repo.commit("other words")
        self.assertIn('"Save draft" is now "Keep draft"', self.repo.tool("docs", "--repo", "shop", "--words", "words/en.json")[1])
        self.app("shop/words/en.json", save="Store")
        self.repo.write("docs/a.md", "Press **Keep draft**.\n")
        self.assertIn('"Keep draft" is now "Store"  (not committed yet)', self.repo.tool("docs", "--repo", "shop", "--words", "words/en.json")[1])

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
    def test_not_one_word_is_in_the_app(self):
        """Then the words come from the wrong file, or the tool cannot read it. That is no pass."""
        self.app("app/other.json", hello="Hello")
        self.repo.commit()
        code, said = self.check(words="app/other.json")
        self.assertEqual(code, 2, said)
        self.assertIn("not one of the 3 is in the app. Are these the right files after --words, and can they be read?", said)

    def test_one_that_went_away_counts_more(self):
        self.app(save="Keep draft")
        self.repo.write("docs/a.md", "Press **Save draft**.\n")
        self.repo.commit()
        code, said = self.check()
        self.assertEqual(code, 1)
        self.assertNotIn("not one of", said)
        self.repo.write("docs/a.md", "Press **Save draft**, not **Share**.\n")
        code, said = self.check()
        self.assertEqual(code, 1)
        self.assertIn("not one of the 2 is in the app", said)

    def test_a_file_without_words(self):
        self.repo.write("app/save.csv", "save,Save draft\n")
        self.repo.commit()
        code, said = self.check("--words", "app/save.csv")
        self.assertEqual(code, 2)
        self.assertIn("found no words in app/save.csv", said)

    def test_a_manual_without_quoted_words(self):
        self.repo.write("docs/a.md", "Press Save draft.\n")
        code, said = self.check()
        self.assertEqual(code, 2)
        self.assertIn("no words in bold in docs", said)

    def test_no_manual(self):
        code, said = self.repo.tool("no-such-folder", "--words", "app/en.json")
        self.assertEqual(code, 2)
        self.assertIn("no manual in no-such-folder", said)

    def test_no_words(self):
        code, said = self.check(words="no-such.json")
        self.assertEqual(code, 2)
        self.assertIn("no words in no-such.json (it has to be in git)", said)

    def test_outside_a_git_project(self):
        import tempfile
        with tempfile.TemporaryDirectory() as outside:
            code, said = self.repo.tool("docs", "--repo", outside, "--words", "en.json")
        self.assertEqual((code, said), (2, "still-there: %s is not in a git project\n" % outside))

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
