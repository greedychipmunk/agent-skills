#!/usr/bin/env python3
"""Offline tests for check_project.py."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import check_project  # noqa: E402


class ProjectDir(unittest.TestCase):
    """Each test gets a temp project dir with files to point at."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.main_scene = os.path.join(self.dir, "main.tscn")
        with open(self.main_scene, "w", encoding="utf-8") as fh:
            fh.write('[gd_scene format=3]\n[node name="Main" type="Node"]\n')
        self.autoload = os.path.join(self.dir, "game_state.gd")
        with open(self.autoload, "w", encoding="utf-8") as fh:
            fh.write("extends Node\n")

    def tearDown(self):
        for name in os.listdir(self.dir):
            os.unlink(os.path.join(self.dir, name))
        os.rmdir(self.dir)

    def write_project(self, text):
        path = os.path.join(self.dir, "project.godot")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def check(self, text):
        path = self.write_project(text)
        with open(path, "r", encoding="utf-8") as fh:
            content = fh.read()
        return check_project.check_project_text(content, self.dir)


VALID = """; Engine configuration file.
config_version=5

[application]

config/name="Test"
run/main_scene="res://main.tscn"
config/features=PackedStringArray("4.6")

[autoload]

GameState="*res://game_state.gd"

[display]

window/size/viewport_width=480
window/size/viewport_height=720

[input]

jump={
"deadzone": 0.5,
"events": [Object(InputEventKey,"resource_local_to_scene":false,"resource_name":"","device":-1,"window_id":0,"alt_pressed":false,"shift_pressed":false,"ctrl_pressed":false,"meta_pressed":false,"pressed":false,"keycode":0,"physical_keycode":32,"key_label":0,"unicode":32,"location":0,"echo":false,"script":null)
]
}
"""


class TestValid(ProjectDir):
    def test_valid_project(self):
        errors, warnings = self.check(VALID)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_minimal_project_warns_only(self):
        errors, warnings = self.check(
            "config_version=5\n[application]\n\nconfig/name=\"x\"\n"
            'run/main_scene="res://main.tscn"\n')
        self.assertEqual(errors, [])
        self.assertTrue(any("config/features" in w for w in warnings))


class TestMainScene(ProjectDir):
    def test_missing_main_scene_file(self):
        errors, _ = self.check(
            "config_version=5\n[application]\n\n"
            'run/main_scene="res://ghost.tscn"\n')
        self.assertTrue(any("does not exist" in e for e in errors))

    def test_no_main_scene_warns(self):
        _, warnings = self.check("config_version=5\n[application]\n\nconfig/name=\"x\"\n")
        self.assertTrue(any("main_scene" in w for w in warnings))

    def test_non_res_main_scene_warns(self):
        _, warnings = self.check(
            "config_version=5\n[application]\n\n"
            'run/main_scene="main.tscn"\n')
        self.assertTrue(any("res://" in w for w in warnings))


class TestAutoload(ProjectDir):
    def test_missing_autoload_file(self):
        errors, _ = self.check(
            "config_version=5\n[autoload]\n\nState=\"*res://missing.gd\"\n")
        self.assertTrue(any("does not exist" in e for e in errors))

    def test_autoload_without_star_warns(self):
        _, warnings = self.check(
            "config_version=5\n[autoload]\n\nState=\"res://game_state.gd\"\n")
        self.assertTrue(any("'*'" in w for w in warnings))

    def test_autoload_non_res(self):
        errors, _ = self.check(
            "config_version=5\n[autoload]\n\nState=\"*game_state.gd\"\n")
        self.assertTrue(any("not res://" in e for e in errors))


class TestDisplay(ProjectDir):
    def test_non_integer_viewport(self):
        errors, _ = self.check(
            "config_version=5\n[display]\n\nwindow/size/viewport_width=wide\n")
        self.assertTrue(any("not an integer" in e for e in errors))

    def test_integer_viewport_ok(self):
        errors, _ = self.check(
            "config_version=5\n[display]\n\nwindow/size/viewport_width=480\n")
        self.assertEqual(errors, [])


class TestInput(ProjectDir):
    def test_unbalanced_action_braces(self):
        errors, _ = self.check(
            "config_version=5\n[input]\n\njump={\n\"deadzone\": 0.5,\n")
        self.assertTrue(any("unterminated" in e for e in errors))

    def test_action_without_events_warns(self):
        _, warnings = self.check(
            "config_version=5\n[input]\n\njump={\n\"deadzone\": 0.5,\n"
            "\"events\": [\n]\n}\n")
        self.assertTrue(any("no events" in w for w in warnings))

    def test_action_with_zero_keycodes_warns(self):
        _, warnings = self.check(
            "config_version=5\n[input]\n\njump={\n\"deadzone\": 0.5,\n"
            "\"events\": [Object(InputEventKey,\"keycode\":0,"
            "\"physical_keycode\":0)]\n}\n")
        self.assertTrue(any("no physical_keycode" in w for w in warnings))

    def test_action_deadzone_out_of_range_warns(self):
        _, warnings = self.check(
            "config_version=5\n[input]\n\njump={\n\"deadzone\": 1.5,\n"
            "\"events\": [Object(InputEventKey,\"physical_keycode\":32)]\n}\n")
        self.assertTrue(any("outside 0..1" in w for w in warnings))

    def test_valid_action_no_warnings(self):
        _, warnings = self.check(
            "config_version=5\n[input]\n\njump={\n\"deadzone\": 0.5,\n"
            "\"events\": [Object(InputEventKey,\"physical_keycode\":32)]\n}\n")
        self.assertFalse(any("input action" in w for w in warnings))


class TestGlobal(ProjectDir):
    def test_missing_config_version(self):
        errors, _ = self.check("[application]\n\nconfig/name=\"x\"\n")
        self.assertTrue(any("config_version" in e for e in errors))

    def test_wrong_config_version_warns(self):
        _, warnings = self.check("config_version=4\n")
        self.assertTrue(any("not 5" in w for w in warnings))

    def test_unparseable_line(self):
        errors, _ = self.check("config_version=5\n[display]\n\nthis is not a kv\n")
        self.assertTrue(any("cannot parse" in e for e in errors))


class TestCLI(ProjectDir):
    def test_file_pass(self):
        path = self.write_project(VALID)
        self.assertEqual(check_project.check_file(path), 0)

    def test_file_fail(self):
        path = self.write_project(
            "config_version=5\n[application]\n\n"
            'run/main_scene="res://ghost.tscn"\n')
        self.assertEqual(check_project.check_file(path), 1)

    def test_dir_mode(self):
        self.write_project(VALID)
        self.assertEqual(check_project.main(["--dir", self.dir]), 0)

    def test_dir_mode_finds_failure(self):
        self.write_project(
            "config_version=5\n[application]\n\n"
            'run/main_scene="res://ghost.tscn"\n')
        self.assertEqual(check_project.main(["--dir", self.dir]), 1)

    def test_json_mode(self):
        import io
        import contextlib
        import json as _json
        path = self.write_project(VALID)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = check_project.main([path, "--json"])
        data = _json.loads(buf.getvalue())
        self.assertEqual(rc, 0)
        self.assertEqual(data["errors"], [])


if __name__ == "__main__":
    unittest.main()
