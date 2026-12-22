#!/usr/bin/env python3
"""still-there: are the words your manual quotes still in the app?"""
import argparse
import html
import json
import os
import re
import subprocess
import sys
from collections import namedtuple

Quote = namedtuple("Quote", "path line words")
Gone = namedtuple("Gone", "commit date subject now")          # now: what the app says instead, or None


# ---------------------------------------------------------------- the manual

MANUALS = (".md", ".mdx", ".markdown", ".rst")
SKIP = {".git", "node_modules", "vendor"}
NOT_TEXT = re.compile(r"^(```|~~~).*?^\1[^\n]*$|<!--.*?-->|(?<!`)(`+)(?!`)[^`]*?(?:\*\*|__)[^`]*?(?<!`)\2(?!`)", re.S | re.M)
BOLD = re.compile(r"(?<![*\\])\*\*(?=\S)((?:(?!\n\s*\n).)+?)(?<=\S)\*\*(?!\*)|(?<![\w\\])__(?=\S)((?:(?!\n\s*\n).)+?)(?<=\S)__(?!\w)", re.S)
ROLE = re.compile(r":(?:guilabel|menuselection):`([^`]+)`")
ARROWS = re.compile(r"\s*(?:-->|->|=>|>|→|›|»)\s*")


def quoted(path, text):
    """The words this manual page quotes from the app: what is bold, and in reStructuredText also :guilabel: and :menuselection:."""
    text = NOT_TEXT.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)
    found = [(m.start(), m.group(1) or m.group(2)) for m in BOLD.finditer(text)]
    if path.endswith(".rst"):
        found += [(m.start(), _no_accelerator(m.group(1))) for m in ROLE.finditer(text)]
    out = []
    for at, words in sorted(found):
        for part in ARROWS.split(html.unescape(re.sub(r"</?\w[^>]*>", "", words))):
            part = plain(part)
            if len(re.findall(r"[^\W\d_]", part)) > 1:         # a number or a sign is not a word
                out.append(Quote(path, text.count("\n", 0, at) + 1, part))
    return out


def plain(words):
    """The words alone: without tags, links, code marks and quotes around them, or the colon or dots after them."""
    words = html.unescape(re.sub(r"</?\w[^>]*>", "", words))
    words = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", words)
    words = re.sub(r"\s+", " ", words.replace("`", "").replace("\\", ""))
    return words.strip(" \"'“”‘’«»*_").rstrip(" :;,.…").rstrip("\"'“”‘’»*_")


def _no_accelerator(words):
    """&Save -> Save, R&&D -> R&D"""
    return re.sub(r"&(&|(?=\w))", lambda m: m.group(1), words)


def manual(paths):
    """Every manual page under these files and folders."""
    for path in paths:
        if os.path.isfile(path):
            yield path
        for folder, folders, files in os.walk(path):
            folders[:] = sorted(set(folders) - SKIP)
            yield from (os.path.join(folder, f) for f in sorted(files) if f.endswith(MANUALS))


# ---------------------------------------------------------------- the app

STRING = r'"((?:\\.|[^"\\])*)"'
LINES = {                                                      # how one line of a file with words looks: (key, words)
    ".json": re.compile(r"^\s*%s\s*:\s*%s" % (STRING, STRING), re.M),
    ".strings": re.compile(r"^\s*%s\s*=\s*%s\s*;" % (STRING, STRING), re.M),
    ".yml": re.compile(r"^\s*([\w.\-]+):[ \t]+[\"']?([^\s\"'#&*|>\[{][^\n]*?)[\"']?[ \t]*$", re.M),
    ".properties": re.compile(r"^\s*([\w.\-]+)\s*=\s*([^\n]+)$", re.M),
    ".xml": re.compile(r"<(?:string|item|source|value)\b(?:[^>]*?name=\"([^\"]*)\")?[^>]*>(.*?)</(?:string|item|source|value)>", re.S),
    ".po": re.compile(r"^(msgid|msgid_plural)\s+((?:%s\s*)+)" % STRING.replace("((?:", "(?:(?:"), re.M),
}
SAME = {".arb": ".json", ".yaml": ".yml", ".ini": ".properties", ".ftl": ".properties", ".xlf": ".xml", ".xliff": ".xml", ".resx": ".xml", ".pot": ".po"}
CODE = re.compile(r"\"((?:\\.|[^\"\\\n])+)\"|'((?:\\.|[^'\\\n])+)'|`([^`]+)`|>([^<>{}]*[^\s<>{}][^<>{}]*)<")


