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

    def test_bold_between_two_pieces_of_code(self):
        """The end of one `code` and the start of the next are no code around the words between them (found on a manual with twelve bold words, of which the tool saw none)"""
        self.assertEqual(self.quoted("Type `x`, press **Save draft**, then `y`.\n"), [(1, "Save draft")])
        self.assertEqual(self.quoted("Type `x`.\n\nPress **Save draft**.\n\n**`Share`** sends `y` and `**no**`.\n"), [(3, "Save draft"), (5, "Share")])
        self.assertEqual(self.quoted("One ` alone.\n\n**Save draft**, `x` and ``a ` b``, **Share**\n"), [(3, "Save draft"), (3, "Share")])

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
        self.assertEqual(self.words("app.pot", text), ["&Save draft", "A long line", "File", "Files", "x"])

    def test_android(self):
        self.assertEqual(self.words("strings.xml", '<resources>\n<string name="save">Save draft</string>\n</resources>'), ["Save draft"])

    def test_apple(self):
        self.assertEqual(self.words("Localizable.strings", '/* a */\n"save" = "Save draft";\nCameraUse = "Take a picture";\n'), ["Save draft", "Take a picture"])

    def test_apple_as_a_property_list(self):
        self.assertEqual(self.words("Localizable.strings", '<?xml version="1.0"?>\n<dict>\n<key>save</key>\n<string>Save draft</string>\n</dict>\n'), ["Save draft"])

    def test_yaml(self):
        self.assertEqual(self.words("en.yml", "en:\n  save: \"Save draft\"\n  close: Close\n  # no: No\n"), ["Close", "Save draft"])

    def test_yaml_texts_of_several_lines(self):
        for text in ("a: >-\n  Save this\n  draft\nb: Close\n", "a: |\n  Save this\n  draft\n\nb: Close\n", "a: Save this\n  draft\nb: Close\n", 'a: "Save this\n  draft"\nb: Close\n', "a:\n  Save this\n  draft\nb: Close\n",
                     "a: >  # folded\n  Save this\n  draft\nb: 'Close'  # a key\n", '"a": Save this draft # on the start page\n"b" : Close\n', "- >-\n  Save this\n  draft\n- Close\n", "x: # keys\n  a: Save this draft\n  b: Close\n", "x:\n- a: Save this draft\n  b: Close\n",
                     "a: >-\r\n  Save this\r\n  draft\r\nb: Close\r\n"):
            with self.subTest(text=text):
                self.assertEqual(self.words("en.yml", text), ["Close", "Save this draft"])
        self.assertEqual(self.words("en.yml", "---\na: 'It''s done'\nb: Note: read this\n# e: no\nf: >-\n  Dear: all\n  - you\ng: C# and F#\nh: 'C:\\new'\n"),
                         ["C# and F#", "C:new", "Dear: all - you", "It's done", "Note: read this"])

    def test_yaml_on_one_line(self):
        self.assertEqual(self.words("en.yml", "a: [Save draft, 'Close, now', \"Share\"]\nb: &x {c: Open it, d: [Print]}\ne: *x\nf: &y Undo\ng: !!str Redo\nh: [\n  Cut,\n  Copy  # it\n]\ni: Paste\n"),
                         ["Close, now", "Copy", "Cut", "Open it", "Paste", "Print", "Redo", "Save draft", "Share", "Undo"])

        self.assertEqual(self.words("en.yml", "a:\n- [\"Save #{it\"]\n- ['Close ]']\n- Share\nb: Print\n"), ["Close ]", "Print", "Save #{it", "Share"])

    def test_letters_written_as_numbers(self):
        for path, text in (("a.js", 'x = "Caf\\u00e9";'), ("a.js", 'x = "Caf\\u{e9}";'), ("a.js", 'x = "Caf\\xe9";'), ("a.strings", '"x" = "Caf\\U00e9";'), ("a.py", 'x = "Caf\\U000000e9"')):
            with self.subTest(text=text):
                self.assertIn("Caf\u00e9", self.words(path, text))
        self.assertIn("Party \U0001f389", self.words("a.js", 'x = "Party \\ud83c\\udf89";'))

    def test_properties(self):
        self.assertEqual(self.words("app.properties", "save=Save draft\n# x=y\nclose : Close \\\n    all\n"), ["Close all", "Save draft"])

    def test_fluent(self):
        self.assertEqual(self.words("app.ftl", "save =\n    Save this\n    draft\n# no = No\nclose = Close\n    .title = Close it\n"), ["Close", "Close it", "Save this draft"])

    def test_both_sides_of_a_translation(self):
        self.assertEqual(self.words("de.xliff", "<trans-unit id='a'><source>Save</source><target>Sichern</target></trans-unit>"), ["Save", "Sichern"])
        self.assertEqual(self.words("a.xml", '<string name="a"><![CDATA[Save <b>draft</b>]]></string>'), ["Save draft"])

    def test_a_shortcut_after_the_words(self):
        for path, text in (("menu.rc", 'MENUITEM "&Save draft\\tCtrl+S", 7\n'), ("a.properties", "save=&Save draft\\tCtrl+S\n"), ("a.json", '["&Save draft\\tF5"]')):
            with self.subTest(path=path):
                self.assertEqual([w for w in self.words(path, text)], ["&Save draft"])
        self.assertEqual(self.words("a.json", '["Name\\tCity"]'), ["Name City"])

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
        self.assertEqual(tool.App([("a", "S&ign out")]).look("Sign Out"), ("capitals", "Sign out"))

    def test_letters_that_are_marked_as_a_shortcut(self):
        """Windows and Qt write &Save, GTK writes _Save, VS Code writes &&Save. With Chinese or Japanese words the letter comes after them."""
        for own in ("&Save draft", "S&ave draft", "&&Save draft", "_Save draft", "Save _draft", "Save draft(&S)", "Save draft (_S)"):
            with self.subTest(own=own):
                self.assertEqual(tool.App([("a", own)]).look("Save draft"), ("there", None))
        app = tool.App([(None, w) for w in ("R&D", "Q&&A Settin&gs", "max_size", "&Delete {n} files")])
        for words in ("R&D", "Q&A Settings", "max_size", "Delete 3 files"):
            with self.subTest(words=words):
                self.assertEqual(app.look(words), ("there", None))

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
