# Input map

## Method A — project.godot `[input]` section

One block per action. Verified against Godot 4.6.3:

```ini
[input]

move_left={
"deadzone": 0.5,
"events": [Object(InputEventKey,"resource_local_to_scene":false,"resource_name":"","device":-1,"window_id":0,"alt_pressed":false,"shift_pressed":false,"ctrl_pressed":false,"meta_pressed":false,"pressed":false,"keycode":0,"physical_keycode":65,"key_label":0,"unicode":97,"location":0,"echo":false,"script":null)
, Object(InputEventKey,"resource_local_to_scene":false,"resource_name":"","device":-1,"window_id":0,"alt_pressed":false,"shift_pressed":false,"ctrl_pressed":false,"meta_pressed":false,"pressed":false,"keycode":0,"physical_keycode":4194319,"key_label":0,"unicode":97,"location":0,"echo":false,"script":null)
]
}
```

Rules:

- The block is `{` … `}` with `"deadzone": <float>` first, then `"events": [...]`.
- Multiple events join with a leading comma on the next line (`, Object(...)`).
- Keep the `Object(InputEventKey,...)` field list exactly as shown — it's the serialized constructor; Godot parses it as an object literal.
- Set **`physical_keycode`** for gameplay keys; leave `keycode` at `0`.
- `unicode` is cosmetic (character preview in the editor); `device=-1` means "all devices".

## Method B — runtime registration (InputMap API)

In an autoload or any early `_ready()`:

```gdscript
extends Node

func _ready() -> void:
    _ensure_action("move_left", [KEY_A, KEY_LEFT])
    _ensure_action("move_right", [KEY_D, KEY_RIGHT])
    _ensure_action("jump", [KEY_SPACE])

func _ensure_action(action: String, keys: Array) -> void:
    if InputMap.has_action(action):
        return
    InputMap.add_action(action, 0.5)
    for key in keys:
        var ev := InputEventKey.new()
        ev.physical_keycode = key
        InputMap.action_add_event(action, ev)
```

Use when actions are dynamic (rebinding menus) or when you'd rather not ship a big `[input]` block. Method A is more discoverable and what the editor produces — prefer it for fixed controls.

## Key constants (`@GlobalScope`)

| Constant | Value | Constant | Value |
| -------- | ----- | -------- | ----- |
| `KEY_SPACE` | 32 | `KEY_ESCAPE` | 4194305 |
| `KEY_A` | 65 | `KEY_TAB` | 4194306 |
| `KEY_D` | 68 | `KEY_ENTER` | 4194309 |
| `KEY_E` | 69 | `KEY_LEFT` | 4194319 |
| `KEY_Q` | 81 | `KEY_UP` | 4194320 |
| `KEY_R` | 82 | `KEY_RIGHT` | 4194321 |
| `KEY_S` | 83 | `KEY_DOWN` | 4194322 |
| `KEY_W` | 87 | `KEY_SHIFT` | 4194325 |
| `KEY_X` | 88 | | |
| `KEY_Z` | 90 | | |

A–Z run 65–90 in ASCII order; digits 0–9 are 48–57. In code, always use the `KEY_*` constants — the numbers only matter when hand-writing `[input]` blocks.

## `physical_keycode` vs `keycode`

- `physical_keycode` — key **position** (WASD stays WASD on AZERTY). Use for movement/actions.
- `keycode` — OS-mapped **character** (what `unicode` reflects). Use for typing/shortcuts.

## Reading input in scripts

```gdscript
# polling (per-frame)
Input.is_action_pressed("move_left")      # held
Input.is_action_just_pressed("jump")      # this frame only
Input.get_axis("move_left", "move_right") # -1..1
Input.get_vector("left", "right", "up", "down")  # normalized Vector2

# events (in _unhandled_input)
func _unhandled_input(event):
    if event.is_action_pressed("shoot"):
        shoot()
```

Polling for held movement; `is_action_just_pressed` for single-shot actions; `_unhandled_input` when the event itself matters (e.g. mouse position at click).

## Gamepad

`InputEventJoypadMotion` (axes) and `InputEventJoypadButton` serialize in the same `[input]` blocks with `"axis":<n>` / `"button_index":<n>`. Built-in `ui_*` actions already cover D-pad/A/B. For custom pad actions, add events via the runtime API with `InputEventJoypadButton.new()` and `button_index = JOY_BUTTON_A` etc.
