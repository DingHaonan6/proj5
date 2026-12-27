"""Build and place the first playable round director for the UE slice.

The director intentionally stays Blueprint-only.  It owns explicit round
metadata and a real BeginPlay -> countdown -> active -> timeout execution
chain.  The chain currently announces state through PrintString so it can be
observed in a headless log without depending on HUD bindings.
"""
import unreal

BP_PATH = "/Game/MutualNoYield/Blueprints/BP_ArenaDirector"
MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"


def log(message):
    unreal.log("[MutualNoYield][DIRECTOR] " + str(message))


def fail(message):
    unreal.log_error("[MutualNoYield][DIRECTOR] " + str(message))
    raise RuntimeError(message)


def set_pin(node, pin_name, value):
    pin = unreal.BlueprintEditorLibrary.find_input_pin(node, pin_name)
    if not pin:
        # Variable-set nodes expose the member name in UE 5.9.  Keep a small
        # fallback for engine builds that expose it as Value/NewValue.
        for fallback_name in ["Value", "NewValue", "bNewValue", "InValue"]:
            pin = unreal.BlueprintEditorLibrary.find_input_pin(node, fallback_name)
            if pin:
                break
    if not pin:
        log("input pin missing on " + str(node) + ": " + pin_name)
        return False
    try:
        unreal.BlueprintGraphPinLibrary.set_pin_value(pin, str(value))
        return True
    except Exception as error:
        log("could not set pin " + pin_name + ": " + str(error))
        return False


def connect(output_pin, input_pin, label):
    if not output_pin or not input_pin:
        fail("missing pin for " + label)
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(output_pin, input_pin):
        fail("could not connect " + label)


def create_node(graph, reference, location):
    node = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, reference, unreal.Vector2D(*location)
    )
    if not node:
        fail("could not create node " + reference)
    return node


# Start from a clean product asset so no probe nodes or temporary references
# can leak into the delivered director.
old = unreal.load_asset(BP_PATH)
if old:
    try:
        unreal.EditorAssetLibrary.delete_asset(BP_PATH)
    except Exception as error:
        log("stale director delete warning: " + str(error))

assets = unreal.AssetToolsHelpers.get_asset_tools()
factory = unreal.BlueprintFactory()
factory.set_editor_property("parent_class", unreal.Actor)
blueprint = assets.create_asset(
    "BP_ArenaDirector", "/Game/MutualNoYield/Blueprints", unreal.Blueprint, factory
)
if not blueprint:
    blueprint = unreal.load_asset(BP_PATH)
if not blueprint:
    fail("could not create ArenaDirector blueprint")

graph = unreal.BlueprintEditorLibrary.find_event_graph(blueprint)
if not graph:
    fail("could not find ArenaDirector EventGraph")

# Explicit public state is available to HUD/GameMode work even while the
# visual layer chooses its own presentation.
variables = [
    ("RoundState", "String", "COUNTDOWN"),
    ("RoundTimeRemaining", "Float", 60.0),
    ("P1Score", "Int", 0),
    ("P2Score", "Int", 0),
    ("RoundActive", "Bool", False),
    ("RoundNumber", "Int", 1),
    ("RoundResult", "String", "PENDING"),
    ("CountdownDuration", "Float", 3.0),
    ("RoundDuration", "Float", 60.0),
    ("EliminationState", "String", "ROUND_OVER_ELIMINATION"),
]
for name, type_name, _ in variables:
    try:
        unreal.BlueprintEditorLibrary.add_member_variable(
            blueprint,
            name,
            unreal.BlueprintEditorLibrary.get_basic_type_by_name(type_name),
        )
    except Exception as error:
        log("variable " + name + " already exists or could not be added: " + str(error))

# A deterministic execution chain gives the asset real round behavior without
# introducing C++ or fragile custom node APIs.
event = unreal.BlueprintEditorLibrary.create_entry_point(
    graph, "entry self.ReceiveBeginPlay", unreal.Vector2D(0, 0)
)
if not event:
    fail("could not create BeginPlay event")

set_countdown_state = create_node(graph, "set self.RoundState", (300, -260))
set_countdown_time = create_node(graph, "set self.RoundTimeRemaining", (520, -260))
set_countdown_active = create_node(graph, "set self.RoundActive", (740, -260))
start_notice = create_node(graph, "KismetSystemLibrary.PrintString", (980, 0))
countdown = create_node(graph, "KismetSystemLibrary.Delay", (1240, 0))
set_active_state = create_node(graph, "set self.RoundState", (1480, -260))
set_active_time = create_node(graph, "set self.RoundTimeRemaining", (1700, -260))
set_active_active = create_node(graph, "set self.RoundActive", (1920, -260))
active_notice = create_node(graph, "KismetSystemLibrary.PrintString", (2140, 0))
round_timer = create_node(graph, "KismetSystemLibrary.Delay", (2400, 0))
set_result_state = create_node(graph, "set self.RoundState", (2660, -260))
set_result_time = create_node(graph, "set self.RoundTimeRemaining", (2880, -260))
set_result_active = create_node(graph, "set self.RoundActive", (3100, -260))
set_result_result = create_node(graph, "set self.RoundResult", (3320, -260))
timeout_notice = create_node(graph, "KismetSystemLibrary.PrintString", (3540, 0))
restart_event = unreal.BlueprintEditorLibrary.create_entry_point(
    graph, "entry Custom|RestartRound", unreal.Vector2D(360, 520)
)
if not restart_event:
    fail("could not create RestartRound custom event")
