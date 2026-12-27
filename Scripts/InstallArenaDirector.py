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


def value_pin(node, variable_name):
    """Resolve a variable-get output across UE5 Python pin naming variants."""
    for pin_name in [variable_name, "ReturnValue", "Value"]:
        pin = unreal.BlueprintEditorLibrary.find_output_pin(node, pin_name)
        if pin:
            return pin
    fail("could not resolve value pin " + variable_name)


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
    ("RoundTimeRemaining", "Float", 15.0),
    ("P1Score", "Int", 0),
    ("P2Score", "Int", 0),
    ("RoundActive", "Bool", False),
    ("RoundNumber", "Int", 1),
    ("RoundResult", "String", "PENDING"),
    ("CountdownDuration", "Float", 3.0),
    ("RoundDuration", "Float", 15.0),
    ("EliminationState", "String", "ROUND_OVER_ELIMINATION"),
    ("P1Eliminated", "Bool", False),
    ("P2Eliminated", "Bool", False),
    ("EliminationHeight", "Float", -180.0),
    ("EliminationWinner", "String", "PENDING"),
    ("EliminationReason", "String", "FELL_OUT_OF_WORLD"),
    ("DynamicEliminationInstalled", "Bool", True),
    ("MatchP1Score", "Int", 0),
    ("MatchP2Score", "Int", 0),
    ("CompletedRounds", "Int", 0),
    ("MaxRounds", "Int", 3),
    ("FinalWinner", "String", "PENDING"),
    ("MatchState", "String", "MATCH_ACTIVE"),
    ("RoundCommitted", "Bool", False),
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
restart_game_mode = create_node(graph, "GameplayStatics.GetGameMode", (720, 520))
restart_controller_0 = create_node(graph, "GameplayStatics.GetPlayerController", (900, 520))
restart_controller_1 = create_node(graph, "GameplayStatics.GetPlayerController", (900, 700))
restart_player_0 = create_node(graph, "GameMode.RestartPlayer", (1140, 520))
restart_player_1 = create_node(graph, "GameMode.RestartPlayer", (1380, 520))
restart_round_state = create_node(graph, "set self.RoundState", (1620, 520))
restart_round_active = create_node(graph, "set self.RoundActive", (1840, 520))
restart_round_result = create_node(graph, "set self.RoundResult", (2060, 520))
restart_committed = create_node(graph, "set self.RoundCommitted", (2280, 520))
restart_p1_eliminated = create_node(graph, "set self.P1Eliminated", (2500, 520))
restart_p2_eliminated = create_node(graph, "set self.P2Eliminated", (2720, 520))
restart_winner = create_node(graph, "set self.EliminationWinner", (2940, 520))
restart_reason = create_node(graph, "set self.EliminationReason", (3160, 520))
restart_elimination_state = create_node(graph, "set self.EliminationState", (3380, 520))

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
set_pin(restart_controller_0, "PlayerIndex", 0)
set_pin(restart_controller_1, "PlayerIndex", 1)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(restart_event),
    unreal.BlueprintEditorLibrary.find_execute_pin(restart_player_0),
    "RestartRound -> restart P1",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(restart_player_0),
    unreal.BlueprintEditorLibrary.find_execute_pin(restart_player_1),
    "restart P1 -> restart P2",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(restart_player_1),
    unreal.BlueprintEditorLibrary.find_execute_pin(restart_round_state),
    "restart P2 -> round state",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(restart_round_state),
    unreal.BlueprintEditorLibrary.find_execute_pin(restart_round_active),
    "round state -> active",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(restart_round_active),
    unreal.BlueprintEditorLibrary.find_execute_pin(restart_round_result),
    "active -> pending result",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(restart_round_result),
    unreal.BlueprintEditorLibrary.find_execute_pin(restart_committed),
    "pending result -> clear commit latch",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(restart_committed),
    unreal.BlueprintEditorLibrary.find_execute_pin(restart_p1_eliminated),
    "clear commit latch -> reset P1 elimination",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(restart_p1_eliminated),
    unreal.BlueprintEditorLibrary.find_execute_pin(restart_p2_eliminated),
    "reset P1 elimination -> reset P2 elimination",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(restart_p2_eliminated),
    unreal.BlueprintEditorLibrary.find_execute_pin(restart_winner),
    "reset P2 elimination -> reset winner",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(restart_winner),
    unreal.BlueprintEditorLibrary.find_execute_pin(restart_reason),
    "reset winner -> reset reason",
)
connect(
    unreal.BlueprintEditorLibrary.find_then_pin(restart_reason),
    unreal.BlueprintEditorLibrary.find_execute_pin(restart_elimination_state),
    "reset reason -> reset elimination state",
)
connect(
    unreal.BlueprintEditorLibrary.find_output_pin(restart_game_mode, "ReturnValue"),
    unreal.BlueprintEditorLibrary.find_input_pin(restart_player_0, "self"),
    "game mode -> restart P1 target",
)
connect(
    unreal.BlueprintEditorLibrary.find_output_pin(restart_game_mode, "ReturnValue"),
    unreal.BlueprintEditorLibrary.find_input_pin(restart_player_1, "self"),
    "game mode -> restart P2 target",
)
connect(
    unreal.BlueprintEditorLibrary.find_output_pin(restart_controller_0, "ReturnValue"),
    unreal.BlueprintEditorLibrary.find_input_pin(restart_player_0, "NewPlayer"),
    "P1 controller -> restart P1",
)
connect(
    unreal.BlueprintEditorLibrary.find_output_pin(restart_controller_1, "ReturnValue"),
    unreal.BlueprintEditorLibrary.find_input_pin(restart_player_1, "NewPlayer"),
    "P2 controller -> restart P2",
)
set_pin(restart_round_state, "RoundState", "ROUND_ACTIVE")
set_pin(restart_round_active, "RoundActive", "true")
set_pin(restart_round_result, "RoundResult", "PENDING")
set_pin(restart_committed, "RoundCommitted", "false")
set_pin(restart_p1_eliminated, "P1Eliminated", "false")
set_pin(restart_p2_eliminated, "P2Eliminated", "false")
set_pin(restart_winner, "EliminationWinner", "PENDING")
set_pin(restart_reason, "EliminationReason", "ROUND_RESET")
set_pin(restart_elimination_state, "EliminationState", "ROUND_ACTIVE")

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
    set_pin(dropped, "B", -180.0)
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
active_getter = create_node(graph, "self.RoundActive", (2040, 2520))
result_committed_getter = create_node(graph, "self.RoundCommitted", (2040, 2660))
result_hold_gate = create_node(graph, "KismetMathLibrary.BooleanOR", (2200, 2520))
connect(value_pin(active_getter, "RoundActive"), unreal.BlueprintEditorLibrary.find_input_pin(result_hold_gate, "A"), "result active hold")
connect(value_pin(result_committed_getter, "RoundCommitted"), unreal.BlueprintEditorLibrary.find_input_pin(result_hold_gate, "B"), "result committed hold")
result_old_getter = create_node(graph, "self.RoundResult", (2200, 2660))
result_value_select = create_node(graph, "KismetMathLibrary.SelectString", (2360, 2520))
connect(value_pin(result_old_getter, "RoundResult"), unreal.BlueprintEditorLibrary.find_input_pin(result_value_select, "A"), "result committed value")
connect(unreal.BlueprintEditorLibrary.find_output_pin(result, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(result_value_select, "B"), "result current value")
connect(value_pin(result_committed_getter, "RoundCommitted"), unreal.BlueprintEditorLibrary.find_input_pin(result_value_select, "bPickA"), "result committed selector")
result_preserver = create_node(graph, "KismetMathLibrary.SelectString", (2440, 2320))
set_pin(result_preserver, "B", "PENDING")
connect(unreal.BlueprintEditorLibrary.find_output_pin(result_value_select, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(result_preserver, "A"), "result active value")
connect(unreal.BlueprintEditorLibrary.find_output_pin(result_hold_gate, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(result_preserver, "bPickA"), "result active or committed gate")
set_result = create_node(graph, "set self.RoundResult", (2520, 2320))
connect(unreal.BlueprintEditorLibrary.find_output_pin(result_preserver, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_result, "RoundResult"), "result write")
set_state = create_node(graph, "set self.EliminationState", (2520, 2320))
connect(unreal.BlueprintEditorLibrary.find_output_pin(result, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_state, "EliminationState"), "state write")
set_reason = create_node(graph, "set self.EliminationReason", (2760, 2320))
connect(unreal.BlueprintEditorLibrary.find_output_pin(result, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_reason, "EliminationReason"), "reason write")

# The first fall frame commits the live round score exactly once.  The latch
# lets the same-level round reset clear it before the next round begins.
round_over = create_node(graph, "KismetMathLibrary.BooleanOR", (3000, 1820))
connect(p1_dropped, unreal.BlueprintEditorLibrary.find_input_pin(round_over, "A"), "round over P1")
connect(p2_dropped, unreal.BlueprintEditorLibrary.find_input_pin(round_over, "B"), "round over P2")
round_active_gate = create_node(graph, "KismetMathLibrary.BooleanAND", (3200, 1820))
connect(unreal.BlueprintEditorLibrary.find_output_pin(round_over, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(round_active_gate, "A"), "round over active gate")
connect(value_pin(active_getter, "RoundActive"), unreal.BlueprintEditorLibrary.find_input_pin(round_active_gate, "B"), "round active gate")
committed_getter = create_node(graph, "self.RoundCommitted", (3000, 1980))
not_committed = create_node(graph, "KismetMathLibrary.Not_PreBool", (3200, 1980))
connect(value_pin(committed_getter, "RoundCommitted"), unreal.BlueprintEditorLibrary.find_input_pin(not_committed, "A"), "commit latch invert")
commit_pulse = create_node(graph, "KismetMathLibrary.BooleanAND", (3400, 1900))
connect(unreal.BlueprintEditorLibrary.find_output_pin(round_active_gate, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(commit_pulse, "A"), "commit round over while active")
connect(unreal.BlueprintEditorLibrary.find_output_pin(not_committed, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(commit_pulse, "B"), "commit first frame")

# A committed fall immediately closes the active round for feedback. The
# timeout chain still owns the delayed reset and next-round restart.
immediate_active_getter = create_node(graph, "self.RoundActive", (2880, 2520))
immediate_not_commit = create_node(graph, "KismetMathLibrary.Not_PreBool", (3060, 2520))
immediate_active_and = create_node(graph, "KismetMathLibrary.BooleanAND", (3220, 2520))
connect(unreal.BlueprintEditorLibrary.find_output_pin(commit_pulse, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(immediate_not_commit, "A"), "immediate active inverse pulse")
connect(value_pin(immediate_active_getter, "RoundActive"), unreal.BlueprintEditorLibrary.find_input_pin(immediate_active_and, "A"), "immediate active hold")
connect(unreal.BlueprintEditorLibrary.find_output_pin(immediate_not_commit, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(immediate_active_and, "B"), "immediate elimination active gate")
set_immediate_active = create_node(graph, "set self.RoundActive", (3240, 2520))
connect(unreal.BlueprintEditorLibrary.find_output_pin(immediate_active_and, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_immediate_active, "RoundActive"), "immediate active write")
immediate_state_getter = create_node(graph, "self.RoundState", (2880, 2660))
immediate_state_select = create_node(graph, "KismetMathLibrary.SelectString", (3060, 2660))
set_pin(immediate_state_select, "A", "ROUND_OVER_ELIMINATION")
connect(value_pin(immediate_state_getter, "RoundState"), unreal.BlueprintEditorLibrary.find_input_pin(immediate_state_select, "B"), "immediate state hold")
connect(unreal.BlueprintEditorLibrary.find_output_pin(commit_pulse, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(immediate_state_select, "bPickA"), "immediate elimination state gate")
set_immediate_state = create_node(graph, "set self.RoundState", (3240, 2660))
connect(unreal.BlueprintEditorLibrary.find_output_pin(immediate_state_select, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_immediate_state, "RoundState"), "immediate state write")


match_p1_getter = create_node(graph, "self.MatchP1Score", (3000, 980))
match_p1_add = create_node(graph, "KismetMathLibrary.Add_IntInt", (3200, 980))
connect(value_pin(match_p1_getter, "MatchP1Score"), unreal.BlueprintEditorLibrary.find_input_pin(match_p1_add, "A"), "match P1 old score")
connect(unreal.BlueprintEditorLibrary.find_output_pin(select_p1_score, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(match_p1_add, "B"), "match P1 round score")
match_p1_select = create_node(graph, "KismetMathLibrary.SelectInt", (3400, 980))
connect(unreal.BlueprintEditorLibrary.find_output_pin(match_p1_add, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(match_p1_select, "A"), "match P1 add select")
connect(value_pin(match_p1_getter, "MatchP1Score"), unreal.BlueprintEditorLibrary.find_input_pin(match_p1_select, "B"), "match P1 hold")
connect(unreal.BlueprintEditorLibrary.find_output_pin(commit_pulse, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(match_p1_select, "bPickA"), "match P1 commit gate")
set_match_p1 = create_node(graph, "set self.MatchP1Score", (3600, 980))
connect(unreal.BlueprintEditorLibrary.find_output_pin(match_p1_select, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_match_p1, "MatchP1Score"), "match P1 write")

match_p2_getter = create_node(graph, "self.MatchP2Score", (3000, 1400))
match_p2_add = create_node(graph, "KismetMathLibrary.Add_IntInt", (3200, 1400))
connect(value_pin(match_p2_getter, "MatchP2Score"), unreal.BlueprintEditorLibrary.find_input_pin(match_p2_add, "A"), "match P2 old score")
connect(unreal.BlueprintEditorLibrary.find_output_pin(select_p2_score, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(match_p2_add, "B"), "match P2 round score")
match_p2_select = create_node(graph, "KismetMathLibrary.SelectInt", (3400, 1400))
connect(unreal.BlueprintEditorLibrary.find_output_pin(match_p2_add, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(match_p2_select, "A"), "match P2 add select")
connect(value_pin(match_p2_getter, "MatchP2Score"), unreal.BlueprintEditorLibrary.find_input_pin(match_p2_select, "B"), "match P2 hold")
connect(unreal.BlueprintEditorLibrary.find_output_pin(commit_pulse, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(match_p2_select, "bPickA"), "match P2 commit gate")
set_match_p2 = create_node(graph, "set self.MatchP2Score", (3600, 1400))
connect(unreal.BlueprintEditorLibrary.find_output_pin(match_p2_select, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_match_p2, "MatchP2Score"), "match P2 write")

rounds_getter = create_node(graph, "self.CompletedRounds", (3000, 1640))
round_number_getter = create_node(graph, "self.RoundNumber", (3200, 1640))
rounds_select = create_node(graph, "KismetMathLibrary.SelectInt", (3400, 1640))
connect(value_pin(round_number_getter, "RoundNumber"), unreal.BlueprintEditorLibrary.find_input_pin(rounds_select, "A"), "completed rounds round number")
connect(value_pin(rounds_getter, "CompletedRounds"), unreal.BlueprintEditorLibrary.find_input_pin(rounds_select, "B"), "completed rounds hold")
connect(unreal.BlueprintEditorLibrary.find_output_pin(commit_pulse, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(rounds_select, "bPickA"), "completed rounds gate")
set_rounds = create_node(graph, "set self.CompletedRounds", (3600, 1640))
connect(unreal.BlueprintEditorLibrary.find_output_pin(rounds_select, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_rounds, "CompletedRounds"), "completed rounds write")

committed_select = create_node(graph, "KismetMathLibrary.BooleanOR", (3400, 2160))
connect(value_pin(committed_getter, "RoundCommitted"), unreal.BlueprintEditorLibrary.find_input_pin(committed_select, "A"), "commit latch hold")
connect(unreal.BlueprintEditorLibrary.find_output_pin(commit_pulse, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(committed_select, "B"), "commit latch pulse")
set_committed = create_node(graph, "set self.RoundCommitted", (3600, 2160))
connect(unreal.BlueprintEditorLibrary.find_output_pin(committed_select, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(set_committed, "RoundCommitted"), "commit latch write")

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
    (set_immediate_active, "Tick immediate active feedback"),
    (set_immediate_state, "Tick immediate state feedback"),
    (set_match_p1, "Tick match P1"),
    (set_match_p2, "Tick match P2"),
    (set_rounds, "Tick completed rounds"),
    (set_committed, "Tick commit latch"),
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
set_pin(set_active_time, "RoundTimeRemaining", 15.0)
set_pin(set_active_active, "RoundActive", "true")
set_pin(active_notice, "InString", "ROUND_ACTIVE | sweepers live")
set_pin(active_notice, "Duration", 2.0)
set_pin(round_timer, "Duration", 15.0)
set_pin(set_result_state, "RoundState", "ROUND_OVER_TIMEOUT")
set_pin(set_result_time, "RoundTimeRemaining", 0.0)
set_pin(set_result_active, "RoundActive", "false")
set_pin(set_result_result, "RoundResult", "TIMEOUT")
set_pin(timeout_notice, "InString", "ROUND_OVER_TIMEOUT | next round queued")
set_pin(timeout_notice, "Duration", 4.0)
set_pin(set_result_state, "RoundState", "ROUND_OVER_TIMEOUT")
set_pin(set_result_time, "RoundTimeRemaining", 0.0)
set_pin(set_result_active, "RoundActive", "false")
set_pin(set_result_result, "RoundResult", "TIMEOUT")
set_pin(timeout_notice, "InString", "ROUND_OVER_TIMEOUT | next round queued")
set_pin(timeout_notice, "Duration", 2.0)


def make_round_commit(exec_source, round_number, final_round=False):
    """Commit one timeout result and either start the next round or settle."""
    base = 4200 + round_number * 1200
    committed = create_node(graph, "self.RoundCommitted", (base, 420))
    not_committed = create_node(graph, "KismetMathLibrary.Not_PreBool", (base + 180, 420))
    connect(value_pin(committed, "RoundCommitted"), unreal.BlueprintEditorLibrary.find_input_pin(not_committed, "A"), "timeout commit latch")
    p1_round = create_node(graph, "self.P1Score", (base, 620))
    p1_award = create_node(graph, "KismetMathLibrary.SelectInt", (base + 180, 620))
    set_pin(p1_award, "B", 0)
    connect(value_pin(p1_round, "P1Score"), unreal.BlueprintEditorLibrary.find_input_pin(p1_award, "A"), "timeout P1 award")
    connect(unreal.BlueprintEditorLibrary.find_output_pin(not_committed, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(p1_award, "bPickA"), "timeout P1 award gate")
    p1_total = create_node(graph, "self.MatchP1Score", (base, 820))
    p1_add = create_node(graph, "KismetMathLibrary.Add_IntInt", (base + 180, 820))
    connect(value_pin(p1_total, "MatchP1Score"), unreal.BlueprintEditorLibrary.find_input_pin(p1_add, "A"), "timeout P1 total")
    connect(unreal.BlueprintEditorLibrary.find_output_pin(p1_award, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(p1_add, "B"), "timeout P1 add")
    p1_set = create_node(graph, "set self.MatchP1Score", (base + 400, 820))
    connect(unreal.BlueprintEditorLibrary.find_output_pin(p1_add, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(p1_set, "MatchP1Score"), "timeout P1 write")

    p2_round = create_node(graph, "self.P2Score", (base, 1040))
    p2_award = create_node(graph, "KismetMathLibrary.SelectInt", (base + 180, 1040))
    set_pin(p2_award, "B", 0)
    connect(value_pin(p2_round, "P2Score"), unreal.BlueprintEditorLibrary.find_input_pin(p2_award, "A"), "timeout P2 award")
    connect(unreal.BlueprintEditorLibrary.find_output_pin(not_committed, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(p2_award, "bPickA"), "timeout P2 award gate")
    p2_total = create_node(graph, "self.MatchP2Score", (base, 1240))
    p2_add = create_node(graph, "KismetMathLibrary.Add_IntInt", (base + 180, 1240))
    connect(value_pin(p2_total, "MatchP2Score"), unreal.BlueprintEditorLibrary.find_input_pin(p2_add, "A"), "timeout P2 total")
    connect(unreal.BlueprintEditorLibrary.find_output_pin(p2_award, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(p2_add, "B"), "timeout P2 add")
    p2_set = create_node(graph, "set self.MatchP2Score", (base + 400, 1240))
    connect(unreal.BlueprintEditorLibrary.find_output_pin(p2_add, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(p2_set, "MatchP2Score"), "timeout P2 write")

    # The first commit starts from the PrintString node. Subsequent commits
    # receive the prior chain's Then pin directly.
    try:
        previous = unreal.BlueprintEditorLibrary.find_then_pin(exec_source)
    except TypeError:
        previous = exec_source
    connect(previous, unreal.BlueprintEditorLibrary.find_execute_pin(p1_set), "timeout commit P1 execution")
    connect(unreal.BlueprintEditorLibrary.find_then_pin(p1_set), unreal.BlueprintEditorLibrary.find_execute_pin(p2_set), "timeout commit P2 execution")
    previous = unreal.BlueprintEditorLibrary.find_then_pin(p2_set)

    rounds_set = create_node(graph, "set self.CompletedRounds", (base + 640, 420))
    set_pin(rounds_set, "CompletedRounds", round_number)
    connect(previous, unreal.BlueprintEditorLibrary.find_execute_pin(rounds_set), "timeout completed rounds")
    previous = unreal.BlueprintEditorLibrary.find_then_pin(rounds_set)
    committed_set = create_node(graph, "set self.RoundCommitted", (base + 860, 420))
    set_pin(committed_set, "RoundCommitted", "true")
    connect(previous, unreal.BlueprintEditorLibrary.find_execute_pin(committed_set), "timeout commit latch")
    previous = unreal.BlueprintEditorLibrary.find_then_pin(committed_set)

    if final_round:
        p1_final = create_node(graph, "self.MatchP1Score", (base + 640, 760))
        p2_final = create_node(graph, "self.MatchP2Score", (base + 640, 980))
        equal = create_node(graph, "KismetMathLibrary.EqualEqual_IntInt", (base + 860, 760))
        greater = create_node(graph, "KismetMathLibrary.Greater_IntInt", (base + 860, 980))
        connect(value_pin(p1_final, "MatchP1Score"), unreal.BlueprintEditorLibrary.find_input_pin(equal, "A"), "final score equality P1")
        connect(value_pin(p2_final, "MatchP2Score"), unreal.BlueprintEditorLibrary.find_input_pin(equal, "B"), "final score equality P2")
        connect(value_pin(p1_final, "MatchP1Score"), unreal.BlueprintEditorLibrary.find_input_pin(greater, "A"), "final score greater P1")
        connect(value_pin(p2_final, "MatchP2Score"), unreal.BlueprintEditorLibrary.find_input_pin(greater, "B"), "final score greater P2")
        winner_by_score = create_node(graph, "KismetMathLibrary.SelectString", (base + 1080, 880))
        set_pin(winner_by_score, "A", "P1_RED")
        set_pin(winner_by_score, "B", "P2_BLUE")
        connect(unreal.BlueprintEditorLibrary.find_output_pin(greater, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(winner_by_score, "bPickA"), "final winner score gate")
        final_winner = create_node(graph, "KismetMathLibrary.SelectString", (base + 1300, 880))
        set_pin(final_winner, "A", "DRAW")
        connect(unreal.BlueprintEditorLibrary.find_output_pin(equal, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(final_winner, "bPickA"), "final draw gate")
        connect(unreal.BlueprintEditorLibrary.find_output_pin(winner_by_score, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(final_winner, "B"), "final winner result")
        final_winner_set = create_node(graph, "set self.FinalWinner", (base + 1520, 880))
        connect(unreal.BlueprintEditorLibrary.find_output_pin(final_winner, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(final_winner_set, "FinalWinner"), "final winner write")
        final_state = create_node(graph, "set self.MatchState", (base + 1740, 880))
        set_pin(final_state, "MatchState", "MATCH_COMPLETE")
        final_round_state = create_node(graph, "set self.RoundState", (base + 1960, 880))
        set_pin(final_round_state, "RoundState", "MATCH_COMPLETE")
        final_active = create_node(graph, "set self.RoundActive", (base + 2180, 880))
        set_pin(final_active, "RoundActive", "false")
        final_result = create_node(graph, "set self.RoundResult", (base + 2400, 880))
        set_pin(final_result, "RoundResult", "MATCH_COMPLETE")
        final_notice = create_node(graph, "KismetSystemLibrary.PrintString", (base + 2620, 880))
        set_pin(final_notice, "InString", "MATCH_COMPLETE | cumulative score settled")
        set_pin(final_notice, "Duration", 8.0)
        for node, label in [
            (final_winner_set, "final winner execution"),
            (final_state, "final match state"),
            (final_round_state, "final round state"),
            (final_active, "final inactive"),
            (final_result, "final result"),
            (final_notice, "final notice"),
        ]:
            connect(previous, unreal.BlueprintEditorLibrary.find_execute_pin(node), label)
            previous = unreal.BlueprintEditorLibrary.find_then_pin(node)
        return previous

    state_set = create_node(graph, "set self.MatchState", (base + 640, 1420))
    set_pin(state_set, "MatchState", "MATCH_ACTIVE")
    connect(previous, unreal.BlueprintEditorLibrary.find_execute_pin(state_set), "round state active")
    previous = unreal.BlueprintEditorLibrary.find_then_pin(state_set)
    number_set = create_node(graph, "set self.RoundNumber", (base + 860, 1420))
    set_pin(number_set, "RoundNumber", round_number + 1)
    connect(previous, unreal.BlueprintEditorLibrary.find_execute_pin(number_set), "next round number")
    previous = unreal.BlueprintEditorLibrary.find_then_pin(number_set)
    reset_nodes = []
    for name, value in [
        ("RoundState", "COUNTDOWN"),
        ("RoundTimeRemaining", 3.0),
        ("RoundActive", "false"),
        ("RoundResult", "PENDING"),
        ("P1Eliminated", "false"),
        ("P2Eliminated", "false"),
        ("EliminationWinner", "PENDING"),
        ("EliminationReason", "ROUND_RESET"),
        ("EliminationState", "COUNTDOWN"),
        ("RoundCommitted", "false"),
    ]:
        node = create_node(graph, "set self." + name, (base + 640, 1600 + len(reset_nodes) * 120))
        set_pin(node, name, value)
        reset_nodes.append(node)
        connect(previous, unreal.BlueprintEditorLibrary.find_execute_pin(node), "reset " + name)
        previous = unreal.BlueprintEditorLibrary.find_then_pin(node)
    gm = create_node(graph, "GameplayStatics.GetGameMode", (base + 900, 1780))
    pc0 = create_node(graph, "GameplayStatics.GetPlayerController", (base + 900, 1960))
    pc1 = create_node(graph, "GameplayStatics.GetPlayerController", (base + 900, 2140))
    set_pin(pc0, "PlayerIndex", 0)
    set_pin(pc1, "PlayerIndex", 1)
    rp0 = create_node(graph, "GameMode.RestartPlayer", (base + 1140, 1880))
    rp1 = create_node(graph, "GameMode.RestartPlayer", (base + 1380, 1880))
    connect(unreal.BlueprintEditorLibrary.find_output_pin(gm, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(rp0, "self"), "next round P1 target")
    connect(unreal.BlueprintEditorLibrary.find_output_pin(gm, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(rp1, "self"), "next round P2 target")
    connect(unreal.BlueprintEditorLibrary.find_output_pin(pc0, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(rp0, "NewPlayer"), "next round P1 controller")
    connect(unreal.BlueprintEditorLibrary.find_output_pin(pc1, "ReturnValue"), unreal.BlueprintEditorLibrary.find_input_pin(rp1, "NewPlayer"), "next round P2 controller")
    connect(previous, unreal.BlueprintEditorLibrary.find_execute_pin(rp0), "next round restart P1")
    connect(unreal.BlueprintEditorLibrary.find_then_pin(rp0), unreal.BlueprintEditorLibrary.find_execute_pin(rp1), "next round restart P2")
    previous = unreal.BlueprintEditorLibrary.find_then_pin(rp1)
    next_notice = create_node(graph, "KismetSystemLibrary.PrintString", (base + 1620, 1880))
    set_pin(next_notice, "InString", "ROUND_COUNTDOWN | next round")
    set_pin(next_notice, "Duration", 2.0)
    connect(previous, unreal.BlueprintEditorLibrary.find_execute_pin(next_notice), "next round countdown notice")
    next_delay = create_node(graph, "KismetSystemLibrary.Delay", (base + 1840, 1880))
    set_pin(next_delay, "Duration", 3.0)
    connect(unreal.BlueprintEditorLibrary.find_then_pin(next_notice), unreal.BlueprintEditorLibrary.find_execute_pin(next_delay), "next round countdown delay")
    active_state = create_node(graph, "set self.RoundState", (base + 2060, 1880))
    set_pin(active_state, "RoundState", "ROUND_ACTIVE")
    active_time = create_node(graph, "set self.RoundTimeRemaining", (base + 2280, 1880))
    set_pin(active_time, "RoundTimeRemaining", 15.0)
    active_flag = create_node(graph, "set self.RoundActive", (base + 2500, 1880))
    set_pin(active_flag, "RoundActive", "true")
    active_print = create_node(graph, "KismetSystemLibrary.PrintString", (base + 2720, 1880))
    set_pin(active_print, "InString", "ROUND_ACTIVE | sweepers live")
    active_timer = create_node(graph, "KismetSystemLibrary.Delay", (base + 2940, 1880))
    set_pin(active_timer, "Duration", 15.0)
    result_state = create_node(graph, "set self.RoundState", (base + 3160, 1880))
    set_pin(result_state, "RoundState", "ROUND_OVER_TIMEOUT")
    result_time = create_node(graph, "set self.RoundTimeRemaining", (base + 3380, 1880))
    set_pin(result_time, "RoundTimeRemaining", 0.0)
    result_active = create_node(graph, "set self.RoundActive", (base + 3600, 1880))
    set_pin(result_active, "RoundActive", "false")
    result_value = create_node(graph, "set self.RoundResult", (base + 3820, 1880))
    set_pin(result_value, "RoundResult", "TIMEOUT")
    next_timeout = create_node(graph, "KismetSystemLibrary.PrintString", (base + 4040, 1880))
    set_pin(next_timeout, "InString", "ROUND_OVER_TIMEOUT | committing score")
    for node, label in [(active_state, "next active state"), (active_time, "next active time"), (active_flag, "next active flag"), (active_print, "next active print"), (active_timer, "next active timer"), (result_state, "next result state"), (result_time, "next result time"), (result_active, "next result active"), (result_value, "next result value"), (next_timeout, "next timeout print")]:
        # `previous` is already an execution pin after the RestartPlayer
        # chain. Keep the pin directly, then advance to the next node's Then.
        connect(previous, unreal.BlueprintEditorLibrary.find_execute_pin(node), label)
        previous = unreal.BlueprintEditorLibrary.find_then_pin(node)
    return next_timeout


# The first timer is followed by two same-level rounds.  No OpenLevel call is
# used here, so MatchP1Score and MatchP2Score survive each reset.
round1_tail = make_round_commit(timeout_notice, 1, False)
round2_tail = make_round_commit(round1_tail, 2, False)
make_round_commit(round2_tail, 3, True)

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