def app_strings(path, text):
    """[(key or None, words)] of a file with the app's words. Raises ValueError when it is a broken one."""
    if path.endswith((".json", ".arb")):
        return [(k, plain(s)) for k, s in _leaves(json.loads(text)) if plain(s)]
    return _strings(path, text)


def _strings(path, text):
    """The same for any piece of such a file, for example the lines one commit took out."""
    kind = os.path.splitext(path)[1].lower()
    kind = SAME.get(kind, kind)
    if kind not in LINES:
        return [(None, plain(_unescape(next(g for g in m.groups() if g)))) for m in CODE.finditer(text)]
    out = []
    for key, words in LINES[kind].findall(text):
        if kind == ".po":                                      # a long text stands on several lines, each in quotes
            key, words = None, _no_accelerator("".join(re.findall(STRING, words)))
        out.append((key, plain(_unescape(words))))
    return [(k, w) for k, w in out if w]


def _leaves(node, key=None):
    if isinstance(node, str):
        yield key, node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from _leaves(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from _leaves(v, key)


def _unescape(words):
    return re.sub(r"\\(u[0-9a-fA-F]{4}|.)", lambda m: chr(int(m.group(1)[1:], 16)) if len(m.group(1)) == 5 else {"n": " ", "t": " "}.get(m.group(1), m.group(1)), words)


GAP = re.compile(r"\$?\{(?:[^{}]|\{[^{}]*\})*\}\}?|%(?:\d+\$)?(?:\(\w+\))?[sd@]")


class App:
    """What the app says: finds words in it, also where the app puts a name or a number into them."""

    def __init__(self, strings):
        self.exact = {w for _, w in strings}
        self.lower = {w.lower(): w for w in sorted(self.exact)}
        self.gaps = []
        for words in sorted(w for w in self.exact if GAP.search(w)):
            parts = [p.strip() for p in GAP.split(words)]
            if len(re.findall(r"[^\W\d_]", "".join(parts))) > 1:
                self.gaps.append((max(parts, key=len), re.compile(r"\s*(?:.+?)?\s*".join(map(re.escape, parts))), words))
        self.known = {}

    def look(self, words):
        """-> ("there", None), ("capitals", how the app writes it) or ("missing", None)"""
        return ("there", None) if self.find(words) else ("capitals", self.lower[words.lower()]) if words.lower() in self.lower else ("missing", None)

    def find(self, words):
        """The app's own string that says this, or None."""
        if words not in self.known:
            self.known[words] = words if words in self.exact else next(
                (own for part, pattern, own in self.gaps if part in words and pattern.fullmatch(words)), None)
        return self.known[words]


# ---------------------------------------------------------------- what the app used to say

class GitError(Exception):
    pass


def git(repo, *args):
    run = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=repo, capture_output=True, encoding="utf-8", errors="replace")
    if run.returncode:
        raise GitError(run.stderr.strip() or "git %s failed" % args[0])
    return run.stdout


def used_to_say(repo, path, since=None):
    """{words: Gone} for everything a commit took out of this file (also under an older name) or folder, the last time it went away."""
    one_file = ["--follow"] if os.path.isfile(os.path.join(repo, path)) else []
    log = git(repo, "log", "--format=%x01%H %cs %s", "-p", "-U0", "-M", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", *one_file,
              *(["--since=" + since] if since else []), "--", path)
    gone = {}
    for commit in log.split("\x01")[1:]:
        head, _, diff = commit.partition("\n")
        name, date, subject = (head.split(" ", 2) + [""])[:3]
        out, new = [], []                                      # [(key, words, what stands in its place in the same spot)], [(key, words)]
        for piece in re.split(r"^(?=@@ |diff --git )", diff, flags=re.M):
            m = re.search(r"^--- a/([^\t\n]+)", piece, re.M)
            file = m.group(1) if m else file if piece.startswith("@@") else path
            if piece.startswith("@@"):
                old, now = (_strings(file, "\n".join(l[1:] for l in piece.split("\n")[1:] if l.startswith(sign))) for sign in "-+")
                out += [(k, w, now[i][1] if len(old) == len(now) else None) for i, (k, w) in enumerate(old)]
                new += now
        by_key = {k: w for k, w in new if k}
        for key, words, instead in out:
            if words not in gone:                              # the newest commit comes first
                gone[words] = Gone(name[:9], date, subject, by_key.get(key) if key else instead)
    return gone


