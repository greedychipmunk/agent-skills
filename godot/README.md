# Godot Skills

Five skills for building 2D and 3D games in [Godot](https://godotengine.org)
with the [Coding-Solo godot-mcp](https://github.com/Coding-Solo/godot-mcp)
server. Facts were verified two ways: extracted from the official
[godot-docs](https://github.com/godotengine/godot-docs) repository (pinned
master commit `a272665d`, 2026-12) and **round-tripped live against Godot
4.6.3 stable and the npm `@coding-solo/godot-mcp` 0.1.0/0.1.1 packages** —
tool parameters, scene formats, `project.godot` sections, and parse-error
messages were all confirmed by running them.

| Skill | Covers |
| ----- | ------ |
| [godot-2d-games](./godot-2d-games) | movement patterns, enemies & spawners, HUD, tilemaps, cameras, game loop |
| [godot-3d-games](./godot-3d-games) | CharacterBody3D, jump & squash, physics layers, lights, materials, environment, GridMap |
| [godot-gdscript](./godot-gdscript) | language + engine scripting patterns, offline syntax checker |
| [godot-mcp](./godot-mcp) | the MCP server itself — 14 tools, scene building, run/debug loop, version-skew gotchas |
| [godot-project-setup](./godot-project-setup) | project.godot, input actions, autoloads, display, asset import, project checker |

Three skills ship offline validators with their own test suites:
`godot-mcp/scripts/check_scene.py` (`.tscn` text validator, 31 tests),
`godot-gdscript/scripts/check_gdscript.py` (`.gd` static checker, 25 tests),
and `godot-project-setup/scripts/check_project.py` (`project.godot` checker,
22 tests). All are stdlib-only Python — no Godot install needed.

Typical game build order: `godot-project-setup` (project + inputs) →
`godot-mcp` (scenes + run loop) → `godot-gdscript` (scripts) →
`godot-2d-games` / `godot-3d-games` (gameplay recipes).

Godot and godot-mcp are their own projects (MIT); these skills are original
documentation under this repository's MIT license.
