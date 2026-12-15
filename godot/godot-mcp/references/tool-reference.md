# godot-mcp tool reference

All arguments are camelCase at the MCP layer and converted to snake_case for the bundled GDScript. Paths are relative to the project root; absolute project paths are checked for `..` traversal and for a `project.godot` file.

## Editor & execution

### launch_editor
`projectPath` — opens `godot -e --path <project>`. Returns immediately; the editor runs detached.

### run_project
`projectPath`, optional `scene` (e.g. `res://level1.tscn`).

Spawns `godot -d --path <project> [scene]` with piped output. **Kills any previously running project first** — only one run at a time. Without `scene`, the project's `run/main_scene` is used; if unset, the run fails with *"no main scene defined"* (visible in `get_debug_output`).

### get_debug_output
No arguments. Returns `{ output: [...], errors: [...] }` from the current run. `print()` lands in `output`; `push_error()`/engine errors land in `errors` with GDScript backtraces (`file:line`). Poll a few seconds after starting.

### stop_project
No arguments. Kills the run and returns `{ message, finalOutput, finalErrors }`.

### get_godot_version
No arguments. Returns e.g. `4.6.3.stable.official.7d41c59c4`. Use it first to confirm `GODOT_PATH` resolves.

## Projects

### list_projects
`directory`, optional `recursive` (default false). Finds directories containing `project.godot`.

### get_project_info
`projectPath`. Returns `{ name, path, godotVersion, structure: { scenes, scripts, assets, other } }` — counts by file type.

## Scenes & nodes

### create_scene
`projectPath`, `scenePath`, `rootNodeType`.

Creates a `.tscn` whose root is any instantiable built-in class (`Node2D`, `CharacterBody2D`, `Node3D`, `Control`, …). The root node is named `root`. Overwrites an existing file at `scenePath`.

### add_node
`projectPath`, `scenePath`, `parentNodePath`, `nodeType`, `nodeName`, optional `properties` (object).

- `parentNodePath`: `"root"` for a child of the scene root, `"root/Player"` for deeper (the `root/` prefix is stripped, then resolved as a path under the root)
- `nodeType`: bare class name — `Sprite2D`, `CollisionShape2D`, `Camera3D`, `Timer`, …; script classes registered with `class_name` work on repo HEAD (registry lookup only)
- `nodeName`: any valid node name; must be unique among siblings (Godot auto-renames duplicates like `Sprite2D2`)
- `properties`: **JSON scalars only** — `bool`/`int`/`float`/`String` persist (`visible`, `z_index`, `mass`, `text`, …). Vector/Color/Transform values are silently dropped (JSON arrays don't convert). `res://` string values auto-load as resources **on repo HEAD only** — on npm 0.1.x, `script: "res://x.gd"` silently fails; edit the `.tscn` instead

Saves the scene immediately. Each call reloads the scene from disk first, so calls compose.

### load_sprite
`projectPath`, `scenePath`, `nodePath`, `texturePath`.

Sets `texture` on a Sprite2D node. **`nodePath`** (not `spriteNodePath`): `"root/Player/Sprite2D"`. `texturePath` is relative to the project (`art/player.png`). Persists as an `[ext_resource type="Texture2D"]`. The texture must already be imported (run the editor once, or `godot --headless --path . --import`).

### save_scene
`projectPath`, `scenePath`, optional `newPath`.

Re-loads, re-packs, and saves the scene. With `newPath` (relative), writes a variant copy and creates missing directories. Not usually needed — `add_node`/`load_sprite` save on every call.

### export_mesh_library
`projectPath`, `scenePath`, `outputPath`, optional `itemNames` (array).

Exports a 3D `.tscn` as a `.res` MeshLibrary for GridMap use. Defaults to all mesh items.

## UIDs (Godot 4.4+)

### get_uid
`projectPath`, `filePath` (relative). Returns the resource UID.

### update_project_uids
`projectPath` — resaves resources to refresh UID references (use after moving/renaming files).

## Error responses

Failures return `{ isError: true }` with a message plus "Possible solutions". Silent partial failures (the dangerous kind) are the property-type and script-attachment limits in the SKILL.md — the tool reports success while the scene on disk lacks the value. After any `add_node` with properties, read the `.tscn` back and confirm the property lines are present.