def says_now(app, gone, words):
    """What the app says today, when the words that took their place were changed again."""
    for _ in range(50):                                        # never round in circles
        if not words or words in app.exact:
            return words
        words = gone[words].now if words in gone else None
    return None


# ---------------------------------------------------------------- the command

def check(manuals, repo, words, since=None):
    """-> ([(quote, how, more)], files it could not read). how: there, capitals, gone, never."""
    strings, unread = [], []
    for path in words:
        files = [f for f in git(repo, "ls-files", "-z", "--", path).split("\0") if f and os.path.isfile(os.path.join(repo, f))]
        if not files:
            raise GitError("no words in %s" % path)
        for f in files:
            try:
                with open(os.path.join(repo, f), encoding="utf-8") as h:
                    strings += app_strings(f, h.read())
            except ValueError:
                unread.append(f)
    pages = [p for m in manuals for p in manual([m])]
    if not pages:
        raise GitError("no manual in %s" % ", ".join(manuals))
    app, out, gone, before = App(strings), [], None, None
    for page in pages:
        with open(page, encoding="utf-8", errors="replace") as h:
            quotes = quoted(page, h.read())
        for q in quotes:
            how, more = app.look(q.words)
            if how == "missing":
                if gone is None:
                    gone = {w: g for path in reversed(words) for w, g in used_to_say(repo, path, since).items()}
                    before = App([(None, w) for w in gone])
                own = before.find(q.words)
                how, more = ("gone", (gone[own], says_now(app, gone, gone[own].now))) if own else ("never", None)
            out.append((q, how, more))
    return out, unread


def show(got, everything):
    for q, how, more in got:
        place = '%s:%d  "%s"' % q
        if how == "gone":
            g, now = more
            print("%s is %s  (%s %s %s)" % (place, 'now "%s"' % now if now else "gone", g.commit, g.date, g.subject[:70]))
        elif everything and how == "capitals":
            print('%s is written "%s" in the app' % (place, more))
        elif everything and how == "never":
            print("%s was never one of the app's words" % place)
    n = {how: sum(h == how for _, h, _ in got) for how in ("there", "capitals", "gone", "never")}
    print("still-there: %d quoted, %d in the app%s, %d gone from it, %d never the app's" % (
        len(got), n["there"] + n["capitals"], " (%d with other capitals)" % n["capitals"] if n["capitals"] else "", n["gone"], n["never"]))
    return n["gone"]


def main(argv=None):
    ask = argparse.ArgumentParser(prog="still_there.py", description="Are the words your manual quotes still in the app?")
    ask.add_argument("manual", nargs="+", help="Markdown or reStructuredText files, or folders with them")
    ask.add_argument("--words", action="append", required=True, metavar="PATH", help="a file or folder with the words the app shows, for example app/i18n/en.json (may be given more than once)")
    ask.add_argument("--repo", default=".", help="where the app is, when the manual lives somewhere else (default: here)")
    ask.add_argument("--since", metavar="DATE", help='how far back to look for words that went away, for example "1 year ago" (default: the whole history)')
    ask.add_argument("--all", action="store_true", help="also list the words that differ in capitals, and those that were never the app's")
    given = ask.parse_args(argv)
    try:
        got, unread = check(given.manual, given.repo, given.words, given.since)
        short = git(given.repo, "rev-parse", "--is-shallow-repository").strip() == "true"
    except GitError as e:
        print("still-there: %s" % e, file=sys.stderr)
        return 2
    gone = show(got, given.all)
    for path in unread:
        print("could not read %s" % path)
    if short:
        print("this copy has a short history, so words that went away before it starts cannot be seen (git fetch --unshallow)")
    return 1 if gone else 2 if unread or short else 0


if __name__ == "__main__":
    sys.exit(main())
