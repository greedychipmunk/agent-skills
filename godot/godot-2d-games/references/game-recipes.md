# 2D game recipes

## Collision shapes (2D)

- `CollisionShape2D` (or `CollisionPolygon2D`) must be a **direct child** of the physics body — indirect children are ignored. Assign a `Shape2D` resource.
- Multiple shapes per body are fine; they don't collide with each other.
- **Primitives first**: `RectangleShape2D`, `CircleShape2D`, `CapsuleShape2D`, `SegmentShape2D`, `SeparationRayShape2D` (characters), `WorldBoundaryShape2D` (infinite floor). Most reliable + fastest for dynamic bodies.
- **Concave/trimesh** (`ConcavePolygonShape2D`) — StaticBody2D **only**. Level geometry when not using tilemaps.
- **Convex** (`ConvexPolygonShape2D`) — each shape must be convex; no editor workflow for 2D convex; usually just use primitives.
- Don't translate/rotate/scale CollisionShape nodes — defeats broad-phase optimization. Keep counts low on dynamic bodies.
- Debug: `Debug > Visible Collision Shapes` (running project); `Debug Color` on the shape; `Draw 2D Outlines` project setting.
- From a sprite image: select Sprite2D → **Sprite2D menu → Create CollisionPolygon2D Sibling** (Simplification / Shrink / Grow options).

## Tilemaps

Godot 4 uses **`TileMapLayer`** nodes (not the legacy `TileMap`):

- One layer per purpose (background / foreground / collision-only); layers overlap by design.
- Save the `TileSet` to an external resource when more than one layer shares it (resource dropdown → Save).
- Tiles can carry **collision, occlusion, and navigation shapes** in the TileSet editor.
- Physics: `Collision Enabled` on the layer. Navigation: prefer baking to `NavigationRegion2D` — built-in tilemap navigation has practical limitations, and **2D nav meshes cannot be stacked** (merge errors break pathfinding).
- Y-sorting: `Y Sort Enabled` on the CanvasItem + `Y Sort Origin` on the layer.
- Paint tools: Paint (right-click erase, Shift+drag line, Ctrl+Shift+drag rect, Ctrl+click picker), Bucket Fill (Contiguous = orthogonal neighbors only), Eraser.
- Removing a layer deletes its tiles; reordering/renaming doesn't.

## Camera2D

```gdscript
extends Camera2D

func _ready():
    position_smoothing_enabled = true
    position_smoothing_speed = 5.0
```

| Property | Default | Notes |
| -------- | ------- | ----- |
| `position_smoothing_enabled` | `false` | smooth follow |
| `position_smoothing_speed` | `5.0` | px/s |
| `zoom` | `Vector2(1, 1)` | >1 zooms in; keep X=Y |
| `limit_left/top/right/bottom` | ±10000000 | clamp to level bounds (`limit_enabled`) |
| `anchor_mode` | `1` (drag center) | `0` = fixed top-left |
| `process_callback` | idle | set to physics for `_physics_process` movement |

- **Only one active camera per viewport**; first to enter the tree wins.
- The node's `global_position` ≠ actual screen center when smoothing/limits are on — use `get_screen_center_position()`.
- Font gotcha: zooming blurs non-MSDF fonts; put UI in a `CanvasLayer` (ignores camera zoom) or enable MSDF.
- Camera2D works by changing `Viewport.canvas_transform` — cheaper than moving the whole world.

## CanvasLayers & draw order

- `CanvasLayer` = separate 2D rendering layer with its own transform; children stay fixed in screen space (HUDs, transitions). Layer `-1` behind, `1` in front; **higher = on top**; independent of scene-tree order.
- Plain draw order (no CanvasLayer): **topmost in the scene panel draws BEHIND** — background ColorRect goes first.
- `z_index` on any CanvasItem overrides order within a layer.
- Parallax: background layer with slower movement, or `ParallaxBackground` + `ParallaxLayer`.

## HUD details (from the official tutorial)

- Anchors define the origin for a Control's edges: ScoreLabel "Center Top", Message "Center", StartButton "Center Bottom".
- Default Control font is small and doesn't scale — set Theme Overrides → Font Sizes (tutorial uses 64).
- `Autowrap Mode: Word` on message labels.
- Full-Rect anchors for background ColorRects.

## Audio gotchas

- Imported audio has **Loop disabled by default** — for seamless music loops: click the stream → `Make Unique` → enable `Loop` in the Import dock, reimport.
- Music that must survive scene changes goes in an **autoload** (scene reload resets in-scene audio).

## Game flow patterns

```gdscript
# start on button
func _on_start_button_pressed():
    $StartButton.hide()
    start_game.emit()

# game over: stop everything, show message, offer restart
func game_over():
    $ScoreTimer.stop()
    $MobTimer.stop()
    $Music.stop()
    $DeathSound.play()
    $HUD.show_game_over()

# restart (retry overlay)
func _unhandled_input(event):
    if event.is_action_pressed("ui_accept") and $UserInterface/Retry.visible:
        get_tree().reload_current_scene()
```

- Timers auto-restart by default — one-shot timers need `one_shot = true` (start timers, message timers).
- Remove debug `new_game()` calls from `_ready()` before shipping — the game will auto-start.
- Keyboard shortcut on a button: Shortcut resource → Events → `InputEventAction` (binds the button to an input action like `start_game` on Enter).
