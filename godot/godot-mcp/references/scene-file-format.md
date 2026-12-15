# .tscn text format

Godot scenes are text files. The MCP tools write them; agents can too. Format below is what Godot 4.6 writes and accepts (verified live).

## Anatomy

```
[gd_scene load_steps=3 format=3 uid="uid://bcq2x7h8g4m1"]

[ext_resource type="Script" path="res://player.gd" id="1_player"]
[ext_resource type="Texture2D" path="res://art/player.png" id="2_tex"]

[sub_resource type="CapsuleShape2D" id="CapsuleShape2D_1"]
radius = 16.0
height = 44.0

[node name="Player" type="CharacterBody2D"]

[node name="Sprite2D" type="Sprite2D" parent="."]
position = Vector2(0, 0)
texture = ExtResource("2_tex")

[node name="CollisionShape2D" type="CollisionShape2D" parent="."]
shape = SubResource("CapsuleShape2D_1")

[node name="Scripted" type="Node" parent="."]
script = ExtResource("1_player")

[connection signal="pressed" from="Button" to="Player" method="_on_button_pressed"]
```

## Rules

| Element | Notes |
| ------- | ----- |
| `[gd_scene]` header | `load_steps` = ext + sub resources + 1 (optional in practice); `format=3` for Godot 4; `uid` optional — Godot assigns on next editor save |
| `[ext_resource]` | `type`, `path` (`res://`), `id` — id is `"N_suffix"` style but any unique string works |
| `[sub_resource]` | `type`, `id`, then property lines (shapes, materials, animations…) |
| Root `[node]` | no `parent` attribute |
| Child `[node]` | `parent="."` for direct children; `parent="Player"` for grandchildren (path relative to root, **without** a leading `./`) |
| `unique_id=` | attribute on nodes written by 4.6+ — optional when authoring by hand |
| Property lines | `name = value` — only non-default values are stored |

## Value syntax

| Type | Syntax |
| ---- | ------ |
| Vector2 | `Vector2(10, 20)` — floats or ints |
| Vector3 | `Vector3(0, -9.8, 0)` |
| Color | `Color(1, 0.5, 0.3, 1)` (r, g, b, a) or `Color(1, 0.5, 0.3, 1)` hex-free |
| Resource ref | `ExtResource("1_player")`, `SubResource("CapsuleShape2D_1")` |
| bool / numbers | `true` / `false`, `5`, `5.0`, `-9.8` |
| String | `text = "Hello"` (quoted) |
| Node path | `target = NodePath("../Sprite2D")` |
| Array | `[1, 2, 3]` or `Array[int]([1, 2])` |
| Callable | `Callable(self, "_on_x")` in rare cases; prefer editor `[connection]` |

## Attaching a script (the reliable way)

Two lines and a declaration:

1. `[ext_resource type="Script" path="res://player.gd" id="1_player"]` near the top
2. On the target node: `script = ExtResource("1_player")`

This works on every godot-mcp version and every Godot 4.x — prefer it over `add_node` `properties.script`.

## Editor signal connections

`[connection signal="timeout" from="Timer" to="Main" method="_on_timer_timeout"]` — `from`/`to` are node paths relative to the scene root. Prefer connecting in code (`signal_name.connect(...)` in `_ready`) when authoring by hand — fewer sections to get wrong.

## What MCP tools produce vs hand-authoring

| Source | Output |
| ------ | ------ |
| `create_scene` | header + root node only |
| `add_node` | node section + scalar property lines |
| `load_sprite` | ext_resource + `texture = ExtResource(...)` |
| Hand-edit | everything else: scripts, vectors, colors, sub-resources, connections |

Hand-written minimal scenes (no `uid`, no `unique_id`, no `load_steps`) load fine — Godot fills in what it needs on the next save. Validate before running: `python scripts/check_scene.py scenes/player.tscn`.
