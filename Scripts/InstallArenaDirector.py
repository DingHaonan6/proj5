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
        deleted = unreal.EditorAssetLibrary.delete_loaded_asset(old)
        if not deleted:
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
    ("P1Eliminated", "Bool", False),
    ("P2Eliminated", "Bool", False),
    ("EliminationHeight", "Float", -500.0),
    ("EliminationWinner", "String", "PENDING"),
    ("EliminationReason", "String", "FELL_OUT_OF_WORLD"),
    ("DynamicEliminationInstalled", "Bool", True),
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

# A branchless Tick projection keeps the actual survival state live without
# relying on the unstable Python construction path for K2Node_IfThenElse.
tick_event = unreal.BlueprintEditorLibrary.create_entry_point(
    graph, "entry self.ReceiveTick", unreal.Vector2D(0, 980)
)
if not tick_event:
    fail("could not create Tick event")

drop_checks = []
for index, row in ((0, 980), (1, 1400)):
    player = create_node(graph, "GameplayStatics.GetPlayerCharacter", (360, row))
    set_pin(player, "PlayerIndex", index)
    valid = create_node(graph, "KismetSystemLibrary.IsValid", (520, row - 180))
    connect(unreal.BlueprintEditorLibrary.find_output_pin(player, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(valid, "Object"), "player validity " + str(index))
    location = create_node(graph, "Actor.K2_GetActorLocation", (600, row))
    connect(unreal.BlueprintEditorLibrary.find_output_pin(player, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(location, "self"), "player location " + str(index))
    split = create_node(graph, "KismetMathLibrary.BreakVector", (840, row))
    connect(unreal.BlueprintEditorLibrary.find_output_pin(location, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(split, "InVec"), "player vector " + str(index))
    dropped = create_node(graph, "KismetMathLibrary.Less_IntInt", (1080, row))
    connect(unreal.BlueprintEditorLibrary.find_output_pin(split, "Z"), unreal.BlueprintEditorLibrary.find_input_pin(dropped, "A"), "KillZ check " + str(index))
    set_pin(dropped, "B", -500.0)
    not_valid = create_node(graph, "KismetMathLibrary.Not_PreBool", (1080, row - 180))
    connect(unreal.BlueprintEditorLibrary.find_output_pin(valid, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(not_valid, "A"), "invalid pawn check " + str(index))
    drop_signal = create_node(graph, "KismetMathLibrary.BooleanOR", (1320, row - 180))
    connect(unreal.BlueprintEditorLibrary.find_output_pin(dropped, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(drop_signal, "A"), "height or invalid " + str(index))
    connect(unreal.BlueprintEditorLibrary.find_output_pin(not_valid, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(drop_signal, "B"), "invalid or height " + str(index))
    drop_checks.append(drop_signal)

p1_dropped = unreal.BlueprintEditorLibrary.find_output_pin(drop_checks[0], "ReturnValue")
p2_dropped = unreal.BlueprintEditorLibrary.find_output_pin(drop_checks[1], "ReturnValue")

select_p1_score = create_node(graph, "KismetMathLibrary.SelectInt", (1320, 980))
set_pin(select_p1_score, "A", 0)
set_pin(select_p1_score, "B", 1)
connect(p1_dropped, unreal.BlueprintEditorLibrary.find_input_pin(select_p1_score, "bPickA"), "P1 score select")
set_p1_score = create_node(graph, "set self.P1Score", (1560, 980))
connect(unreal.BlueprintEditorLibrary.find_output_pin(select_p1_score, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_p1_score, "P1Score"), "P1 score write")

select_p2_score = create_node(graph, "KismetMathLibrary.SelectInt", (1320, 1400))
set_pin(select_p2_score, "A", 0)
set_pin(select_p2_score, "B", 1)
connect(p2_dropped, unreal.BlueprintEditorLibrary.find_input_pin(select_p2_score, "bPickA"), "P2 score select")
set_p2_score = create_node(graph, "set self.P2Score", (1560, 1400))
connect(unreal.BlueprintEditorLibrary.find_output_pin(select_p2_score, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_p2_score, "P2Score"), "P2 score write")

set_p1_eliminated = create_node(graph, "set self.P1Eliminated", (1800, 980))
connect(p1_dropped, unreal.BlueprintEditorLibrary.find_input_pin(set_p1_eliminated, "P1Eliminated"), "P1 eliminated write")
set_p2_eliminated = create_node(graph, "set self.P2Eliminated", (1800, 1400))
connect(p2_dropped, unreal.BlueprintEditorLibrary.find_input_pin(set_p2_eliminated, "P2Eliminated"), "P2 eliminated write")

both_dropped = create_node(graph, "KismetMathLibrary.BooleanAND", (1320, 1820))
connect(p1_dropped, unreal.BlueprintEditorLibrary.find_input_pin(both_dropped, "A"), "both dropped P1")
connect(p2_dropped, unreal.BlueprintEditorLibrary.find_input_pin(both_dropped, "B"), "both dropped P2")

winner_if_p2 = create_node(graph, "KismetMathLibrary.SelectString", (1560, 2040))
set_pin(winner_if_p2, "A", "P1_RED")
set_pin(winner_if_p2, "B", "PENDING")
connect(p2_dropped, unreal.BlueprintEditorLibrary.find_input_pin(winner_if_p2, "bPickA"), "winner P2 drop")
winner_if_p1 = create_node(graph, "KismetMathLibrary.SelectString", (1800, 2040))
set_pin(winner_if_p1, "A", "P2_BLUE")
connect(p1_dropped, unreal.BlueprintEditorLibrary.find_input_pin(winner_if_p1, "bPickA"), "winner P1 drop")
connect(unreal.BlueprintEditorLibrary.find_output_pin(winner_if_p2, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(winner_if_p1, "B"), "winner fallback")
winner = create_node(graph, "KismetMathLibrary.SelectString", (2040, 2040))
set_pin(winner, "A", "DRAW")
connect(unreal.BlueprintEditorLibrary.find_output_pin(both_dropped, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(winner, "bPickA"), "winner draw")
connect(unreal.BlueprintEditorLibrary.find_output_pin(winner_if_p1, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(winner, "B"), "winner result")
set_winner = create_node(graph, "set self.EliminationWinner", (2280, 2040))
connect(unreal.BlueprintEditorLibrary.find_output_pin(winner, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_winner, "EliminationWinner"), "winner write")

result_if_p2 = create_node(graph, "KismetMathLibrary.SelectString", (1560, 2320))
set_pin(result_if_p2, "A", "P1_ELIMINATION")
set_pin(result_if_p2, "B", "PENDING")
connect(p2_dropped, unreal.BlueprintEditorLibrary.find_input_pin(result_if_p2, "bPickA"), "result P2 drop")
result_if_p1 = create_node(graph, "KismetMathLibrary.SelectString", (1800, 2320))
set_pin(result_if_p1, "A", "P2_ELIMINATION")
connect(p1_dropped, unreal.BlueprintEditorLibrary.find_input_pin(result_if_p1, "bPickA"), "result P1 drop")
connect(unreal.BlueprintEditorLibrary.find_output_pin(result_if_p2, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(result_if_p1, "B"), "result fallback")
result = create_node(graph, "KismetMathLibrary.SelectString", (2040, 2320))
set_pin(result, "A", "DRAW")
connect(unreal.BlueprintEditorLibrary.find_output_pin(both_dropped, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(result, "bPickA"), "result draw")
connect(unreal.BlueprintEditorLibrary.find_output_pin(result_if_p1, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(result, "B"), "result result")
set_result = create_node(graph, "set self.RoundResult", (2280, 2320))
connect(unreal.BlueprintEditorLibrary.find_output_pin(result, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_result, "RoundResult"), "result write")
set_state = create_node(graph, "set self.EliminationState", (2520, 2320))
connect(unreal.BlueprintEditorLibrary.find_output_pin(result, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_state, "EliminationState"), "state write")
set_reason = create_node(graph, "set self.EliminationReason", (2760, 2320))
connect(unreal.BlueprintEditorLibrary.find_output_pin(result, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_reason, "EliminationReason"), "reason write")

previous_tick = unreal.BlueprintEditorLibrary.find_then_pin(tick_event)
for node, label in [
    (set_p1_score, "Tick P1 score"),
    (set_p1_eliminated, "Tick P1 eliminated"),
    (set_p2_score, "Tick P2 score"),
    (set_p2_eliminated, "Tick P2 eliminated"),
    (set_winner, "Tick winner"),
    (set_result, "Tick result"),
    (set_state, "Tick state"),
    (set_reason, "Tick reason"),
]:
    connect(previous_tick, unreal.BlueprintEditorLibrary.find_execute_pin(node), label)
    previous_tick = unreal.BlueprintEditorLibrary.find_then_pin(node)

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
