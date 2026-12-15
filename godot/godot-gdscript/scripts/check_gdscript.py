#!/usr/bin/env python3
"""Static checks for GDScript files (stdlib only, no Godot needed).

Catches the common mistakes when writing .gd files by hand or converting
from other languages:
- mixed tab/space indentation (a Godot parse error; tabs are canonical)
- Python/JS keywords: def, function, None, True, False
- "else if" instead of "elif" (verified parse error on Godot 4.6)
- @onready combined with @export (engine error ONREADY_WITH_EXPORT)
- unbalanced (), [], {} per line (outside strings/comments)
- func/if/for/while/match headers missing the trailing colon
- extends missing entirely (warn -- scripts default to RefCounted)

Usage:
    python check_gdscript.py player.gd
    python check_gdscript.py --dir scripts/
    python check_gdscript.py --json player.gd
"""

import argparse
import json
import os
import re
import sys

HEADER_RE = re.compile(r"^(func|if|elif|else|for|while|match)\b")
BAD_KEYWORDS = [
    (re.compile(r"^\s*def\s+\w+\s*\("), "use 'func' (not 'def')"),
    (re.compile(r"^\s*function\s+\w+\s*\("), "use 'func' (not 'function')"),
    (re.compile(r"\bNone\b"), "use 'null' (not 'None')"),
    (re.compile(r"\bTrue\b"), "use 'true' (not 'True')"),
    (re.compile(r"\bFalse\b"), "use 'false' (not 'False')"),
]
ELSE_IF_RE = re.compile(r"^\s*else\s+if\b")
ANNOTATION_RE = re.compile(r"^(@[a-z_0-9]+)\b")
DECL_RE = re.compile(r"^(var|const|signal|func|enum|static)\b")


def strip_strings_and_comments(line):
    """Remove string literals and comments so bracket counting is honest."""
    out = []
    i = 0
    in_string = None
    while i < len(line):
        ch = line[i]
        if in_string:
            if ch == "\\" and i + 1 < len(line):
                i += 2
                continue
            if ch == in_string:
                in_string = None
            i += 1
            continue
        if ch in "\"'":
            in_string = ch
            i += 1
            continue
        if ch == "#":
            break
        out.append(ch)
        i += 1
    return "".join(out)


def check_script_text(text, filename="<script>"):
    """Return (errors, warnings) lists."""
    errors = []
    warnings = []
    lines = text.splitlines()
    if text and not text.endswith("\n"):
        warnings.append("%s: file does not end with a newline" % filename)

    indent_styles = set()
    saw_code = False
    saw_extends = False
    pending_annotations = []

    for lineno, raw in enumerate(lines, 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue

        # indentation style
        indent = raw[: len(raw) - len(raw.lstrip())]
        if indent:
            if "\t" in indent and " " in indent:
                errors.append("%s:%d: mixed tabs and spaces in indentation"
                              % (filename, lineno))
            elif "\t" in indent:
                indent_styles.add("tabs")
            else:
                indent_styles.add("spaces")

        saw_code = True

        # annotations accumulate until the declaration line; resolve on the
        # first declaration keyword (same line or a later line)
        if pending_annotations and DECL_RE.match(stripped):
            names = set(pending_annotations)
            if "@onready" in names and "@export" in names:
                errors.append("%s:%d: @onready combined with @export "
                              "(ONREADY_WITH_EXPORT)" % (filename, lineno))
            pending_annotations = []

        annotation = ANNOTATION_RE.match(stripped)
        if annotation:
            # collect every annotation on this line, not just the first
            rest = stripped
            while True:
                match = ANNOTATION_RE.match(rest)
                if not match:
                    break
                pending_annotations.append(match.group(1))
                rest = rest[match.end():].strip()
            if DECL_RE.match(rest):
                names = set(pending_annotations)
                if "@onready" in names and "@export" in names:
                    errors.append("%s:%d: @onready combined with @export "
                                  "(ONREADY_WITH_EXPORT)" % (filename, lineno))
                pending_annotations = []
            continue

        if stripped.startswith("extends "):
            saw_extends = True

        # bad keywords
        for pattern, message in BAD_KEYWORDS:
            if pattern.search(stripped):
                errors.append("%s:%d: %s" % (filename, lineno, message))

        if ELSE_IF_RE.match(stripped):
            errors.append("%s:%d: 'else if' is invalid GDScript -- use 'elif'"
                          % (filename, lineno))

        # block headers need a trailing colon (ignore inline comments/strings)
        code = strip_strings_and_comments(raw)
        code_stripped = code.strip()
        header = HEADER_RE.match(code_stripped)
        if header and not code_stripped.endswith(":"):
            # one-line forms like `func f(): pass` are fine
            if ":" not in code_stripped:
                errors.append("%s:%d: %s header missing ':'"
                              % (filename, lineno, header.group(1)))

        # bracket balance per line (outside strings)
        for opener, closer in (("(", ")"), ("[", "]"), ("{", "}")):
            if code.count(opener) != code.count(closer):
                errors.append("%s:%d: unbalanced '%s%s' on this line"
                              % (filename, lineno, opener, closer))

    if saw_code and not saw_extends:
        warnings.append("%s: no 'extends' -- script defaults to RefCounted "
                        "(node scripts need extends <NodeType>)" % filename)
    if indent_styles == {"spaces"}:
        warnings.append("%s: space indentation -- the official style is tabs"
                        % filename)
    return errors, warnings


def check_file(path, as_json=False):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            text = fh.read()
    except OSError as err:
        print("FAIL %s: cannot read: %s" % (path, err))
        return 1
    errors, warnings = check_script_text(text, path)
    if as_json:
        print(json.dumps({"file": path, "errors": errors, "warnings": warnings},
                         sort_keys=True))
    else:
        for warning in warnings:
            print("WARN  %s" % warning)
        for error in errors:
            print("ERROR %s" % error)
        if not errors:
            print("PASS  %s" % path)
    return 1 if errors else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Static checks for .gd files")
    parser.add_argument("files", nargs="*", help=".gd files to check")
    parser.add_argument("--dir", dest="directory", help="check all .gd under dir")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args(argv)

    paths = list(args.files)
    if args.directory:
        for root, dirs, names in os.walk(args.directory):
            dirs[:] = [d for d in dirs if d != ".godot"]
            for name in sorted(names):
                if name.endswith(".gd"):
                    paths.append(os.path.join(root, name))
    if not paths:
        parser.error("give .gd files or --dir")

    failures = 0
    for path in paths:
        if check_file(path, as_json=args.json):
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
