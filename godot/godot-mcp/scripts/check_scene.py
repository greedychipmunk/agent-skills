#!/usr/bin/env python3
"""Validate Godot .tscn scene files offline (stdlib only).

Parses the text format and reports:
- malformed section headers or property lines
- ext_resource/sub_resource ids that are missing, duplicated, or non-res://
- node trees with missing/duplicate parents, invalid names, duplicate siblings
- ExtResource()/SubResource() references to undeclared ids
- malformed Vector2/Vector3/Color/Transform literals
- [connection] entries with missing fields or unknown endpoints

Usage:
    python check_scene.py player.tscn
    python check_scene.py --dir scenes/          # all .tscn under the dir
    python check_scene.py --json player.tscn     # machine-readable
"""

import argparse
import json
import os
import re
import sys

SECTION_RE = re.compile(r"^\[([a-z_0-9]+)(.*)\]$")
KEYVAL_RE = re.compile(r'([a-zA-Z_0-9]+)\s*=\s*"([^"]*)"')
PROP_RE = re.compile(r"^([a-zA-Z_0-9/]+)\s*=\s*(.+)$")
EXTREF_RE = re.compile(r'^(?:Ext|Sub)Resource\("([^"]+)"\)$')
CTOR_RE = re.compile(r"^(Vector2|Vector3|Vector4|Color|Transform2D|Transform3D|Basis|Quaternion|Rect2|NodePath|Callable)\((.*)\)$")
CTOR_PREFIX_RE = re.compile(r"^(Vector2|Vector3|Vector4|Color|Transform2D|Transform3D|Basis|Quaternion|Rect2|NodePath|Callable)\(")
NODE_NAME_RE = re.compile(r"^[^/:@\%][^/:@]*$")


def parse_header(body):
    return dict(KEYVAL_RE.findall(body))


