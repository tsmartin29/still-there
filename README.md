# still-there

Are the words your manual quotes still in the app?

The manual says: press **Save draft**. Then the key is renamed to "Keep draft", and the manual is wrong from that day on. No test fails, and the first person to notice is somebody who needs help.

still-there reads the words your manual puts in **bold** and looks for them among the words the app shows. When the app *used to* say them, it names the commit that took them away and what the app says now.

It is one file for Python 3.9 or newer, with nothing to install. It needs git, and no browser.

Made by Tommy Martin.

## An example

A page of the manual:

```markdown
Press **Save draft** to keep your work, or **Share** to send it.
**Never** share a draft with a customer.

To take everything with you, press **Export all**.
```

```
$ python3 still_there.py docs --words app/i18n/en.json
docs/share.md:1  "Save draft" is now "Keep draft"  (3f2a1c9d0 2026-11-02 Say what the key does)
docs/share.md:4  "Export all" is gone  (77aa01e2b 2026-10-14 One export is enough)
still-there: 4 quoted, 1 in the app, 2 gone from it, 1 never the app's
```

Exit code 0 means every quoted word is still there, 1 means some are gone, 2 means the check could not see enough to say so.

## Why it looks at the history

Bold is also used to stress a word, like **Never** in the example. A check that reports every bold word it cannot find reports those as well. So still-there only reports words that the app once had and has no longer. `--all` lists the rest.

## What it reads

| | What is read |
|---|---|
| The manual | Markdown (`.md`, `.mdx`): bold. reStructuredText: bold, `:guilabel:` and `:menuselection:`. A menu path such as **Settings > Users** counts as two. Code blocks are skipped. |
| The app's words | `.json`, `.arb`, `.po`, `.pot`, `.yml`, `.properties`, `.ini`, `.ftl`, Apple `.strings`, Android `.xml`, `.xliff`, `.resx`. Any other file is read as code: the texts in quotes and between tags. |

Give `--words` more than once for more than one file or folder. A file with the app's words is better than a folder with all its code: it is quicker and finds less by chance. With a large folder, `--since "1 year ago"` keeps it quick. "Delete {count} files" in the app matches "Delete 3 files" in the manual.

When the manual lives in another repository: `python3 still_there.py ../manual --repo ../app --words i18n/en.json`.

## In GitHub Actions

```yaml
- uses: actions/checkout@v7
  with:
    fetch-depth: 0        # the whole history, or it cannot know what the app used to say
- run: python3 still_there.py docs --words app/i18n/en.json
```

## What is different

- In 2005 a KDE author [compared](https://mail.kde.org/pipermail/kde-doc-english/2005-August/003067.html) the menu and button names in KDE's manuals with its translation files every night. The idea is that old.
- Dify keeps [instructions for an AI agent](https://github.com/langgenius/dify-docs/tree/main/.claude/skills/dify-docs-terminology-check) that compares its manual with its app.
- [docrot](https://github.com/dager23/docrot) and [stale-cli](https://www.npmjs.com/package/stale-cli) check the commands, file paths and code names in a project's documentation. Use them for those.

What I did not find in December 2026 is one small tool that checks the words on the screen for any project, gives the same answer every time, and says when a word went away.

## Tried on open projects

On December 22, 2026, on the manuals of two well-known projects, each against the words of its own app:

| | Quoted | In the app | Never the app's | Reported | Right | False alarm |
|---|---|---|---|---|---|---|
| Zulip, web app, one year back | 1,783 | 1,409 | 369 | 5 | 4 | 1 |
| Immich, whole history | 104 | 52 | 50 | 2 | 1 | 1 |

- Zulip renamed a section of its channel settings from "Subscription permissions" to "Subscription management" in July. Other help pages have the new name, one still has the old one.
- In three places Zulip's help says to click **back to channels**. Since March the link says "Back".
- Immich's guide says to select **Scan New Library Files**. The menu has said "Scan" since September 2024.
- Both false alarms are words that the app once had and that mean something else on the page.

A check without the history would have reported 426 places instead of 7, with the same five right ones among them.

[Every one is listed](proof/open-projects.md) with its verdict and a link. The verdicts are those of an AI agent, Claude, that looked up each one. The rules were not changed after seeing these projects.

## Limits

- A short word such as "Open" may still be somewhere in the app after the key in question has gone. Then nothing is reported.
- Words that the app puts together while it runs are never found, so they are never reported either.
- It does not know on which screen a word stands, and it does not read pictures.
- Bold words that the app once had by chance can be reported wrongly.

## Tests

```bash
python3 -m unittest discover -s tests
```

45 tests, no packages needed. They run on Python 3.9, 3.12 and 3.15, and they run the example on this page too.
