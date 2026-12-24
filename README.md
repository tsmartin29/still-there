# still-there

Are the words your manual quotes still in the app?

The manual says: press **Save draft**. Then the key is renamed to "Keep draft", and the manual is wrong from that day on. No test fails, and the first person to notice is somebody who needs help.

still-there reads the words your manual puts in **bold** and looks for them among the words the app shows. When the app *used to* say them, it names the commit that took them away and what the app says now.

Made by Tommy Martin.

## Get it

It is one file, for Python 3.9 or newer, with nothing to install:

```bash
curl -O https://raw.githubusercontent.com/tsmartin29/still-there/main/still_there.py
```

Put the file anywhere and run it inside your project. The app's words have to be in git, because the tool reads their history. It needs no browser.

## An example

The words of an app, in `app/i18n/en.json`:

```json
{
  "save": "Keep draft",
  "share": "Share"
}
```

A page of its manual, `docs/share.md`:

```markdown
Press **Save draft** to keep your work, or **Share** to send it.
**Never** share a draft with a customer.

To take everything with you, press **Export all**.
```

```
$ python3 still_there.py docs --words app/i18n/en.json
docs/share.md:1  "Save draft" is now "Keep draft"  (3f2a1c9d0 2026-11-02 Say what the key does)
docs/share.md:4  "Export all" is gone  (77aa01e2b 2026-10-14 One export is enough)
still-there: 4 quoted, 1 in the app, 2 gone from it, 1 not found in it, now or before
```

The last one is **Never**. Bold is also used to stress a word, and a check that reports every bold word it cannot find would report that as well. So still-there only reports words that the app once had and has no longer. `--all` lists the others, so that you can look at them yourself.

## What the exit code means

| Code | Meaning |
|---|---|
| 0 | No quoted word has gone from the app. |
| 1 | Some have. |
| 2 | The tool could not look: no manual, no words, a file it could not read, or a copy of the project without its history. Also when not one quoted word is in the app: then `--words` may name the wrong file. |

## What it reads

**In the manual:** what is bold in Markdown (`.md`, `.mdx`) and reStructuredText, and `:guilabel:` and `:menuselection:` in the latter. A menu path such as **Settings > Users** counts as two. Code blocks are skipped.

**In the app:** `.json`, `.arb`, `.po`, `.pot`, `.yml`, `.properties`, `.ini`, `.ftl`, Apple `.strings`, Android `.xml`, `.xliff` and `.resx`. Any other file is read as code: the texts in quotes and between tags. Files may be in UTF-8 or UTF-16.

Good to know:

- Give `--words` once for each file or folder. Prefer the one file with all the app's words, when there is one. A folder full of code takes longer, and the words in it are not all on the screen.
- When the app has several languages, name the file in the language of the manual. In a folder with all of them, a German file that also says "Export" would hide that the English word is gone.
- `--since "1 year ago"` looks no further back than that, which helps with a large folder. The tool then says so, because older changes stay unseen.
- "Delete {count} files" in the app matches "Delete 3 files" in the manual.
- Capitals matter little: **Sign Out** for "Sign out" counts as in the app, and `--all` lists it. Straight and curly quotes are the same.
- Marks for shortcut letters do not matter: "&Save draft" and "_Save draft" in the app are "Save draft" in the manual.
- It follows words into the file or folder where they were before.
- A change you have not committed yet is reported too, as "not committed yet".
- When the manual lives in another repository: `python3 still_there.py ../manual --repo ../app --words i18n/en.json`.

## In GitHub Actions

With `still_there.py` in the top folder of your project:

```yaml
- uses: actions/checkout@v7
  with:
    fetch-depth: 0        # the whole history, or it cannot know what the app used to say
- run: python3 still_there.py docs --words app/i18n/en.json
```

## What is different

- In 2005 a KDE author [compared](https://mail.kde.org/pipermail/kde-doc-english/2005-August/003067.html) the menu and button names in KDE's manuals with its translation files every night.
- Dify keeps [instructions for an AI agent](https://github.com/langgenius/dify-docs/tree/main/.claude/skills/dify-docs-terminology-check) that compares its manual with its app.
- [docrot](https://github.com/dager23/docrot) and [stale-cli](https://www.npmjs.com/package/stale-cli) check the commands, file paths and code names in a project's documentation. Use them for those.

In December 2026 I did not find a small tool that checks the words on the screen for any project, gives the same answer every time, and says when a word went away.

## Tried on open projects

On December 22, 2026, on the manuals of two well-known projects, each against the words of its own app:

| | Quoted | In the app | Not found | Reported | Right | False alarm |
|---|---|---|---|---|---|---|
| Zulip, web app, one year back | 1,783 | 1,370 | 407 | 6 | 5 | 1 |
| Immich, whole history | 104 | 36 | 65 | 3 | 1 | 2 |

- Zulip renamed a section of its channel settings from "Subscription permissions" to "Subscription management" in July. Other help pages have the new name, one still has the old one.
- Zulip's help on exporting data says **Public data only**. Since January the choice says "Public data".
- In three places Zulip's help says to click **back to channels**. Since March the link says "Back".
- Immich's guide says to select **Scan New Library Files**. The menu has said "Scan" since September 2024.
- All three false alarms are words that the app once had and that mean something else on the page.

A check without the history would have reported 481 places instead of 9, with the same six right ones among them.

[Every one is listed](proof/open-projects.md) with its verdict and a link. The verdicts are those of an AI agent, Claude, that looked up each one.

These numbers are from a second try. After the first one, an AI agent that had never seen the tool found renamed words that it missed. The repairs were tested on small examples and checked on these same two projects, so it may do worse on a project it has never seen.

It did: on a third project it saw 2 of 76 bold words, because it skipped those that stand between two pieces of `code`. That is repaired since December 24, 2026. The table above is from before that repair, so the tool now quotes more words than it says.

## Limits

- A short word such as "Open" may still be somewhere in the app after the key in question has gone. Then nothing is reported.
- Words that the app puts together while it runs are never found, so they are never reported either.
- It does not know on which screen a word stands, and it does not read pictures.
- A bold word that the app once had by chance is reported although nothing is wrong.

## Tests

```bash
python3 -m unittest discover -s tests
```

81 tests, no packages needed. They run on Python 3.9, 3.12 and 3.15, and they run the example on this page too.
