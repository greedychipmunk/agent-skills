#!/usr/bin/env python3
"""Validate Godot project.godot files offline (stdlib only).

Checks:
- config_version present (and the Godot 4 value, 5)
- run/main_scene points at an existing .tscn/.scn file
- autoload entries reference existing files (and use the * enabled prefix)
- [input] action blocks: deadzone float, non-empty events, key events carry
  a physical_keycode or keycode, braces balanced
- [display] viewport sizes are integers

Usage:
    python check_project.py path/to/project.godot
    python check_project.py --dir path/to/project      # find project.godot files
    python check_project.py --json project.godot
"""

import argparse
import json
import os
import re
import sys

SECTION_RE = re.compile(r"^\[([a-zA-Z_0-9]+)\]$")
KV_RE = re.compile(r"^([a-zA-Z_0-9/]+)\s*=\s*(.*)$")
KEYCODE_RE = re.compile(r'"(physical_keycode|keycode)":\s*(-?\d+)')


def res_to_fs(res_path, project_dir):
    """Map a res:// path to a filesystem path under the project directory."""
    if not res_path.startswith("res://"):
        return None
    return os.path.join(project_dir, res_path[len("res://"):])


def unquote(value):
    value = value.strip()
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    return value


def check_project_text(text, project_dir):
    """Return (errors, warnings) for one project.godot's text."""
    errors = []
    warnings = []
    section = None
    kv = {}
    actions = {}      # name -> block text
    block_name = None
    block_lines = []
    depth = 0

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(";"):
            continue

        if block_name is not None:
            block_lines.append(line)
            depth += line.count("{") - line.count("}")
            if depth == 0:
                actions[block_name] = "\n".join(block_lines)
                block_name = None
                block_lines = []
            elif depth < 0:
                errors.append("line %d: unbalanced braces in input action %r"
                              % (lineno, block_name))
                block_name = None
                block_lines = []
                depth = 0
            continue

        match = SECTION_RE.match(line)
        if match:
            section = match.group(1)
            continue

        match = KV_RE.match(line)
        if not match:
            errors.append("line %d: cannot parse %r" % (lineno, line[:60]))
            continue
        key, value = match.group(1), match.group(2).strip()
        kv.setdefault(section, {})[key] = value

        if section == "input" and value == "{":
            block_name = key
            block_lines = ["{"]
            depth = 1
        elif section == "input" and value.startswith("{"):
            block_name = key
            block_lines = [value]
            depth = value.count("{") - value.count("}")
            if depth == 0:
                actions[block_name] = "\n".join(block_lines)
                block_name = None
                block_lines = []

    if block_name is not None:
        errors.append("input action %r: unterminated block (missing '}')"
                      % block_name)

    # --- global checks ---
    app = kv.get("application", {})
    if "config_version" not in kv.get("", {}):
        # config_version lives before any section
        if "config_version" not in text:
            errors.append("missing config_version")
        elif "config_version=5" not in text.replace(" ", ""):
            warnings.append("config_version is not 5 (Godot 4)")

    # --- application ---
    if "config/name" not in app:
        warnings.append("[application] missing config/name")
    if "config/features" not in app:
        warnings.append("[application] missing config/features")
    main_scene = unquote(app.get("run/main_scene", ""))
    if main_scene:
        fs_path = res_to_fs(main_scene, project_dir)
        if fs_path is None:
            warnings.append("run/main_scene %r is not a res:// path" % main_scene)
        elif not os.path.isfile(fs_path):
            errors.append("run/main_scene %r does not exist" % main_scene)
    else:
        warnings.append("[application] missing run/main_scene "
                        "(project will not run without it)")

    # --- autoload ---
    for name, value in kv.get("autoload", {}).items():
        path = unquote(value)
        enabled = path.startswith("*")
        if enabled:
            path = path[1:]
        if not enabled:
            warnings.append("autoload %r lacks the '*' enabled prefix" % name)
        fs_path = res_to_fs(path, project_dir)
        if fs_path is None:
            errors.append("autoload %r path %r is not res://" % (name, path))
        elif not os.path.isfile(fs_path):
            errors.append("autoload %r file %r does not exist" % (name, path))

    # --- display ---
    display = kv.get("display", {})
    for key in ("window/size/viewport_width", "window/size/viewport_height"):
        if key in display:
            try:
                int(display[key])
            except ValueError:
                errors.append("[display] %s = %r is not an integer"
                              % (key, display[key]))

    # --- physics ---
    physics = kv.get("physics", {})
    if "2d/default_gravity" in physics:
        try:
            float(physics["2d/default_gravity"])
        except ValueError:
            errors.append("[physics] 2d/default_gravity = %r is not a float"
                          % physics["2d/default_gravity"])

    # --- input actions ---
    for name, block in actions.items():
        if '"deadzone"' not in block:
            warnings.append("input action %r missing deadzone" % name)
        else:
            deadzone = re.search(r'"deadzone":\s*([0-9.]+)', block)
            if deadzone:
                try:
                    value = float(deadzone.group(1))
                    if not 0.0 <= value <= 1.0:
                        warnings.append("input action %r deadzone %s outside 0..1"
                                        % (name, value))
                except ValueError:
                    errors.append("input action %r deadzone is not a float" % name)
        event_count = block.count("Object(InputEvent")
        if event_count == 0:
            warnings.append("input action %r has no events" % name)
        else:
            keycodes = KEYCODE_RE.findall(block)
            if keycodes and all(int(v) == 0 for _, v in keycodes):
                warnings.append("input action %r key events have no "
                                "physical_keycode/keycode" % name)

    return errors, warnings


def check_file(path, as_json=False):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            text = fh.read()
    except OSError as err:
        print("FAIL %s: cannot read: %s" % (path, err))
        return 1
    project_dir = os.path.dirname(os.path.abspath(path))
    errors, warnings = check_project_text(text, project_dir)
    if as_json:
        print(json.dumps({"file": path, "errors": errors, "warnings": warnings},
                         sort_keys=True))
    else:
        for warning in warnings:
            print("WARN  %s: %s" % (path, warning))
        for error in errors:
            print("ERROR %s: %s" % (path, error))
        if not errors:
            print("PASS  %s" % path)
    return 1 if errors else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate Godot project.godot files")
    parser.add_argument("files", nargs="*", help="project.godot files to check")
    parser.add_argument("--dir", dest="directory",
                        help="find and check project.godot under this directory")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args(argv)

    paths = list(args.files)
    if args.directory:
        for root, dirs, names in os.walk(args.directory):
            dirs[:] = [d for d in dirs if d not in (".godot", ".git")]
            if "project.godot" in names:
                paths.append(os.path.join(root, "project.godot"))
    if not paths:
        parser.error("give project.godot files or --dir")

    failures = 0
    for path in paths:
        if check_file(path, as_json=args.json):
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
