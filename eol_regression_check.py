"""Check that an edit did not accidentally rewrite a text file's newline style."""
import argparse
import collections
import json
from pathlib import Path
import re

LIMIT = 8 * 1024 * 1024
BREAKS = re.compile(rb"\r\n|\r|\n")
NAMES = {b"\r\n": "CRLF", b"\n": "LF", b"\r": "CR", b"": "none"}


def rows(data):
    if b"\0" in data:
        raise ValueError("expected UTF-8 text without NUL bytes")
    data.decode("utf-8")
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    out, start = [], 0
    for match in BREAKS.finditer(data):
        out.append((data[start:match.start()], NAMES[match.group()]))
        start = match.end()
    if start < len(data):
        out.append((data[start:], "none"))
    return out


def read(path):
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("input exceeds 8 MiB")
    return rows(data)


def uniquely_index(lines):
    counts = collections.Counter(text for text, _ in lines)
    return {text: (i, ending) for i, (text, ending) in enumerate(lines, 1) if counts[text] == 1}


def compare(before, after, allow_eof_change=False):
    before_counts = collections.Counter(e for _, e in before if e != "none")
    after_counts = collections.Counter(e for _, e in after if e != "none")
    changes, issues = [], []
    observed = 0
    if len(before_counts) == 1:
        expected = next(iter(before_counts))
        if any(kind != expected for kind in after_counts):
            issues.append("Breaks after edit do not match the original uniform style.")
        observed = sum(after_counts.values())
    elif len(before_counts) > 1:
        left, right = uniquely_index(before), uniquely_index(after)
        for text, (first, original) in left.items():
            if text not in right:
                continue
            second, current = right[text]
            if original == "none" or current == "none":
                continue
            observed += 1
            if current != original:
                changes.append({"before_line": first, "after_line": second, "before": original, "after": current})
        if changes:
            issues.append("Some uniquely matched unchanged lines have different endings.")
    if not allow_eof_change and before and after and (before[-1][1] == "none") != (after[-1][1] == "none"):
        issues.append("Presence of a final newline changed.")
    verdict = "drift" if issues else "pass" if observed else "inconclusive"
    return {"verdict": verdict, "before": dict(before_counts), "after": dict(after_counts),
            "checked_line_breaks": observed, "changed_unchanged_lines": len(changes),
            "examples": changes[:20], "issues": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--allow-eof-change", action="store_true")
    args = parser.parse_args()
    try:
        report = compare(read(args.before), read(args.after), args.allow_eof_change)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps(report, indent=2))
    return {"pass": 0, "drift": 1, "inconclusive": 2}[report["verdict"]]


if __name__ == "__main__":
    raise SystemExit(main())
