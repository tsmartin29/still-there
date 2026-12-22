#!/usr/bin/env python3
"""still-there: are the words your manual quotes still in the app?"""
import argparse
import contextlib
import difflib
import functools
import html
import json
import os
import re
import subprocess
import sys
from collections import namedtuple

Quote = namedtuple("Quote", "path line words")
Gone = namedtuple("Gone", "when now")                         # when: the commit, its day and its first line. now: what the app says instead, or None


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
            if _letters(part) > 1:                             # a number or a sign is not a word
                out.append(Quote(path, text.count("\n", 0, at) + 1, part))
    return out


def _letters(words):
    return len(re.findall(r"[^\W\d_]", words))


STRAIGHT = str.maketrans("‘’“”", "''\"\"")


@functools.lru_cache(maxsize=200000)                          # the versions of a file have most of their words in common
def plain(words):
    """The words alone: without tags, links, code marks and quotes around them, or the colon or dots after them."""
    words = html.unescape(re.sub(r"</?\w[^>]*>", "", words)).translate(STRAIGHT)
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
LINES = {                                                      # how the files with an app's words look: (key, words)
    ".strings": re.compile(r"^\s*%s\s*=\s*%s\s*;" % (STRING, STRING), re.M),
    ".properties": re.compile(r"^\s*([\w.\-]+)\s*=\s*([^\n]+)$", re.M),
    ".xml": re.compile(r"<(?:string|item|source|value)\b(?:[^>]*?name=\"([^\"]*)\")?[^>]*>(.*?)</(?:string|item|source|value)>", re.S),
}
SAME = {".arb": ".json", ".yaml": ".yml", ".ini": ".properties", ".ftl": ".properties", ".xlf": ".xml", ".xliff": ".xml", ".resx": ".xml", ".pot": ".po"}
QUOTED = re.compile(r"\"((?:\\.|[^\"\\\n])*)\"|'((?:\\.|[^'\\\n])*)'|`([^`]*)`")
TAGGED = re.compile(r"(?<=>)([^<>{}]*[^\s<>{}][^<>{}]*)(?=[<{])|(?<=\})([^<>{}]*[^\s<>{}][^<>{}]*)(?=<)")      # between tags, or a tag and a {value}


def app_strings(path, text):
    """[(key or None, words)] of a file with the app's words. Raises ValueError when it is a broken one."""
    kind = os.path.splitext(path)[1].lower()
    kind = SAME.get(kind, kind)
    if kind == ".json":
        found = _leaves(json.loads(text))
    elif kind == ".po":
        found = _gettext(text)
    elif kind == ".yml":
        found = _yaml(text)
    elif kind in LINES:
        found = [(k or None, _unescape(w)) for k, w in LINES[kind].findall(text)]
    else:
        found = [(None, _unescape(w)) for _, w in sorted(_code(text))]
    return [(k, w) for k, w in ((k, plain(w)) for k, w in found) if w]


def _code(text, at=0):
    """[(where, text)] for all that stands in quotes, also in quotes inside quotes, and between tags"""
    for m in QUOTED.finditer(text):
        words = m.group(0)[1:-1]
        yield at + m.start(), words
        if re.search(r"[\"'`]", words):
            yield from _code(words, at + m.start() + 1)
    for m in TAGGED.finditer(text):
        if m.end() - m.start() < 400:                          # more than that is code
            yield at + m.start(), next(g for g in m.groups() if g)


def _leaves(node, key=""):
    if isinstance(node, str):
        yield key, node
    elif isinstance(node, (dict, list)):
        for k, v in node.items() if isinstance(node, dict) else enumerate(node):
            yield from _leaves(v, "%s.%s" % (key, k))


def _gettext(text):
    """The texts of a .po or .pot file. The msgid is the English text in most projects and only a key in others, so both sides count."""
    key = ""
    for what, words in re.findall(r"^(msgid|msgid_plural|msgstr(?:\[\d+\])?)\s+((?:\"(?:\\.|[^\"\\])*\"\s*)+)", text, re.M):
        words = _no_accelerator(_unescape("".join(re.findall(STRING, words))))
        if what == "msgid":
            key = words
        if key:                                                # without one it is the head of the file
            yield None if what.startswith("msgid") else "%s %s" % (key, what), words


