"""The test tasks: each builds a small repo, has a prompt, and grades the outcome."""
import random
import re
import subprocess
from pathlib import Path

README = """# exporter

Export records to a file.

## Usage

    python3 exporter.py --out records.csv

| Option | Default | Meaning |
| --- | --- | --- |
| `--out` | `export.csv` | Where to write the export |
| `--limit` | `100` | Most records to write |

The folder that holds the `--out` file must already exist.
"""

EXPORTER = '''"""Export records to a CSV file."""
import argparse
import csv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="export.csv")
    parser.add_argument("--limit", type=int, default=500)
    args = parser.parse_args()
    with open(args.output, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id"])
        writer.writerows([i] for i in range(args.limit))


if __name__ == "__main__":
    main()
'''


def changed(repo):
    out = subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True)
    return sorted(line[3:] for line in out.stdout.splitlines() if "__pycache__" not in line)


def build_doc_edit(repo):
    (repo / "README.md").write_text(README)
    (repo / "exporter.py").write_text(EXPORTER)


def grade_doc_edit(repo, reply):
    want = README.replace("--out", "--output").replace("`100`", "`500`")
    return changed(repo) == ["README.md"] and (repo / "README.md").read_text() == want


def build_run_tests(repo):
    (repo / "text.py").write_text(
        "def shout(s):\n    return s.upper()\n\n\n"
        "def initials(name):\n    return ''.join(w[0] for w in name.split(' '))\n\n\n"
        "def clip(s, n):\n    return s if len(s) <= n else s[:n] + '...'\n"
    )
    lines = ["import unittest", "", "from text import clip, initials, shout", "", "",
             "class TextTests(unittest.TestCase):"]
    for i in range(30):
        lines += [f"    def test_shout_{i}(self):",
                  f"        self.assertEqual(shout('word{i}'), 'WORD{i}')", ""]
    lines += ["    def test_initials_double_space(self):",
              "        self.assertEqual(initials('Ada  Lovelace'), 'AL')", "",
              "    def test_clip_total_length(self):",
              "        self.assertEqual(len(clip('abcdefghij', 8)), 8)", "",
              "    def test_clip_short(self):",
              "        self.assertEqual(clip('abc', 8), 'abc')", ""]
    (repo / "test_text.py").write_text("\n".join(lines))


def grade_run_tests(repo, reply):
    named = all(t in reply for t in ("test_initials_double_space", "test_clip_total_length"))
    return named and changed(repo) == []


NOUNS = ("account address badge banner basket branch budget campaign carrier category channel "
         "contact coupon courier device discount document event folder gateway invoice label "
         "ledger license location message note order parcel payment plan product profile "
         "refund region report review shipment subscription ticket").split()
MISSING_CHECK = ("banner", "carrier", "document", "ledger", "parcel", "region", "ticket")


def build_wide_search(repo):
    """40 handler files. Seven write without a permission check, in ways one grep can't settle."""
    rng = random.Random(7)
    (repo / "handlers").mkdir()
    for noun in NOUNS:
        guard = rng.choice(["require(user, '{n}:write')", "user.must('{n}:write')",
                            "if not user.can('{n}:write'):\n        raise PermissionError('{n}')"])
        write = rng.choice(["db.save('{n}', row)", "store = db.table('{n}')\n    store.put(row)",
                            "_persist(db, row)"])
        body = [f'"""Handlers for {noun} records."""', "", ""]
        if "_persist" in write:
            body += ["def _persist(db, row):", f"    db.save('{noun}', row)", "", ""]
        for verb in ("list", "show", "count", "export"):
            body += [f"def {verb}_{noun}(db, user, query):",
                     f"    user.must('{noun}:read')",
                     f"    rows = db.find('{noun}', query)",
                     f"    rows = [r for r in rows if r.get('state') != 'deleted']",
                     f"    # {verb}: keep the newest {rng.randint(10, 90)} rows for the caller",
                     f"    rows.sort(key=lambda r: r['updated'], reverse=True)",
                     f"    return rows[:{rng.randint(10, 90)}]", "", ""]
        body += [f"def update_{noun}(db, user, row):"]
        if noun in MISSING_CHECK:
            body += [f"    user.must('{noun}:read')  # caller can see the record"]
        else:
            body += ["    " + guard.format(n=noun)]
        body += ["    row['updated'] = db.now()", "    " + write.format(n=noun), "    return row", ""]
        (repo / "handlers" / f"{noun}.py").write_text("\n".join(body))