restart_level = create_node(graph, "GameplayStatics.OpenLevel", (720, 520))

connect(
    unreal.BlueprintEditorLibrary.find_then_pin(event),
    unreal.BlueprintEditorLibrary.find_execute_pin(set_countdown_state),
    "BeginPlay -> countdown state",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(set_countdown_state),
    unreal.BlueprintEditorLibrary.find_execute_pin(set_countdown_time),
    "countdown state -> countdown time",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(set_countdown_time),
    unreal.BlueprintEditorLibrary.find_execute_pin(set_countdown_active),
    "countdown time -> inactive state",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(set_countdown_active),
    unreal.BlueprintEditorLibrary.find_execute_pin(start_notice),
    "inactive state -> countdown notice",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(start_notice),
    unreal.BlueprintEditorLibrary.find_execute_pin(countdown),
    "countdown notice -> countdown delay",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(countdown),
    unreal.BlueprintEditorLibrary.find_execute_pin(set_active_state),
    "countdown delay -> active state",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(set_active_state),
    unreal.BlueprintEditorLibrary.find_execute_pin(set_active_time),
    "active state -> active time",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(set_active_time),
    unreal.BlueprintEditorLibrary.find_execute_pin(set_active_active),
    "active time -> active flag",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(set_active_active),
    unreal.BlueprintEditorLibrary.find_execute_pin(active_notice),
    "active flag -> active notice",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(active_notice),
    unreal.BlueprintEditorLibrary.find_execute_pin(round_timer),
    "active notice -> round timer",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(round_timer),
    unreal.BlueprintEditorLibrary.find_execute_pin(set_result_state),
    "round timer -> result state",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(set_result_state),
    unreal.BlueprintEditorLibrary.find_execute_pin(set_result_time),
    "result state -> result time",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(set_result_time),
    unreal.BlueprintEditorLibrary.find_execute_pin(set_result_active),
    "result time -> result flag",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(set_result_active),
    unreal.BlueprintEditorLibrary.find_execute_pin(set_result_result),
    "result flag -> result value",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(set_result_result),
    unreal.BlueprintEditorLibrary.find_execute_pin(timeout_notice),
    "result value -> timeout notice",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(restart_event),
    unreal.BlueprintEditorLibrary.find_execute_pin(restart_level),
    "RestartRound -> OpenLevel",
)

# Set nodes are public state transitions. PrintString exposes the same states
# in UE logs and PIE output so a headless run can verify the chain.
set_pin(set_countdown_state, "RoundState", "COUNTDOWN")
set_pin(set_countdown_time, "RoundTimeRemaining", 3.0)
set_pin(set_countdown_active, "RoundActive", "false")
set_pin(start_notice, "InString", "ROUND_COUNTDOWN | 3 seconds")
set_pin(start_notice, "Duration", 2.0)
set_pin(countdown, "Duration", 3.0)
set_pin(set_active_state, "RoundState", "ROUND_ACTIVE")
set_pin(set_active_time, "RoundTimeRemaining", 60.0)
set_pin(set_active_active, "RoundActive", "true")
set_pin(active_notice, "InString", "ROUND_ACTIVE | sweepers live")
set_pin(active_notice, "Duration", 2.0)
set_pin(round_timer, "Duration", 60.0)
set_pin(set_result_state, "RoundState", "ROUND_OVER_TIMEOUT")
set_pin(set_result_time, "RoundTimeRemaining", 0.0)
set_pin(set_result_active, "RoundActive", "false")
set_pin(set_result_result, "RoundResult", "TIMEOUT")
set_pin(timeout_notice, "InString", "ROUND_OVER_TIMEOUT | press restart")
set_pin(timeout_notice, "Duration", 4.0)
set_pin(restart_level, "LevelName", "/Game/MutualNoYield/Maps/Lvl_Ring3D")

# Defaults live on the generated class CDO and are visible/editable in the
# Details panel for future HUD or gameplay binding.
unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
if generated_class:
    cdo = generated_class.get_default_object()
    for name, _, value in variables:
        try:
            cdo.set_editor_property(name, value)
        except Exception as error:
            log("default " + name + " warning: " + str(error))
unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint)

# Place one director actor in the ring map.  It has no visible primitive and
# therefore cannot overlap PlayerStarts or displace spawn checks.
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH):
    fail("could not load ring map")
actor = None
for candidate in unreal.EditorLevelLibrary.get_all_level_actors():
    if candidate.get_actor_label() == "ArenaDirector":
        actor = candidate
        break
if not actor:
    director_class = unreal.load_class(None, BP_PATH + ".BP_ArenaDirector_C")
    if not director_class:
        fail("could not load ArenaDirector generated class")
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        director_class, unreal.Vector(0, 0, 120), unreal.Rotator(0, 0, 0)
    )
    if not actor:
        fail("could not spawn ArenaDirector actor")
    actor.set_actor_label("ArenaDirector")
else:
    actor.set_actor_location(unreal.Vector(0, 0, 120), False, True)

level_editor.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
unreal.log("[MutualNoYield][DIRECTOR] ArenaDirector installed")