def _yaml(text):
    above = []                                                 # [(how far in, key)] of the lines this one belongs to
    for indent, key, words in re.findall(r"^([ \t]*)([\w.\-]+):(?:[ \t]+([^\n]*?))?[ \t]*$", text, re.M):
        while above and above[-1][0] >= len(indent):
            above.pop()
        above.append((len(indent), key))
        if words and not re.match(r"[#&*|>\[{]", words):
            yield ".".join(k for _, k in above), _unescape(re.sub(r"^([\"'])(.*)\1$", r"\2", words))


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
            if _letters("".join(parts)) > 1:
                self.gaps.append((_letters("".join(parts)), max(parts, key=len), re.compile(r"\s*(?:.+?)?\s*".join(map(re.escape, parts))), words))
        self.known = {}

    def look(self, words):
        """-> ("there", None), ("capitals", how the app writes it) or ("missing", None)"""
        return ("there", None) if self.find(words) else ("capitals", self.lower[words.lower()]) if words.lower() in self.lower else ("missing", None)

    def find(self, words):
        """The app's own string that says this, or None."""
        if words not in self.known:
            self.known[words] = words if words in self.exact else next(
                (own for letters, part, pattern, own in self.gaps
                 if part in words and 2 * letters >= _letters(words) and pattern.fullmatch(words)), None)      # the gap takes a name, not a sentence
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
    """{words: Gone} for everything that went out of this file (also under an older name) or folder, the last time it did."""
    gone = {}
    with _files_as_they_were(repo) as read:
        strings = functools.lru_cache(maxsize=500)(lambda name, blob: _readable(name, read(blob)))
        steps = [("not committed yet", name, git(repo, "rev-parse", "HEAD:./" + name).strip(), name, None)
                 for name in git(repo, "diff", "--relative", "--name-only", "--diff-filter=MD", "HEAD", "--", path).split("\n") if name]
        for when, old_name, old, new_name, new in [*steps, *_steps(repo, path, since)]:      # the newest first
            before = strings(old_name, old)
            after = strings(new_name, new) if new else _readable(new_name, _on_disk(repo, new_name))
            if before is not None and after is not None:
                for words, now in _went(before, after):
                    gone.setdefault(words, Gone(when, now))
    return gone


def _steps(repo, path, since):
    """[(when, name before, blob before, name after, blob after)] for every file a commit changed, the newest first"""
    one_file = ["--follow"] if os.path.isfile(os.path.join(repo, path)) else []
    log = git(repo, "log", "--format=%x01%H %cs %s", "--raw", "--no-abbrev", "-M", *one_file, *(["--since=" + since] if since else []), "--", path)
    for commit in log.split("\x01")[1:]:
        head, _, files = commit.partition("\n")
        for old, new, names in re.findall(r"^:\d+ \d+ (\w+) (\w+) \w+\t([^\n]+)$", files, re.M):
            names = names.split("\t")
            yield "%s %s" % (head[:9], head[41:].strip()[:81]), names[0], old, names[-1], new


@contextlib.contextmanager
def _files_as_they_were(repo):
    """A function that reads a file from the history. One git process does it for all of them."""
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=repo, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as pipe:
        def read(blob):
            if not blob.strip("0"):
                return ""
            pipe.stdin.write(blob.encode() + b"\n")
            pipe.stdin.flush()
            head = pipe.stdout.readline().split()
            return "" if head[-1] == b"missing" else pipe.stdout.read(int(head[-1]) + 1).decode("utf-8", "replace")
        yield read
        pipe.stdin.close()


def _on_disk(repo, name):
    try:
        with open(os.path.join(repo, name), encoding="utf-8", errors="replace") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def _readable(name, text):
    """The words of one version of a file. None when that version was broken, so it says nothing about what went away."""
    try:
        return app_strings(name, text) if text else []
    except ValueError:
        return None


def _went(before, after):
    """[(words, what stands in their place or None)] for all that is in the one version and not in the other"""
    left, old, new = {w for _, w in after}, dict(before), dict(after)
    lost = [(k, w) for k, w in before if w not in left]
    if not lost:
        return []
    twice = {k for pairs in (before, after) for k in _more_than_once(k for k, _ in pairs)}
    out = [(w, new.get(k) if k not in twice and old.get(k) == w else None) for k, w in lost if k]
    if len(out) < len(lost):                                   # texts without a key: what stands in the same spot
        a, b = [w for k, w in before if not k], [w for k, w in after if not k]
        for how, i, j, m, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if how in ("replace", "delete"):
                out += [(w, b[m + x] if j - i == n - m else None) for x, w in enumerate(a[i:j]) if w not in left]
    return out