def check_scene_text(text):
    """Return (errors, warnings) lists for one scene's text."""
    errors = []
    warnings = []
    lines = text.splitlines()

    ext_ids = {}
    sub_ids = {}
    nodes = []          # (name, parent) in file order
    node_names = set()  # full paths
    current = None      # section dict receiving property lines

    saw_header = False
    for lineno, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        match = SECTION_RE.match(line)
        if match:
            kind, body = match.group(1), match.group(2)
            attrs = parse_header(body)
            current = {"kind": kind, "attrs": attrs, "lineno": lineno}
            if kind == "gd_scene":
                if saw_header:
                    errors.append("line %d: duplicate [gd_scene] header" % lineno)
                saw_header = True
                if attrs.get("format") not in (None, "3", "3.uid=3"):
                    warnings.append("line %d: format=%s is not the Godot 4 format (3)"
                                    % (lineno, attrs.get("format")))
            elif kind == "ext_resource":
                for field in ("type", "path", "id"):
                    if field not in attrs:
                        errors.append("line %d: ext_resource missing %s" % (lineno, field))
                rid = attrs.get("id")
                if rid:
                    if rid in ext_ids:
                        errors.append("line %d: duplicate ext_resource id %r" % (lineno, rid))
                    ext_ids[rid] = attrs
                path = attrs.get("path", "")
                if path and not path.startswith("res://"):
                    warnings.append("line %d: ext_resource path %r is not res://" % (lineno, path))
            elif kind == "sub_resource":
                if "type" not in attrs:
                    errors.append("line %d: sub_resource missing type" % lineno)
                rid = attrs.get("id")
                if rid:
                    if rid in sub_ids:
                        errors.append("line %d: duplicate sub_resource id %r" % (lineno, rid))
                    sub_ids[rid] = attrs
            elif kind == "node":
                name = attrs.get("name")
                if not name:
                    errors.append("line %d: node missing name" % lineno)
                elif not NODE_NAME_RE.match(name):
                    errors.append("line %d: invalid node name %r" % (lineno, name))
                if "type" not in attrs:
                    errors.append("line %d: node %r missing type" % (lineno, name))
                parent = attrs.get("parent")
                if nodes:
                    if not parent:
                        errors.append("line %d: node %r has no parent but is not the root"
                                      % (lineno, name))
                    else:
                        parent_path = parent.strip("/")
                        if parent_path != "." and parent_path not in node_names:
                            errors.append("line %d: node %r parent %r not found"
                                          % (lineno, name, parent))
                        siblings = [n for n in nodes if n[1] == parent]
                        if any(n[0] == name for n in siblings):
                            errors.append("line %d: duplicate sibling name %r under %r"
                                          % (lineno, name, parent))
                elif parent:
                    errors.append("line %d: first node must be the root (has parent %r)"
                                  % (lineno, parent))
                full = name if not parent or parent == "." else parent.strip("/") + "/" + name
                nodes.append((name, parent))
                node_names.add(full)
            elif kind == "connection":
                for field in ("signal", "from", "to", "method"):
                    if field not in attrs:
                        errors.append("line %d: connection missing %s" % (lineno, field))
                frm = attrs.get("from", "").strip("/")
                if frm and frm not in node_names and frm != ".":
                    if not frm.startswith("../"):
                        errors.append("line %d: connection from %r is not a known node"
                                      % (lineno, attrs.get("from")))
            continue

        prop = PROP_RE.match(line)
        if not prop:
            errors.append("line %d: cannot parse %r" % (lineno, line[:60]))
            continue
        if current is None:
            errors.append("line %d: property outside any section" % lineno)
            continue
        value = prop.group(2).strip()

        ref = EXTREF_RE.match(value)
        if ref:
            rid = ref.group(1)
            if value.startswith("ExtResource"):
                if rid not in ext_ids:
                    errors.append("line %d: ExtResource(%r) not declared" % (lineno, rid))
                elif ext_ids[rid].get("type") == "Script" and prop.group(1) != "script":
                    warnings.append("line %d: Script resource assigned to %r (expected 'script')"
                                  % (lineno, prop.group(1)))
            elif rid not in sub_ids:
                errors.append("line %d: SubResource(%r) not declared" % (lineno, rid))
            continue

        ctor = CTOR_RE.match(value)
        if ctor:
            args = ctor.group(2).strip()
            if ctor.group(1) == "NodePath":
                if not (args.startswith('"') and args.endswith('"')):
                    errors.append("line %d: NodePath argument must be quoted" % lineno)
            elif args:
                depth = 0
                ok = True
                for ch in args:
                    if ch in "([":
                        depth += 1
                    elif ch in ")]":
                        depth -= 1
                        if depth < 0:
                            ok = False
                            break
                if depth != 0 or not ok:
                    errors.append("line %d: unbalanced parentheses in %s" % (lineno, value[:40]))
            continue
        if CTOR_PREFIX_RE.match(value):
            errors.append("line %d: malformed constructor literal %s" % (lineno, value[:40]))
            continue

        if value.startswith("[") and not value.endswith("]"):
            errors.append("line %d: unbalanced array literal" % lineno)

    if not saw_header:
        errors.append("missing [gd_scene] header")
    if not nodes:
        errors.append("no [node] sections found")
    return errors, warnings


def check_file(path, as_json=False):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            text = fh.read()
    except OSError as err:
        print("FAIL %s: cannot read: %s" % (path, err))
        return 1
    errors, warnings = check_scene_text(text)
    if as_json:
        print(json.dumps({"file": path, "errors": errors, "warnings": warnings},
                         sort_keys=True))
    else:
        for warning in warnings:
            print("WARN  %s: %s" % (path, warning))
        for error in errors:
            print("ERROR %s: %s" % (path, error))
        if not errors:
            print("PASS  %s (%d node(s), %d ext, %d sub)"
                  % (path, text.count("[node "), text.count("[ext_resource"),
                     text.count("[sub_resource")))
    return 1 if errors else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate Godot .tscn scene files")
    parser.add_argument("files", nargs="*", help=".tscn files to check")
    parser.add_argument("--dir", dest="directory", help="check all .tscn under this directory")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args(argv)

    paths = list(args.files)
    if args.directory:
        for root, _dirs, names in os.walk(args.directory):
            for name in sorted(names):
                if name.endswith(".tscn"):
                    paths.append(os.path.join(root, name))
    if not paths:
        parser.error("give .tscn files or --dir")

    failures = 0
    for path in paths:
        if check_file(path, as_json=args.json):
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
