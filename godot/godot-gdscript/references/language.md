# GDScript language reference

## Variables & typing

```gdscript
var a                       # null by default
var b = 5
var speed: float = 300.0    # explicit type
var label := $Label         # := infers the type
var sprite := $Character as Sprite2D   # cast; failed object cast -> null
```

Typed variables reject incompatible assignments. `:=` fails when the type isn't inferable (e.g. plain `get_node()` returns Node — annotate or cast).

Initialization order: member defaults → member initializers (top to bottom) → `_init()` → exported values from the scene → `@onready` vars → `_ready()`. So `_init()` sees script defaults, not Inspector values.

```gdscript
static var high_score = 0           # shared across instances
const MAX_HEALTH = 100              # CONSTANT_CASE
const Weapon = preload("res://weapon.gd")   # PascalCase for loaded classes

enum {TILE_BRICK, TILE_FLOOR}       # anonymous: values become global constants
enum State {IDLE, RUN = 5, JUMP}    # named: access via State.IDLE
```

## Functions

```gdscript
func add(a: int, b: int) -> int:
    return a + b
func greet(name := "world"):        # default args (trailing)
    print("hi ", name)
func square(x): return x * x        # one-liner
func noop(): pass
```

- Lambdas: `var cb := func(): print("hi")` — call with `cb.call()`
- Setters/getters on properties:

```gdscript
var health: int = 100:
    get:
        return health
    set(value):
        health = clampi(value, 0, MAX_HEALTH)
```

## Control flow

```gdscript
if x < 5:
    pass
elif x > 10:        # elif — NOT "else if"
    pass
else:
    pass

for i in 3:                     # 0,1,2
    pass
for i in range(2, 8, 2):        # 2,4,6
    pass
for item in inventory:
    pass
for key in dict:                # iterates keys
    pass

while energy > 0:
    energy -= 1

match state:
    State.IDLE:
        idle()
    [1, 2, var x]:              # array pattern with binding
        print(x)
    _:
        pass
```

## Arrays & dictionaries

```gdscript
var arr := [1, 2, 3]
arr.append(4)
arr.erase(2)                    # by value
arr.remove_at(0)                # by index
arr.back()                      # last; arr[-1] also works
var has := arr.has(3)
var picked := arr.pick_random()
arr.shuffle()
arr.sort_custom(func(a, b): return a.score < b.score)

var dict := {"hp": 10, 2: "two"}
dict.hp = 20                    # dot access works for string keys
dict["gold"] = 5
var val := dict.get("silver", 0)    # default when missing
dict.erase("gold")

var typed: Array[int] = [1, 2]
var scenes: Array[PackedScene] = []
```

Containers pass by reference; `duplicate()` copies.

## String formatting

```gdscript
print("Score: %s" % score)                  # %s anything, %d int, %f float, %% literal
print("Point (%d, %d)" % [x, y])            # multiple -> array
var s := "Hi {name} v{ver}".format({"name": "Godette", "ver": "4.6"})
var t := "Hi, " + name + " v" + str(version)
```

Prefer `%` or `format()` over concatenation.

## await & coroutines

```gdscript
func show_message(text):
    $Label.text = text
    await get_tree().create_timer(1.0).timeout   # one-shot delay
    $Label.hide()

var confirmed := await ask_user()   # caller must also await
```

Awaiting a signal returns its single argument, an Array of arguments, or `null`.

## Common parse errors (verified on 4.6.3)

| Mistake | Engine says |
| ------- | ----------- |
| `else if` | `Expected ":" after "else".` |
| `None` | `Identifier "None" not declared` |
| `True` / `False` | `Identifier "True" not declared` |
| `def foo():` | `Unexpected identifier "def" in class body` |
| mixed tabs/spaces | indentation error |

`&&`, `||`, `!` are accepted alongside `and`, `or`, `not`.
