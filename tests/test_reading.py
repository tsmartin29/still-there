"""What counts as a quoted word in a manual, and what counts as a word of the app."""
import json
import unittest

import context  # noqa: F401  (puts the tool on the path)
import still_there as tool


class WordsInAManual(unittest.TestCase):
    def quoted(self, text, path="a.md"):
        return [(q.line, q.words) for q in tool.quoted(path, text)]

    def test_bold(self):
        self.assertEqual(self.quoted("Press **Save draft** and wait.\nThen press __Close__.\n"), [(1, "Save draft"), (2, "Close")])

    def test_bold_over_two_lines(self):
        self.assertEqual(self.quoted("Press **Save\ndraft** now.\n"), [(1, "Save draft")])

    def test_a_menu_path_is_several_words(self):
        for arrow in (">", "&gt;", "→", "->", "›"):
            with self.subTest(arrow=arrow):
                self.assertEqual(self.quoted("Open **Settings %s Users**.\n" % arrow), [(1, "Settings"), (1, "Users")])

    def test_what_belongs_to_the_sentence_and_not_to_the_key(self):
        for text in ("**Save draft:**", "**Save draft…**", "**Save draft...**", "**\"Save draft\"**", "**“Save draft”**", "**`Save draft`**", "**[Save draft](x.md)**",
                     "**Save&nbsp;draft**", "**<kbd>Save draft</kbd>**"):
            with self.subTest(text=text):
                self.assertEqual(self.quoted(text), [(1, "Save draft")])

    def test_code_is_not_read(self):
        self.assertEqual(self.quoted("```\n**not this**\n```\nand `**nor this**`\n\n~~~js\n**nor that**\n~~~\n**This**\n"), [(9, "This")])

    def test_a_comment_is_not_read(self):
        self.assertEqual(self.quoted("<!-- **old** -->\n**New**\n"), [(2, "New")])

    def test_numbers_and_signs_are_not_words(self):
        self.assertEqual(self.quoted("**1.** **+** **2026-12-22** **v2.0**\n"), [])

    def test_stars_that_are_no_bold(self):
        self.assertEqual(self.quoted("22 ** 33 ** 44 and \\*\\*Close\\*\\*\n"), [])

    def test_bold_inside_a_word_and_bold_italic(self):
        self.assertEqual(self.quoted("Press**Save**now or ***Close***\n"), [(1, "Save"), (1, "Close")])

    def test_stars_that_were_never_closed(self):
        self.assertEqual(self.quoted("**open\n\nand then **Close** it.\n"), [(3, "Close")])

    def test_restructured_text(self):
        text = "Press :guilabel:`&Save draft`, then :menuselection:`File --> Export`.\n**Note** this.\n"
        self.assertEqual(self.quoted(text, "a.rst"), [(1, "Save draft"), (1, "File"), (1, "Export"), (2, "Note")])


class WordsInTheApp(unittest.TestCase):
    def words(self, path, text):
        return sorted(s for _, s in tool.app_strings(path, text))

    def test_json_however_deep(self):
        self.assertEqual(self.words("en.json", '{"menu": {"save": "Save draft", "n": 3}, "tips": ["One", "Two \\u2026"]}'), ["One", "Save draft", "Two"])

    def test_gettext(self):
        text = '#: a.c:3\nmsgid "&Save draft"\nmsgstr ""\n\nmsgid ""\n"A long "\n"line"\nmsgstr "x"\nmsgid "File"\nmsgid_plural "Files"\n'
        self.assertEqual(self.words("app.pot", text), ["A long line", "File", "Files", "Save draft", "x"])

    def test_android(self):
        self.assertEqual(self.words("strings.xml", '<resources>\n<string name="save">Save draft</string>\n</resources>'), ["Save draft"])

    def test_apple(self):
        self.assertEqual(self.words("Localizable.strings", '/* a */\n"save" = "Save draft";\n'), ["Save draft"])

    def test_yaml(self):
        self.assertEqual(self.words("en.yml", "en:\n  save: \"Save draft\"\n  close: Close\n  # no: No\n"), ["Close", "Save draft"])

    def test_properties(self):
        self.assertEqual(self.words("app.properties", "save=Save draft\n# x=y\n"), ["Save draft"])

    def test_code(self):
        text = "const a = t('Save draft');\nreturn <button title=\"Close it\">Close <b>all</b></button>;\n"
        got = self.words("page.tsx", text)
        for word in ("Save draft", "Close it", "Close", "all"):
            self.assertIn(word, got)


    def test_code_hides_no_text_behind_another(self):
        for path, text in (("a.ts", 'const big = xs.filter(x => x > 1);\nconst t = $t({defaultMessage: "New task"});\nif (big) { go(); }\n'),
                           ("a.hbs", '<input class="x" placeholder="{{t \'New task\'}}" />\n'),
                           ("b.hbs", '<i aria-label="{{#if a}}{{t \'Old\' }}{{else}}{{t \'New task\' }}{{/if}}"></i>\n'),
                           ("b.ts", "// don't show \"New task\" when it's full\n"),
                           ("c.ts", "const s = `${a} ${t('New task')}`;\n"), ("d.ts", 'show("", "New task");\n')):
            with self.subTest(path=path, text=text):
                self.assertIn("New task", self.words(path, text))


class IsItThere(unittest.TestCase):
    def setUp(self):
        words = ["Save draft", "Sign out", "Delete {count} files", "Hello %s", "{n, plural, one {# photo} other {# photos}}", "Close <b>all</b>"]
        self.app = tool.App(tool.app_strings("en.json", json.dumps(words)))

    def test_there(self):
        for words in ("Save draft", "Delete 3 files", "Delete files", "Hello Ann", "Close all"):
            with self.subTest(words=words):
                self.assertEqual(self.app.look(words), ("there", None))

    def test_only_the_capitals_differ(self):
        self.assertEqual(self.app.look("Sign Out"), ("capitals", "Sign out"))

    def test_not_there(self):
        for words in ("Keep draft", "Save", "Delete"):
            with self.subTest(words=words):
                self.assertEqual(self.app.look(words), ("missing", None))

    def test_a_gap_does_not_swallow_a_whole_sentence(self):
        app = tool.App([("a", "{name} message")])
        self.assertEqual(app.look("Ann's message"), ("there", None))
        self.assertEqual(app.look("Edit message or view original message"), ("missing", None))

    def test_a_string_that_is_only_a_gap_matches_nothing(self):
        self.assertEqual(tool.App([("a", "{name}"), ("b", "%s: %s")]).look("Anything"), ("missing", None))


if __name__ == "__main__":
    unittest.main()
