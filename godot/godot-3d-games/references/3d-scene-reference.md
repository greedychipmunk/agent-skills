# 3D scene reference

## Coordinates, units, viewport

- Metric: 1 unit = 1 m. Gizmo colors: red X, green Y, blue Z. Grid cells 1×1 m.
- -Z forward, Y up, X right.
- Editor navigation: middle-drag orbit, Shift+F free-look (WASD/E/Q), F focus, keypad 5 perspective/ortho toggle.
- Camera3D: first to enter the tree becomes active; `current = true` overrides. Orthogonal `size` = view height in meters (tutorial uses 19).

## Lights

| Node | Use | Cost |
| ---- | --- | ---- |
| `DirectionalLight3D` | sun/moon — parallel rays, position irrelevant, rotation is direction | cheapest — use whenever possible |
| `OmniLight3D` | point light — `range` + attenuation | moderate |
| `SpotLight3D` | cone — adds `angle`/`angle_attenuation` | cheaper shadows than omni |
| `AreaLight3D` | rectangle (windows, billboards) | most expensive — sparingly; not in Compatibility renderer |

Common properties: `color`, `energy` (HDR multiplier), `negative`, `specular`, `bake_mode`, `cull_mask`. Shadows: `enabled`, `opacity`, `bias` (low = acne, high = peter-panning), `normal_bias` (preferred acne fix).

Gotchas:

- Spot shadows **break entirely above 89°** cone angle — use an omni instead.
- DirectionalLight shadows: PSSM splits; set max distance per scene for quality/perf.
- Renderer limits (per view): Forward+ 512 clustered elements; Mobile 8+8 per mesh; Compatibility 8+8 per mesh (raisable).
- Up to 8 DirectionalLights visible at once.

## StandardMaterial3D

The default 3D material — no shaders needed. Four ways to assign:

1. Material on the **mesh resource** (every instance gets it)
2. **Material slot** on the MeshInstance3D (that node only)
3. **Material Override** (overrides both)
4. **Material Overlay** (renders on top — shields, outlines)

Key properties: **Albedo** (base color/texture, multiplied together; alpha channel drives transparency), **Metallic** (leave Specular 0.5), **Roughness** (0 mirror → 1 diffuse), **Emission** (glow, unaffected by lighting), **Normal Map** (OpenGL-style), **Rim**, **Clearcoat**, **Ambient Occlusion**, **Height** (parallax visual only — use `HeightMapShape3D` for collision).

Transparency modes: `Alpha` (blend, no shadows), **`Alpha Scissor`** (cutout, casts shadows — foliage), `Alpha Hash` (dithered, casts shadows — hair), `Depth Pre-Pass` (opaque pass then blend, casts shadows).

## Environment & WorldEnvironment

The `Environment` **resource** does nothing by itself — enable it via (priority order):

1. `Camera3D` (highest — per-camera overrides)
2. `WorldEnvironment` node (**recommended**; only ONE per scene tree — more = warning)
3. Editor preview environment (editor-only, never in exports)

Background modes: `Sky` (with `ProceduralSkyMaterial` / `PanoramaSkyMaterial` 2:1 HDR / `PhysicalSkyMaterial`), `Clear Color`, `Custom Color`, `Keep` (fast indoors; "hall of mirrors" if sky visible), `Canvas`, `Camera Feed`. Background drives image-based lighting even when hidden.

Ambient light modes: `Background` (default), `Color` (flat), `Sky` + `Sky Contribution` blend; `Disabled` for indoors. For quality, prefer ReflectionProbe / VoxelGI / SDFGI over flat ambient.

`CameraAttributes` (exposure, DOF, auto-exposure): `CameraAttributesPractical` (default choice) vs `CameraAttributesPhysical` (real-world units; locks Camera3D FOV).

## GridMap (3D tilemaps)

Build levels from a `MeshLibrary` of meshes + collision + navigation:

1. Build a scene: root `Node3D`; each child a `MeshInstance3D` (**material on the mesh's slot, not the node's** — node materials are ignored), optional `StaticBody3D`+`CollisionShape3D` child, optional `NavigationRegion3D` child.
2. Scene → Export As → MeshLibrary (.tres).
3. `GridMap` node → assign `mesh_library`; set `cell_size` to mesh size; uncheck `Center Y`.

Code API: `set_cell_item(position: Vector3i, item: int, orientation := 0)` (negative item clears), `get_cell_item(pos)`, `local_to_map(local) -> Vector3i`, `map_to_local(map) -> Vector3` (use `to_global()`/`to_local()` for world coords), `get_used_cells()`.

GridMap is **not** a general node-on-grid system — meshes with collision/navigation only.

## AnimationPlayer (3D characters)

```gdscript
$AnimationPlayer.speed_scale = 4        # 4x speed while moving
$AnimationPlayer.play("float")          # or autoplay + loop in the editor
```

- Animation keys: `"library_name/animation_name"`; the default library omits the prefix.
- `play()` with the same name **resumes** a paused animation.
- `animation_finished` **never fires for looping animations** — poll `is_playing()` or use a timer instead.
- Property updates happen at process time — call `advance(0)` to force immediate update.
- Copy animations between scenes: Manage Animations → copy/paste (same node structure required).

## 3D-specific gotchas (from the docs)

- `velocity` is m/s — never multiply by `delta` when assigning it.
- `move_and_slide()` belongs in `_physics_process()` (uses physics delta internally).
- Editor preview sun/environment won't exist at runtime — add real nodes.
- Only one WorldEnvironment per scene tree; Camera3D's environment overrides it.
- Concave shapes only on StaticBody3D.
- Scene reload resets in-scene audio — autoload the music player.
- Object pooling "usually isn't needed" in GDScript (reference counting, not GC).
