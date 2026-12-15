---
name: godot-mcp
description: Drive Godot game development through the Coding-Solo godot-mcp MCP server — launch the editor, create scenes, add nodes, load sprites, run projects, and read debug output. Use when building or debugging any Godot project via MCP, when a godot-mcp tool call fails or silently does nothing, or when deciding whether to use an MCP tool, a script, or direct .tscn/project.godot text editing.
license: MIT
metadata:
  author: greedychipmunk
  version: "1.0"
---

# Godot MCP Server

> **Scope:** targets [Coding-Solo/godot-mcp](https://github.com/Coding-Solo/godot-mcp) (repo commit `1209744`, 2026-04-16; npm `@coding-solo/godot-mcp` latest is `0.1.1`, 2026-02-03 — see [Version skew](#version-skew-npm-vs-repo)) running against Godot 4.x. All tool behaviors below were verified live against Godot 4.6.3 stable.

## Setup

```json
{
  "mcpServers": {
    "godot": {
      "command": "npx",
      "args": ["@coding-solo/godot-mcp"],
      "env": { "GODOT_PATH": "/path/to/godot" }
    }
  }
}
```

- `GODOT_PATH` — Godot executable (overrides auto-detection; on macOS: `/Applications/Godot.app/Contents/MacOS/Godot`)
- `DEBUG` — `"true"` for server-side logging

## The core workflow

Every game-building session follows this loop:

```
bootstrap project.godot (text)
  → create_scene (root node)
  → add_node × N (structure + scalar properties)
  → write .gd scripts + attach via .tscn text (or add_node properties on repo HEAD)
  → set run/main_scene in project.godot
  → run_project → get_debug_output → fix → repeat
  → stop_project
```

Each tool call spawns a fresh **headless** Godot process (`godot --headless --path <project> --script godot_operations.gd <op> <json>`). There is no shared state between calls — everything persists through the files on disk. That is why scripts, input actions, and vector properties are set by editing files, not by stacking tool calls.

## What each tool is for

| Tool | Use |
| ---- | --- |
| `get_godot_version` | Confirm the binary works before anything else |
| `list_projects` | Find `project.godot` directories (recursive optional) |
| `get_project_info` | Name, path, version, file-type counts |
| `create_scene` | New `.tscn` with a chosen root node type |
| `add_node` | Add any built-in node under `root` or `root/Child/...` |
| `load_sprite` | Set a texture on a Sprite2D (persists as ExtResource) |
| `save_scene` | Re-save; `newPath` creates a variant copy |
| `run_project` | `godot -d` debug run (kills any previous run) |
| `get_debug_output` | Captured stdout + errors (print/push_error with backtraces) |
| `stop_project` | Kill the run, return final output |
| `launch_editor` | Open the GUI editor (`godot -e`) |
| `export_mesh_library` | 3D scene → `.res` MeshLibrary for GridMap |
| `get_uid` / `update_project_uids` | UID management (Godot 4.4+) |

Exact parameters for every tool: [references/tool-reference.md](references/tool-reference.md).

## Verified limits — read before blaming the agent

These were confirmed by live round-trips, not inferred:

1. **`add_node` properties take JSON scalars only.** `visible`, `z_index`, `mass`, `speed`-style numbers, strings — these persist. `Vector2`, `Vector3`, `Color`, `Transform` **cannot be expressed in JSON**: passing `position: [10, 20]` is *silently dropped* (the node saves without the property). Set vectors/colors in the node's script (`_ready`) or by editing the `.tscn` text.
2. **Script attachment via `properties.script` only works on repo HEAD.** npm 0.1.0/0.1.1 set the raw string and silently fail. On npm builds, attach scripts by editing the `.tscn` (one `[ext_resource]` + one `script = ExtResource(...)` line — see [references/scene-file-format.md](references/scene-file-format.md)). This is the standard workflow regardless.
3. **`load_sprite` takes `nodePath`**, not `spriteNodePath`.
4. **`run_project` needs a main scene** — set `run/main_scene="res://main.tscn"` in `project.godot` `[application]`, or pass the scene argument. The error comes back clearly in `get_debug_output`: *"Can't run project: no main scene defined"*.
5. **`nodeType` must be a bare class name** — `Sprite2D`, `CharacterBody3D`, or a script class registered with `class_name` (repo HEAD resolves script classes only through the project's global class registry; raw paths are rejected by design).
6. **Paths are validated** — no `..` traversal; scene paths are relative to the project root.
7. **`add_node`/`load_sprite` save immediately**; `save_scene` is for re-saving or variant copies (`newPath`).

## The debug feedback loop

`run_project` + `get_debug_output` is the agent's eyes. Verified capture:

- `print("...")` → `output` array
- `push_error("...")` → `errors` array **with GDScript backtrace and `file:line`**
- Engine boot lines (version, renderer) always present

Poll `get_debug_output` a few seconds after `run_project`, then `stop_project` before editing files (the running process holds the project open).

## Scene files are text — edit them directly

`.tscn` is a readable text format. When a tool can't express something (scripts, vectors, connections, sub-resources), edit the file:

```
[gd_scene format=3]

[ext_resource type="Script" path="res://player.gd" id="1_player"]

[node name="Player" type="CharacterBody2D"]

[node name="Sprite2D" type="Sprite2D" parent="."]
position = Vector2(10, 20)

[node name="CollisionShape2D" type="CollisionShape2D" parent="."]
```

Godot accepts hand-written minimal scenes (no `unique_id`, no `uid` required). Full format: [references/scene-file-format.md](references/scene-file-format.md). Validate edits offline: `python scripts/check_scene.py <file.tscn>`.

## Version skew: npm vs repo

| | npm `0.1.1` (latest published) | repo HEAD (`1209744`) |
| - | ----- | ----- |
| `res://` values in `add_node` properties auto-load as resources | ✗ silently sets the raw string | ✓ loads, so `script`/`texture` persist |
| Script-class `nodeType` lookup | loads any `res://` path (RCE risk) | global class registry only (hardened) |

If script attachment via properties matters, build from source (`npm install && npm run build`, point the MCP config at `build/index.js`). Otherwise use `.tscn` text editing — it works on every version.

## Additional resources

- [references/tool-reference.md](references/tool-reference.md) — every tool, exact args, verified behaviors
- [references/scene-file-format.md](references/scene-file-format.md) — .tscn anatomy with worked examples
- [scripts/check_scene.py](scripts/check_scene.py) — offline .tscn validator (tests: [tests/test_check_scene.py](tests/test_check_scene.py))
- Skills: `godot-project-setup` (project.godot, input map, autoloads), `godot-gdscript`, `godot-2d-games`, `godot-3d-games`