def _more_than_once(keys):
    seen, twice = set(), set()
    for k in keys:
        (twice if k in seen else seen).add(k)
    return twice


def says_now(app, gone, words):
    """What the app says today, when the words that took their place were changed again."""
    for _ in range(50):                                        # never round in circles
        if not words or words in app.exact:
            return words
        words = gone[words].now if words in gone else None
    return None


def how_far_back(repo, words, since):
    """In words, how much of the past it can see."""
    if git(repo, "rev-parse", "--is-shallow-repository").strip() == "true":
        return " or in the short history of this copy"
    if since and any(git(repo, "rev-list", "--count", "HEAD", "--", p) != git(repo, "rev-list", "--count", "--since=" + since, "HEAD", "--", p) for p in words):
        return " since " + since
    return ", now or before"


# ---------------------------------------------------------------- the command

def check(manuals, repo, words, since=None):
    """-> ([(quote, how, more)], files it could not read). how: there, capitals, gone, unknown."""
    strings, unread = [], []
    for path in words:
        files = [f for f in git(repo, "ls-files", "-z", "--", path).split("\0") if f and os.path.isfile(os.path.join(repo, f))]
        if not files:
            raise GitError("no words in %s (it has to be in git)" % path)
        for f in files:
            try:
                strings += app_strings(f, _on_disk(repo, f))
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
                how, more = ("gone", (gone[own], says_now(app, gone, gone[own].now))) if own else ("unknown", None)
            out.append((q, how, more))
    return out, unread


def show(got, everything, back):
    for q, how, more in got:
        place = '%s:%d  "%s"' % q
        if how == "gone":
            print("%s is %s  (%s)" % (place, 'now "%s"' % more[1] if more[1] else "gone", more[0].when))
        elif everything and how == "capitals":
            print('%s is written "%s" in the app' % (place, more))
        elif everything and how == "unknown":
            print("%s was not found in the app%s" % (place, back))
    n = {how: sum(h == how for _, h, _ in got) for how in ("there", "capitals", "gone", "unknown")}
    print("still-there: %d quoted, %d in the app%s, %d gone from it, %d not found in it%s" % (
        len(got), n["there"] + n["capitals"], " (%d with other capitals)" % n["capitals"] if n["capitals"] else "", n["gone"], n["unknown"], back))
    return n["gone"]


def main(argv=None):
    ask = argparse.ArgumentParser(prog="still_there.py", description="Are the words your manual quotes still in the app?")
    ask.add_argument("manual", nargs="+", help="Markdown or reStructuredText files, or folders with them")
    ask.add_argument("--words", action="append", required=True, metavar="PATH", help="a file or folder with the words the app shows, for example app/i18n/en.json (may be given more than once)")
    ask.add_argument("--repo", default=".", help="where the app is, when the manual lives somewhere else (default: here)")
    ask.add_argument("--since", metavar="DATE", help='how far back to look for words that went away, for example "1 year ago" (default: the whole history)')
    ask.add_argument("--all", action="store_true", help="also list the words that differ in capitals, and those that were not found in the app at all")
    given = ask.parse_args(argv)
    try:
        try:
            git(given.repo, "rev-parse", "--git-dir")
        except (GitError, OSError):
            raise GitError("%s is not in a git project" % ("this folder" if given.repo == "." else given.repo))
        got, unread = check(given.manual, given.repo, given.words, given.since)
        back = how_far_back(given.repo, given.words, given.since)
    except GitError as e:
        print("still-there: %s" % str(e).split("\n")[0], file=sys.stderr)
        return 2
    gone, short = show(got, given.all, back), "short history" in back
    for path in unread:
        print("could not read %s" % path)
    if short:
        print("this copy has a short history, so words that went away before it starts cannot be seen (git fetch --unshallow)")
    elif back.startswith(" since"):
        print('looked no further back than "%s", so words that went away earlier are among those not found' % given.since)
    return 1 if gone else 2 if unread or short else 0


if __name__ == "__main__":
    sys.exit(main())
