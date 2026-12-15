#!/usr/bin/env python3
"""Offline tests for check_gdscript.py."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import check_gdscript  # noqa: E402


VALID = (
    "extends CharacterBody2D\n"
    "\n"
    "signal hit\n"
    "\n"
    "@export var speed = 300\n"
    "@onready var sprite := $Sprite2D\n"
    "\n"
    "func _ready():\n"
    "\tpass\n"
    "\n"
    "func _physics_process(delta):\n"
    "\tvar direction := Input.get_vector(\"left\", \"right\", \"up\", \"down\")\n"
    "\tvelocity = direction * speed\n"
    "\tmove_and_slide()\n"
    "\tif direction.length() > 0.1:\n"
    "\t\tsprite.play(\"walk\")\n"
    "\telse:\n"
    "\t\tsprite.play(\"idle\")\n"
    "\n"
    "func take_damage(amount: int) -> void:\n"
    "\thealth -= amount\n"
    "\tif health <= 0:\n"
    "\t\thit.emit()\n"
)


class Base(unittest.TestCase):
    def check(self, text):
        return check_gdscript.check_script_text(text)


class TestValid(Base):
    def test_valid_script_passes(self):
        errors, warnings = self.check(VALID)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_oneline_func_ok(self):
        errors, _ = self.check("extends Node\nfunc f(): pass\n")
        self.assertEqual(errors, [])

    def test_brackets_in_strings_ignored(self):
        errors, _ = self.check(
            'extends Node\nfunc _ready():\n\tprint("((( unbalanced in string")\n')
        self.assertEqual(errors, [])

    def test_comment_lines_ignored(self):
        errors, _ = self.check(
            "extends Node\n# def None True else if\nvar x = 1\n")
        self.assertEqual(errors, [])


class TestKeywords(Base):
    def test_def_rejected(self):
        errors, _ = self.check("extends Node\ndef _ready():\n\tpass\n")
        self.assertTrue(any("func" in e for e in errors))

    def test_function_rejected(self):
        errors, _ = self.check("extends Node\nfunction foo():\n\tpass\n")
        self.assertTrue(any("func" in e for e in errors))

    def test_none_rejected(self):
        errors, _ = self.check("extends Node\nvar x = None\n")
        self.assertTrue(any("null" in e for e in errors))

    def test_true_false_rejected(self):
        errors, _ = self.check("extends Node\nvar x = True\nvar y = False\n")
        self.assertTrue(any("'true'" in e for e in errors))
        self.assertTrue(any("'false'" in e for e in errors))

    def test_else_if_rejected(self):
        errors, _ = self.check(
            "extends Node\nfunc f(x):\n\tif x:\n\t\tpass\n\telse if not x:"
            "\n\t\tpass\n")
        self.assertTrue(any("elif" in e for e in errors))

    def test_elif_accepted(self):
        errors, _ = self.check(
            "extends Node\nfunc f(x):\n\tif x:\n\t\tpass\n\telif not x:"
            "\n\t\tpass\n")
        self.assertEqual(errors, [])


class TestAnnotations(Base):
    def test_onready_export_conflict_same_line(self):
        errors, _ = self.check("extends Node\n@export @onready var x = 1\n")
        self.assertTrue(any("ONREADY_WITH_EXPORT" in e for e in errors))

    def test_onready_export_conflict_separate_lines(self):
        errors, _ = self.check(
            "extends Node\n@export\n@onready\nvar x = 1\n")
        self.assertTrue(any("ONREADY_WITH_EXPORT" in e for e in errors))

    def test_export_alone_ok(self):
        errors, _ = self.check("extends Node\n@export var x = 1\n")
        self.assertEqual(errors, [])

    def test_onready_alone_ok(self):
        errors, _ = self.check("extends Node\n@onready var x = $Node\n")
        self.assertEqual(errors, [])


class TestStructure(Base):
    def test_missing_colon_on_func(self):
        errors, _ = self.check("extends Node\nfunc foo()\n\tpass\n")
        self.assertTrue(any("missing ':'" in e for e in errors))

    def test_missing_colon_on_if(self):
        errors, _ = self.check(
            "extends Node\nfunc f(x):\n\tif x > 1\n\t\tpass\n")
        self.assertTrue(any("missing ':'" in e for e in errors))

    def test_unbalanced_parens(self):
        errors, _ = self.check("extends Node\nvar x = (1 + 2\n")
        self.assertTrue(any("unbalanced" in e for e in errors))

    def test_no_extends_warns(self):
        _, warnings = self.check("var x = 1\n")
        self.assertTrue(any("extends" in w for w in warnings))

    def test_space_indent_warns(self):
        _, warnings = self.check("extends Node\nfunc f():\n    pass\n")
        self.assertTrue(any("tabs" in w for w in warnings))

    def test_mixed_indent_errors(self):
        errors, _ = self.check("extends Node\nfunc f():\n\t    pass\n")
        self.assertTrue(any("mixed tabs and spaces" in e for e in errors))

    def test_missing_final_newline_warns(self):
        _, warnings = self.check("extends Node\nvar x = 1")
        self.assertTrue(any("newline" in w for w in warnings))


class TestCLI(unittest.TestCase):
    def _tempfile(self, content):
        import tempfile
        fd, path = tempfile.mkstemp(suffix=".gd")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        self.addCleanup(os.unlink, path)
        return path

    def test_file_pass(self):
        path = self._tempfile(VALID)
        self.assertEqual(check_gdscript.check_file(path), 0)

    def test_file_fail(self):
        path = self._tempfile("extends Node\ndef foo():\n\tpass\n")
        self.assertEqual(check_gdscript.check_file(path), 1)

    def test_dir_mode(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "a.gd"), "w", encoding="utf-8") as fh:
                fh.write(VALID)
            self.assertEqual(check_gdscript.main(["--dir", tmp]), 0)
            with open(os.path.join(tmp, "b.gd"), "w", encoding="utf-8") as fh:
                fh.write("extends Node\ndef foo():\n\tpass\n")
            self.assertEqual(check_gdscript.main(["--dir", tmp]), 1)

    def test_json_mode(self):
        import contextlib
        import io
        import json as _json
        path = self._tempfile(VALID)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = check_gdscript.main([path, "--json"])
        data = _json.loads(buf.getvalue())
        self.assertEqual(rc, 0)
        self.assertEqual(data["errors"], [])


if __name__ == "__main__":
    unittest.main()