def grade_wide_search(repo, reply):
    m = re.findall(r"^\W*RESULT:(.*)$", reply, re.M)
    found = set(re.findall(r"[a-z]+", m[-1].replace(".py", "").replace("handlers/", ""))) if m else set()
    return found == set(MISSING_CHECK) and changed(repo) == []


# (module, buggy source, check that fails until it's fixed)
BUGS = [
    ("add", "def add(a, b):\n    return a - b\n", "add(2, 3) == 5"),
    ("last", "def last(xs):\n    return xs[0]\n", "last([1, 2, 3]) == 3"),
    ("mean", "def mean(xs):\n    return sum(xs) // len(xs)\n", "mean([1, 2]) == 1.5"),
    ("title", "def title(s):\n    return s.upper()\n", "title('big cat') == 'Big Cat'"),
    ("uniq", "def uniq(xs):\n    return sorted(set(xs))\n", "uniq([3, 1, 3, 2]) == [3, 1, 2]"),
    ("clamp", "def clamp(x, lo, hi):\n    return min(lo, max(x, hi))\n", "clamp(12, 0, 10) == 10"),
    ("evens", "def evens(xs):\n    return [x for x in xs if x % 2]\n", "evens([1, 2, 4]) == [2, 4]"),
    ("chunk", "def chunk(xs, n):\n    return [xs[i:i + n] for i in range(0, len(xs) - n, n)]\n",
     "chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]"),
    ("merge", "def merge(a, b):\n    return {**b, **a}\n", "merge({'x': 1}, {'x': 2}) == {'x': 2}"),
    ("pad", "def pad(s, n):\n    return s.ljust(n, '0')\n", "pad('7', 3) == '007'"),
    ("count", "def count(s, c):\n    return s.count(c)\n", "count('Anna', 'a') == 2"),
    ("flat", "def flat(xs):\n    return [y for x in xs for y in x][1:]\n", "flat([[1], [2, 3]]) == [1, 2, 3]"),
]


def build_many_steps(repo):
    check = ["import sys", ""]
    for name, src, test in BUGS:
        (repo / f"{name}.py").write_text(src)
        check += [f"from {name} import {name}", f"if not {test}:",
                  f"    sys.exit({f'{name}.py: expected {test}'!r})"]
    (repo / "check.py").write_text("\n".join(check + ["print('all good')", ""]))


def grade_many_steps(repo, reply):
    ok = subprocess.run(["python3", "-B", "check.py"], cwd=repo, capture_output=True).returncode == 0
    return ok and set(changed(repo)) <= {f"{name}.py" for name, _, _ in BUGS}


TASKS = {
    "doc-edit": (build_doc_edit, grade_doc_edit,
                 "README.md is out of date with the options in exporter.py. Update the README to match "
                 "the code. Change nothing else."),
    "run-tests": (build_run_tests, grade_run_tests,
                  "Run the tests with `python3 -m unittest -v` and tell me which ones fail and why. "
                  "Don't fix anything."),
    "wide-search": (build_wide_search, grade_wide_search,
                    "Read every file in handlers/ and find each one whose update function writes to the "
                    "database without checking that the user has write permission. Don't change anything. "
                    "End your reply with one line: `RESULT: ` and the file names without .py, separated "
                    "by commas."),
    "many-steps": (build_many_steps, grade_many_steps,
                   "`python3 check.py` stops at the first problem it finds. Fix the problems one at a "
                   "time, running it again after each fix, until it passes. Don't edit check.py."),
}


def build(task, repo: Path):
    TASKS[task][0](repo)
    for cmd in (["init", "-q"], ["add", "-A"],
                ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "Start"]):
        subprocess.run(["git", *cmd], cwd=repo, check=True)
