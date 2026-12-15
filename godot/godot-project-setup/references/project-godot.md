# project.godot anatomy

INI-like text file at the project root. `;` starts a comment. Keys use `/` paths inside sections. Values are typed: bare numbers, quoted strings, `PackedStringArray(...)`, or brace blocks (`[input]` actions).

## [application]

```ini
[application]

config/name="My Game"
run/main_scene="res://scenes/main.tscn"
config/features=PackedStringArray("4.6")
```

- `run/main_scene` — the scene `run_project` / F5 launches. **Missing it is the #1 first-run failure** ("no main scene defined"). Point it at your game-scene `.tscn`, not the player.
- `config/features` — `PackedStringArray("<major.minor>")`; set it to your engine version.

## [autoload]

```ini
[autoload]

GameState="*res://scripts/game_state.gd"
MusicPlayer="*res://scenes/music_player.tscn"
```

- Order matters: entries load top-to-bottom; later autoloads can reference earlier ones.
- `*` prefix = enabled. The name becomes the global identifier (`GameState.score`).
- Scripts must extend `Node` (or a subclass); scenes get their root node as the singleton.

## [display]

```ini
[display]

window/size/viewport_width=480
window/size/viewport_height=720
window/stretch/mode="canvas_items"
window/stretch/aspect="keep"
```

| Key | Values |
| --- | ------ |
| `window/size/viewport_width` / `viewport_height` | internal resolution (ints) |
| `window/stretch/mode` | `"disabled"`, `"canvas_items"`, `"viewport"` |
| `window/stretch/aspect` | `"ignore"`, `"keep"`, `"keep_width"`, `"keep_height"`, `"expand"` |

`canvas_items` + `keep` = the official 2D tutorial default: art scales, UI coordinates stay in design pixels, aspect preserved (black bars).

## [input]

See [input-map.md](input-map.md) for the full format and keycode table. Shape:

```ini
[input]

move_left={
"deadzone": 0.5,
"events": [Object(InputEventKey,...,"physical_keycode":65,...)
, Object(InputEventKey,...,"physical_keycode":4194319,...)
]
}
```

Built-in actions that always exist: `ui_left`, `ui_right`, `ui_up`, `ui_down`, `ui_accept` (Enter/Space), `ui_cancel` (Esc), `ui_select`. Prefer custom actions for gameplay; keep `ui_*` for menus.

## [physics]

```ini
[physics]

2d/default_gravity=980
```

`get_gravity()` in CharacterBody2D scripts reads this (2D default 980 px/s²; 3D default 9.8 m/s²). Only set it to change tuning.

## [rendering]

Common 2D-quality knob:

```ini
[rendering]

textures/canvas_textures/default_texture_filter=0   # 0 = nearest (pixel art), 1 = linear (default)
```

## [layer_names]

Named physics layers make collision setup readable:

```ini
[layer_names]

2d_physics/layer_1="player"
2d_physics/layer_2="enemies"
2d_physics/layer_3="world"
3d_physics/layer_1="player"
3d_physics/layer_2="enemies"
3d_physics/layer_3="world"
```

## What NOT to hand-write

- `[editor_plugins]` — managed by the editor
- `[gui]` theme chains — use the editor or a theme `.tres`
- Anything under `.godot/` — generated cache, never committed
