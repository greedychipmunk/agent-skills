#!/usr/bin/env python3
"""Offline tests for check_scene.py."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import check_scene  # noqa: E402


VALID = """[gd_scene format=3]

[ext_resource type="Script" path="res://player.gd" id="1_player"]

[sub_resource type="CapsuleShape2D" id="shape_1"]
radius = 16.0

[node name="Player" type="CharacterBody2D"]
script = ExtResource("1_player")

[node name="Sprite2D" type="Sprite2D" parent="."]
position = Vector2(10, 20)

[node name="CollisionShape2D" type="CollisionShape2D" parent="."]
shape = SubResource("shape_1")

[node name="Camera2D" type="Camera2D" parent="Sprite2D"]

[connection signal="timeout" from="Player" to="Player" method="_on_timeout"]
"""


class TestValid(unittest.TestCase):
    def test_valid_scene_passes(self):
        errors, warnings = check_scene.check_scene_text(VALID)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_minimal_scene_passes(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n\n[node name="root" type="Node2D"]\n')
        self.assertEqual(errors, [])

    def test_hand_written_no_load_steps(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n'
            '[ext_resource type="Script" path="res://a.gd" id="1"]\n'
            '[node name="N" type="Node"]\nscript = ExtResource("1")\n')
        self.assertEqual(errors, [])


class TestResources(unittest.TestCase):
    def test_undeclared_ext_resource(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="N" type="Node"]\n'
            'script = ExtResource("1_missing")\n')
        self.assertTrue(any("not declared" in e for e in errors))

    def test_undeclared_sub_resource(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="N" type="Area2D"]\n'
            '[node name="S" type="CollisionShape2D" parent="."]\n'
            'shape = SubResource("nope")\n')
        self.assertTrue(any("SubResource" in e for e in errors))

    def test_duplicate_ext_id(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n'
            '[ext_resource type="Script" path="res://a.gd" id="1"]\n'
            '[ext_resource type="Script" path="res://b.gd" id="1"]\n')
        self.assertTrue(any("duplicate ext_resource" in e for e in errors))

    def test_ext_resource_missing_fields(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[ext_resource path="res://a.gd"]\n')
        self.assertTrue(any("missing type" in e for e in errors))
        self.assertTrue(any("missing id" in e for e in errors))

    def test_non_res_path_warns(self):
        _, warnings = check_scene.check_scene_text(
            '[gd_scene format=3]\n'
            '[ext_resource type="Script" path="file://a.gd" id="1"]\n')
        self.assertTrue(any("not res://" in w for w in warnings))

    def test_script_to_wrong_property_warns(self):
        _, warnings = check_scene.check_scene_text(
            '[gd_scene format=3]\n'
            '[ext_resource type="Script" path="res://a.gd" id="1"]\n'
            '[node name="N" type="Node"]\ntexture = ExtResource("1")\n')
        self.assertTrue(any("expected 'script'" in w for w in warnings))


class TestNodes(unittest.TestCase):
    def test_missing_parent_on_second_node(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node"]\n'
            '[node name="B" type="Node"]\n')
        self.assertTrue(any("no parent" in e for e in errors))

    def test_first_node_with_parent(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node" parent="."]\n')
        self.assertTrue(any("root" in e for e in errors))

    def test_unknown_parent(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node"]\n'
            '[node name="B" type="Node" parent="Ghost"]\n')
        self.assertTrue(any("parent" in e and "not found" in e for e in errors))

    def test_duplicate_sibling_names(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node"]\n'
            '[node name="B" type="Node" parent="."]\n'
            '[node name="B" type="Node" parent="."]\n')
        self.assertTrue(any("duplicate sibling" in e for e in errors))

    def test_same_name_different_parent_ok(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node"]\n'
            '[node name="B" type="Node" parent="."]\n'
            '[node name="C" type="Node" parent="."]\n'
            '[node name="B" type="Node" parent="C"]\n')
        self.assertEqual(errors, [])

    def test_node_missing_type(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A"]\n')
        self.assertTrue(any("missing type" in e for e in errors))

    def test_invalid_node_name(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A/B" type="Node"]\n')
        self.assertTrue(any("invalid node name" in e for e in errors))

    def test_grandchild_parent_resolves(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node"]\n'
            '[node name="B" type="Node" parent="."]\n'
            '[node name="C" type="Node" parent="B"]\n')
        self.assertEqual(errors, [])


class TestValues(unittest.TestCase):
    def test_unbalanced_vector(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node2D"]\n'
            'position = Vector2(10, 20\n')
        self.assertTrue(any("malformed constructor" in e for e in errors))

    def test_nodepath_unquoted(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node"]\n'
            'target = NodePath(../B)\n')
        self.assertTrue(any("NodePath" in e for e in errors))

    def test_nodepath_quoted_ok(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node"]\n'
            'target = NodePath("../B")\n')
        self.assertEqual(errors, [])

    def test_unparseable_line(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node"]\n'
            'this is not a property\n')
        self.assertTrue(any("cannot parse" in e for e in errors))

    def test_unbalanced_array(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node"]\n'
            'list = [1, 2\n')
        self.assertTrue(any("array" in e for e in errors))


class TestConnections(unittest.TestCase):
    def test_connection_missing_fields(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node"]\n'
            '[connection signal="x" from="A" to="A"]\n')
        self.assertTrue(any("connection missing method" in e for e in errors))

    def test_connection_unknown_from(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node"]\n'
            '[connection signal="x" from="Ghost" to="A" method="m"]\n')
        self.assertTrue(any("not a known node" in e for e in errors))

    def test_connection_valid(self):
        errors, _ = check_scene.check_scene_text(
            '[gd_scene format=3]\n[node name="A" type="Node"]\n'
            '[connection signal="x" from="A" to="A" method="m"]\n')
        self.assertEqual(errors, [])


class TestFileAndCLI(unittest.TestCase):
    def write(self, text):
        fd, path = tempfile.mkstemp(suffix=".tscn")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        self.addCleanup(os.unlink, path)
        return path

    def test_file_pass_exit_zero(self):
        path = self.write(VALID)
        self.assertEqual(check_scene.check_file(path), 0)

    def test_file_fail_exit_one(self):
        path = self.write('[gd_scene format=3]\n[node name="A" type="Node"]\n'
                          'script = ExtResource("missing")\n')
        self.assertEqual(check_scene.check_file(path), 1)

    def test_main_dir_mode(self):
        directory = tempfile.mkdtemp()

        def cleanup():
            for name in os.listdir(directory):
                os.unlink(os.path.join(directory, name))
            os.rmdir(directory)
        self.addCleanup(cleanup)
        with open(os.path.join(directory, "good.tscn"), "w", encoding="utf-8") as fh:
            fh.write(VALID)
        with open(os.path.join(directory, "bad.tscn"), "w", encoding="utf-8") as fh:
            fh.write("not a scene at all\n")
        self.assertEqual(check_scene.main(["--dir", directory]), 1)

    def test_main_json(self):
        import io
        import contextlib
        import json as _json
        path = self.write(VALID)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = check_scene.main([path, "--json"])
        data = _json.loads(buf.getvalue())
        self.assertEqual(rc, 0)
        self.assertEqual(data["errors"], [])

    def test_missing_gd_scene_header(self):
        errors, _ = check_scene.check_scene_text('[node name="A" type="Node"]\n')
        self.assertTrue(any("[gd_scene]" in e for e in errors))

    def test_no_nodes(self):
        errors, _ = check_scene.check_scene_text('[gd_scene format=3]\n')
        self.assertTrue(any("no [node]" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
