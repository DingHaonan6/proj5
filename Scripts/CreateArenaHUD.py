import unreal

HUD_PATH = '/Game/MutualNoYield/Blueprints/BP_ArenaHUD'
GAME_MODE_PATH = '/Game/MutualNoYield/Blueprints/BP_DuoGameMode'

def log(msg): unreal.log('[MutualNoYield][HUD] ' + str(msg))
def fail(msg): unreal.log_error('[MutualNoYield][HUD] ' + str(msg)); raise RuntimeError(msg)

def value_pin(node, variable_name):
    """Resolve a Blueprint variable getter output across UE5.9 pin names."""
    for pin_name in [variable_name, 'ReturnValue', 'Value']:
        pin = unreal.BlueprintEditorLibrary.find_output_pin(node, pin_name)
        if pin:
            return pin
    return None

def create_hud_node(graph, reference, location):
    node = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, reference, unreal.Vector2D(*location)
    )
    if not node:
        fail('could not create HUD node ' + reference)
    return node

def create_hud_node_any(graph, references, location):
    for reference in references:
        node = unreal.BlueprintEditorLibrary.create_node_from_reference(
            graph, reference, unreal.Vector2D(*location)
        )
        if node:
            return node
    fail('could not create any HUD node ' + ', '.join(references))

tools = unreal.AssetToolsHelpers.get_asset_tools()
old = unreal.load_asset(HUD_PATH)
if old:
    unreal.EditorAssetLibrary.delete_asset(HUD_PATH)
    log('removed stale HUD blueprint')
factory = unreal.BlueprintFactory()
factory.set_editor_property('parent_class', unreal.HUD)
hud_bp = tools.create_asset('BP_ArenaHUD', '/Game/MutualNoYield/Blueprints', unreal.Blueprint, factory)
if not hud_bp: fail('could not create HUD blueprint')
graph = unreal.BlueprintEditorLibrary.find_event_graph(hud_bp)
if not graph: fail('could not find HUD event graph')
event_node = unreal.BlueprintEditorLibrary.create_entry_point(graph, 'entry self.ReceiveDrawHUD', unreal.Vector2D(0, 0))
if not event_node: fail('could not create HUD event')

# AHUD.DrawText uses the HUD's active canvas internally. Chain a few static
# status rows so the UE slice has an immediately readable two-player HUD even
# before round variables are wired into the GameMode.
draw_specs = [
    ('MUTUAL NO YIELD / 互不相让', '40.0', '32.0', '1.45', '(R=1.0,G=1.0,B=1.0,A=1.0)'),
    # Keep the header neutral. Runtime rows below own the live result state,
    # so showing READY and ROUND_OVER at the same time was misleading during
    # a running round.
    ('ROUND 1 / 第 1 回合', '40.0', '86.0', '1.0', '(R=1.0,G=0.82,B=0.18,A=1.0)'),
    ('MATCH 3 ROUNDS / 跨回合累计', '40.0', '188.0', '0.76', '(R=0.52,G=0.78,B=1.0,A=1.0)'),
    ('ELAPSED / 已进行', '40.0', '208.0', '0.86', '(R=0.78,G=0.84,B=0.92,A=1.0)'),
    ('SURVIVAL = WIN / 撑到最后获胜', '40.0', '248.0', '0.82', '(R=0.40,G=1.0,B=0.62,A=1.0)'),
    ('P1  WASD 移动    SPACE 跳跃    LEFT SHIFT 蹲下', '40.0', '612.0', '0.78', '(R=0.92,G=0.96,B=1.0,A=1.0)'),
    ('P2  ARROW KEYS 移动    ENTER 跳跃    RIGHT SHIFT 蹲下', '40.0', '646.0', '0.78', '(R=1.0,G=0.86,B=0.40,A=1.0)'),
]
previous_exec = unreal.BlueprintEditorLibrary.find_then_pin(event_node)
for index, spec in enumerate(draw_specs):
    text, screen_x, screen_y, scale, color = spec
    draw_node = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, 'HUD.DrawText', unreal.Vector2D(420, index * 180)
    )
    if not draw_node: fail('could not create HUD DrawText node ' + str(index))
    draw_exec = unreal.BlueprintEditorLibrary.find_execute_pin(draw_node)
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(previous_exec, draw_exec):
        fail('could not connect HUD DrawText exec ' + str(index))
    values = {
        'Text': text,
        'TextColor': color,
        'ScreenX': screen_x,
        'ScreenY': screen_y,
        'Scale': scale,
        'bScalePosition': 'false',
    }
    for pin_name, value in values.items():
        pin = unreal.BlueprintEditorLibrary.find_input_pin(draw_node, pin_name)
        if pin:
            try: unreal.BlueprintGraphPinLibrary.set_pin_value(pin, value)
            except Exception as error: log('pin ' + pin_name + ' set failed: ' + str(error))
    font_pin = unreal.BlueprintEditorLibrary.find_input_pin(draw_node, 'Font')
    if font_pin:
        try: unreal.BlueprintGraphPinLibrary.set_pin_value(font_pin, '/Engine/EngineFonts/Roboto.Roboto')
        except Exception as error: log('font set failed: ' + str(error))
    previous_exec = unreal.BlueprintEditorLibrary.find_then_pin(draw_node)

# Public presentation fields make the settlement contract inspectable by HUD,
# controller, and future director binding code without rebuilding the asset.
for name, type_name in [
    ('RoundResult', 'String'),
    ('Winner', 'String'),
    ('P1Score', 'Int'),
    ('P2Score', 'Int'),
    ('Eliminated', 'String'),
    ('MatchP1Score', 'Int'),
    ('MatchP2Score', 'Int'),
    ('CompletedRounds', 'Int'),
    ('FinalWinner', 'String'),
    ('MatchState', 'String'),
    ('RoundCommitted', 'Bool'),
    ('MatchCompleteLatch', 'Bool'),
]:
    try:
        unreal.BlueprintEditorLibrary.add_member_variable(
            hud_bp, name, unreal.BlueprintEditorLibrary.get_basic_type_by_name(type_name)
        )
    except Exception as error:
        log('HUD presentation variable ' + name + ' already exists or could not be added: ' + str(error))


def create_fall_signal(player_index, x):
    """Read one player pawn Z and return a boolean for the safe-height breach."""
    character = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, 'GameplayStatics.GetPlayerCharacter', unreal.Vector2D(x, 900)
    )
    location = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, 'Actor.K2_GetActorLocation', unreal.Vector2D(x + 180, 900)
    )
    break_vector = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, 'KismetMathLibrary.BreakVector', unreal.Vector2D(x + 360, 900)
    )
    compare = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, 'KismetMathLibrary.Less_IntInt', unreal.Vector2D(x + 560, 900)
    )
    if not character or not location or not break_vector or not compare:
        fail('could not create fall signal for player ' + str(player_index))
    valid = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, 'KismetSystemLibrary.IsValid', unreal.Vector2D(x + 120, 680)
    )
    not_valid = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, 'KismetMathLibrary.Not_PreBool', unreal.Vector2D(x + 760, 680)
    )
    drop_signal = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, 'KismetMathLibrary.BooleanOR', unreal.Vector2D(x + 940, 680)
    )
    if not valid or not not_valid or not drop_signal:
        fail('could not create validity fall signal for player ' + str(player_index))
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(
        unreal.BlueprintEditorLibrary.find_output_pin(character, 'ReturnValue'),
        unreal.BlueprintEditorLibrary.find_input_pin(valid, 'Object'),
    ):
        fail('could not connect validity for player ' + str(player_index))
    player_pin = unreal.BlueprintEditorLibrary.find_input_pin(character, 'PlayerIndex')
    if player_pin:
        unreal.BlueprintGraphPinLibrary.set_pin_value(player_pin, str(player_index))
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(
        unreal.BlueprintEditorLibrary.find_output_pin(character, 'ReturnValue'),
        unreal.BlueprintEditorLibrary.find_input_pin(location, 'self'),
    ):
        fail('could not connect player location for player ' + str(player_index))
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(
        unreal.BlueprintEditorLibrary.find_output_pin(location, 'ReturnValue'),
        unreal.BlueprintEditorLibrary.find_input_pin(break_vector, 'InVec'),
    ):
        fail('could not break player location for player ' + str(player_index))
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(
        unreal.BlueprintEditorLibrary.find_output_pin(break_vector, 'Z'),
        unreal.BlueprintEditorLibrary.find_input_pin(compare, 'A'),
    ):
        fail('could not connect fall height for player ' + str(player_index))
    threshold = unreal.BlueprintEditorLibrary.find_input_pin(compare, 'B')
    if threshold:
        unreal.BlueprintGraphPinLibrary.set_pin_value(threshold, '-500')
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(
        unreal.BlueprintEditorLibrary.find_output_pin(valid, 'ReturnValue'),
        unreal.BlueprintEditorLibrary.find_input_pin(not_valid, 'A'),
    ):
        fail('could not invert validity for player ' + str(player_index))
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(
        unreal.BlueprintEditorLibrary.find_output_pin(compare, 'ReturnValue'),
        unreal.BlueprintEditorLibrary.find_input_pin(drop_signal, 'A'),
    ):
        fail('could not connect height drop signal for player ' + str(player_index))
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(
        unreal.BlueprintEditorLibrary.find_output_pin(not_valid, 'ReturnValue'),
        unreal.BlueprintEditorLibrary.find_input_pin(drop_signal, 'B'),
    ):
        fail('could not connect invalid drop signal for player ' + str(player_index))
    return drop_signal


def create_live_score(fall_node, label, position, color):
    select = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, 'KismetMathLibrary.SelectInt', unreal.Vector2D(position[0], position[1] - 260)
    )
    converter = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, 'KismetStringLibrary.Conv_IntToString', unreal.Vector2D(position[0] + 180, position[1] - 260)
    )
    concat = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, 'KismetStringLibrary.Concat_StrStr', unreal.Vector2D(position[0] + 360, position[1] - 260)
    )
    draw = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, 'HUD.DrawText', unreal.Vector2D(position[0], position[1])
    )
    if not select or not converter or not concat or not draw:
        fail('could not create live score row for ' + label)
    for pin_name, value in [('A', '0'), ('B', '1')]:
        pin = unreal.BlueprintEditorLibrary.find_input_pin(select, pin_name)
        if pin:
            unreal.BlueprintGraphPinLibrary.set_pin_value(pin, value)
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(
        unreal.BlueprintEditorLibrary.find_output_pin(fall_node, 'ReturnValue'),
        unreal.BlueprintEditorLibrary.find_input_pin(select, 'bPickA'),
    ):
        fail('could not connect live score state for ' + label)
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(
        unreal.BlueprintEditorLibrary.find_output_pin(select, 'ReturnValue'),
        unreal.BlueprintEditorLibrary.find_input_pin(converter, 'InInt'),
    ):
        fail('could not convert live score for ' + label)
    prefix = unreal.BlueprintEditorLibrary.find_input_pin(concat, 'A')
    if prefix:
        unreal.BlueprintGraphPinLibrary.set_pin_value(prefix, label + '  SCORE / 得分 ')
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(
        unreal.BlueprintEditorLibrary.find_output_pin(converter, 'ReturnValue'),
        unreal.BlueprintEditorLibrary.find_input_pin(concat, 'B'),
    ):
        fail('could not concatenate live score for ' + label)
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(
        previous_exec, unreal.BlueprintEditorLibrary.find_execute_pin(draw)
    ):
        fail('could not connect live score execution for ' + label)
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(
        unreal.BlueprintEditorLibrary.find_output_pin(concat, 'ReturnValue'),
        unreal.BlueprintEditorLibrary.find_input_pin(draw, 'Text'),
    ):
        fail('could not connect live score text for ' + label)
    for pin_name, value in {
        'TextColor': color,
        'ScreenX': '40.0',
        'ScreenY': str(position[1]),
        'Scale': '1.0',
        'bScalePosition': 'false',
    }.items():
        pin = unreal.BlueprintEditorLibrary.find_input_pin(draw, pin_name)
        if pin:
            unreal.BlueprintGraphPinLibrary.set_pin_value(pin, value)
    return unreal.BlueprintEditorLibrary.find_then_pin(draw)


p1_fall = create_fall_signal(0, 3600)
p2_fall = create_fall_signal(1, 4400)
previous_exec = create_live_score(p1_fall, 'P1 RED / 红色', (40, 124), '(R=1.0,G=0.25,B=0.24,A=1.0)')
previous_exec = create_live_score(p2_fall, 'P2 BLUE / 蓝色', (40, 160), '(R=0.28,G=0.68,B=1.0,A=1.0)')

# Nested SelectString rows keep the HUD branch-free while still showing a live
# result as either player crosses the safe height during a fall.
p2_result = unreal.BlueprintEditorLibrary.create_node_from_reference(
    graph, 'KismetMathLibrary.SelectString', unreal.Vector2D(4700, 900)
)
p1_result = unreal.BlueprintEditorLibrary.create_node_from_reference(
    graph, 'KismetMathLibrary.SelectString', unreal.Vector2D(4900, 900)
)
result_concat = unreal.BlueprintEditorLibrary.create_node_from_reference(
    graph, 'KismetStringLibrary.Concat_StrStr', unreal.Vector2D(5100, 900)
)
result_draw = unreal.BlueprintEditorLibrary.create_node_from_reference(
    graph, 'HUD.DrawText', unreal.Vector2D(40, 320)
)
if not p2_result or not p1_result or not result_concat or not result_draw:
    fail('could not create live result rows')
for node, a_value, b_value in [
    (p2_result, 'P1 WIN / P2 OUT', 'ROUND ACTIVE / 进行中'),
    (p1_result, 'P2 WIN / P1 OUT', None),
]:
    for pin_name, value in [('A', a_value)]:
        pin = unreal.BlueprintEditorLibrary.find_input_pin(node, pin_name)
        if pin:
            unreal.BlueprintGraphPinLibrary.set_pin_value(pin, value)
    if b_value is not None:
        pin = unreal.BlueprintEditorLibrary.find_input_pin(node, 'B')
        if pin:
            unreal.BlueprintGraphPinLibrary.set_pin_value(pin, b_value)
if not unreal.BlueprintGraphPinLibrary.try_create_connection(
    unreal.BlueprintEditorLibrary.find_output_pin(p2_fall, 'ReturnValue'),
    unreal.BlueprintEditorLibrary.find_input_pin(p2_result, 'bPickA'),
):
    fail('could not connect P2 result selector')
if not unreal.BlueprintGraphPinLibrary.try_create_connection(
    unreal.BlueprintEditorLibrary.find_output_pin(p2_result, 'ReturnValue'),
    unreal.BlueprintEditorLibrary.find_input_pin(p1_result, 'B'),
):
    fail('could not connect nested result selector')
if not unreal.BlueprintGraphPinLibrary.try_create_connection(
    unreal.BlueprintEditorLibrary.find_output_pin(p1_fall, 'ReturnValue'),
    unreal.BlueprintEditorLibrary.find_input_pin(p1_result, 'bPickA'),
):
    fail('could not connect P1 result selector')
prefix = unreal.BlueprintEditorLibrary.find_input_pin(result_concat, 'A')
if prefix:
    unreal.BlueprintGraphPinLibrary.set_pin_value(prefix, 'RESULT / 结算 ')
if not unreal.BlueprintGraphPinLibrary.try_create_connection(
    unreal.BlueprintEditorLibrary.find_output_pin(p1_result, 'ReturnValue'),
    unreal.BlueprintEditorLibrary.find_input_pin(result_concat, 'B'),
):
    fail('could not connect result text')
if not unreal.BlueprintGraphPinLibrary.try_create_connection(
    previous_exec, unreal.BlueprintEditorLibrary.find_execute_pin(result_draw)
):
    fail('could not connect result draw execution')
if not unreal.BlueprintGraphPinLibrary.try_create_connection(
    unreal.BlueprintEditorLibrary.find_output_pin(result_concat, 'ReturnValue'),
    unreal.BlueprintEditorLibrary.find_input_pin(result_draw, 'Text'),
):
    fail('could not connect result draw text')
for pin_name, value in {
    'TextColor': '(R=1.0,G=0.58,B=0.25,A=1.0)',
    'ScreenX': '40.0',
    'ScreenY': '320.0',
    'Scale': '0.86',
    'bScalePosition': 'false',
}.items():
    pin = unreal.BlueprintEditorLibrary.find_input_pin(result_draw, pin_name)
    if pin:
        unreal.BlueprintGraphPinLibrary.set_pin_value(pin, value)

# Keep one live value on screen so the HUD can be verified in a running match.
# GetTimeSeconds is exposed by GameplayStatics in this UE build and its return
# value is converted through the double overload available in Blueprint.
time_label = unreal.BlueprintEditorLibrary.create_node_from_reference(
    graph, 'HUD.DrawText', unreal.Vector2D(1500, 0)
)
time_getter = unreal.BlueprintEditorLibrary.create_node_from_reference(
    graph, 'GameplayStatics.GetTimeSeconds', unreal.Vector2D(1500, 180)
)
time_to_text = unreal.BlueprintEditorLibrary.create_node_from_reference(
    graph, 'KismetStringLibrary.Conv_DoubleToString', unreal.Vector2D(1720, 180)
)
if not time_label or not time_getter or not time_to_text:
    fail('could not create live HUD timer nodes')
if not unreal.BlueprintGraphPinLibrary.try_create_connection(
    previous_exec, unreal.BlueprintEditorLibrary.find_execute_pin(time_label)
):
    fail('could not connect live HUD timer exec')
time_out = unreal.BlueprintEditorLibrary.find_output_pin(time_getter, 'ReturnValue')
time_in = unreal.BlueprintEditorLibrary.find_input_pin(time_to_text, 'InDouble')
text_out = unreal.BlueprintEditorLibrary.find_output_pin(time_to_text, 'ReturnValue')
text_in = unreal.BlueprintEditorLibrary.find_input_pin(time_label, 'Text')
if not time_out or not time_in or not text_out or not text_in:
    fail('could not resolve live HUD timer pins')
if not unreal.BlueprintGraphPinLibrary.try_create_connection(time_out, time_in):
    fail('could not connect live HUD timer conversion')
if not unreal.BlueprintGraphPinLibrary.try_create_connection(text_out, text_in):
    fail('could not connect live HUD timer text')
for pin_name, value in {
    'TextColor': '(R=1.0,G=0.9,B=0.35,A=1.0)',
    'ScreenX': '250.0',
    'ScreenY': '208.0',
    'Scale': '1.0',
    'bScalePosition': 'false',
}.items():
    pin = unreal.BlueprintEditorLibrary.find_input_pin(time_label, pin_name)
    if pin:
        unreal.BlueprintGraphPinLibrary.set_pin_value(pin, value)

# Keep the cumulative scoreboard inside the single ReceiveDrawHUD chain. UE5.9
# rejects a second ReceiveDrawHUD entry. The timeout pulse mirrors the Director's
# fixed three-second countdown and fifteen-second round window, so the HUD stays
# aligned when both players survive a timeout as well as when one falls.
previous_exec = unreal.BlueprintEditorLibrary.find_then_pin(time_label)
elapsed_source = unreal.BlueprintEditorLibrary.find_output_pin(time_getter, 'ReturnValue')
if not elapsed_source:
    fail('could not resolve HUD time value')

def set_default(node, pin_name, value):
    pin = unreal.BlueprintEditorLibrary.find_input_pin(node, pin_name)
    if pin:
        try:
            unreal.BlueprintGraphPinLibrary.set_pin_value(pin, str(value))
        except Exception as error:
            log('default ' + pin_name + ' set failed: ' + str(error))
    return pin

def compare_time(reference, threshold, x, y):
    node = create_hud_node(graph, reference, (x, y))
    unreal.BlueprintGraphPinLibrary.try_create_connection(elapsed_source, unreal.BlueprintEditorLibrary.find_input_pin(node, 'A'))
    set_default(node, 'B', threshold)
    return node

def bool_and(left, right, x, y):
    node = create_hud_node(graph, 'KismetMathLibrary.BooleanAND', (x, y))
    unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(left, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(node, 'A'))
    unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(right, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(node, 'B'))
    return node

def bool_or(left, right, x, y):
    node = create_hud_node(graph, 'KismetMathLibrary.BooleanOR', (x, y))
    unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(left, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(node, 'A'))
    unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(right, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(node, 'B'))
    return node

# Active windows are [3,18), [21,36), and [39,54). They prevent an invalid
# pawn during startup or respawn from being interpreted as an elimination.
active_1 = bool_and(compare_time('KismetMathLibrary.Greater_DoubleDouble', 2.0, 5600, 1580), compare_time('KismetMathLibrary.Less_DoubleDouble', 18.0, 5780, 1580), 5960, 1580)
active_2 = bool_and(compare_time('KismetMathLibrary.Greater_DoubleDouble', 20.0, 5600, 1660), compare_time('KismetMathLibrary.Less_DoubleDouble', 36.0, 5780, 1660), 5960, 1660)
active_3 = bool_and(compare_time('KismetMathLibrary.Greater_DoubleDouble', 38.0, 5600, 1740), compare_time('KismetMathLibrary.Less_DoubleDouble', 54.0, 5780, 1740), 5960, 1740)
active_window = bool_or(bool_or(active_1, active_2, 6140, 1580), active_3, 6320, 1580)

round_over = create_hud_node(graph, 'KismetMathLibrary.BooleanOR', (6500, 1400))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(p1_fall, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(round_over, 'A'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(p2_fall, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(round_over, 'B'))
committed_getter = create_hud_node(graph, 'self.RoundCommitted', (6500, 1580))
not_committed = create_hud_node(graph, 'KismetMathLibrary.Not_PreBool', (6680, 1580))
unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(committed_getter, 'RoundCommitted'), unreal.BlueprintEditorLibrary.find_input_pin(not_committed, 'A'))
fall_active = bool_and(round_over, active_window, 6860, 1400)
fall_pulse = bool_and(fall_active, not_committed, 7040, 1400)

# Timeout pulses use the same absolute schedule as the Director. CompletedRounds
# makes each threshold fire once, and the latch prevents duplicate HUD awards.
def rounds_equal(value, x, y):
    node = create_hud_node(graph, 'KismetMathLibrary.EqualEqual_IntInt', (x, y))
    getter = create_hud_node(graph, 'self.CompletedRounds', (x - 180, y))
    unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(getter, 'CompletedRounds'), unreal.BlueprintEditorLibrary.find_input_pin(node, 'A'))
    set_default(node, 'B', value)
    return node

due_1 = bool_and(compare_time('KismetMathLibrary.Greater_DoubleDouble', 18.0, 6500, 1900), rounds_equal(0, 6680, 1900), 6860, 1900)
due_2 = bool_and(compare_time('KismetMathLibrary.Greater_DoubleDouble', 36.0, 6500, 1980), rounds_equal(1, 6680, 1980), 6860, 1980)
due_3 = bool_and(compare_time('KismetMathLibrary.Greater_DoubleDouble', 54.0, 6500, 2060), rounds_equal(2, 6680, 2060), 6860, 2060)
timeout_due = bool_or(bool_or(due_1, due_2, 7040, 1900), due_3, 7220, 1900)
timeout_pulse = bool_and(timeout_due, not_committed, 7400, 1900)
commit_pulse = bool_or(fall_pulse, timeout_pulse, 7580, 1580)

def make_survival_award(fall_signal, y):
    award = create_hud_node(graph, 'KismetMathLibrary.SelectInt', (6500, y))
    set_default(award, 'A', 0)
    set_default(award, 'B', 1)
    unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(fall_signal, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(award, 'bPickA'))
    return award

def add_hud_total(variable_name, round_signal, y):
    old = create_hud_node(graph, 'self.' + variable_name, (7800, y))
    add = create_hud_node(graph, 'KismetMathLibrary.Add_IntInt', (7980, y))
    choose = create_hud_node(graph, 'KismetMathLibrary.SelectInt', (8160, y))
    write = create_hud_node(graph, 'set self.' + variable_name, (8340, y))
    unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(old, variable_name), unreal.BlueprintEditorLibrary.find_input_pin(add, 'A'))
    unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(round_signal, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(add, 'B'))
    unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(add, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(choose, 'A'))
    unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(old, variable_name), unreal.BlueprintEditorLibrary.find_input_pin(choose, 'B'))
    unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(commit_pulse, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(choose, 'bPickA'))
    unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(choose, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(write, variable_name))
    return write

p1_award = make_survival_award(p1_fall, 2220)
p2_award = make_survival_award(p2_fall, 2300)
p1_match_write = add_hud_total('MatchP1Score', p1_award, 360)
p2_match_write = add_hud_total('MatchP2Score', p2_award, 396)
rounds_old = create_hud_node(graph, 'self.CompletedRounds', (7800, 432))
after_round_1 = compare_time('KismetMathLibrary.Greater_DoubleDouble', 18.0, 7800, 520)
after_round_2 = compare_time('KismetMathLibrary.Greater_DoubleDouble', 36.0, 7980, 520)
candidate_23 = create_hud_node(graph, 'KismetMathLibrary.SelectInt', (8160, 520))
set_default(candidate_23, 'A', 3)
set_default(candidate_23, 'B', 2)
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(after_round_2, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(candidate_23, 'bPickA'))
candidate_round = create_hud_node(graph, 'KismetMathLibrary.SelectInt', (8340, 520))
set_default(candidate_round, 'B', 1)
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(candidate_23, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(candidate_round, 'A'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(after_round_1, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(candidate_round, 'bPickA'))
rounds_choose = create_hud_node(graph, 'KismetMathLibrary.SelectInt', (8520, 432))
rounds_write = create_hud_node(graph, 'set self.CompletedRounds', (8700, 432))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(candidate_round, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(rounds_choose, 'A'))
unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(rounds_old, 'CompletedRounds'), unreal.BlueprintEditorLibrary.find_input_pin(rounds_choose, 'B'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(commit_pulse, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(rounds_choose, 'bPickA'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(rounds_choose, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(rounds_write, 'CompletedRounds'))

not_p1_fall = create_hud_node(graph, 'KismetMathLibrary.Not_PreBool', (8500, 520))
not_p2_fall = create_hud_node(graph, 'KismetMathLibrary.Not_PreBool', (8500, 620))
both_alive = create_hud_node(graph, 'KismetMathLibrary.BooleanAND', (8680, 580))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(p1_fall, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(not_p1_fall, 'A'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(p2_fall, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(not_p2_fall, 'A'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(not_p1_fall, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(both_alive, 'A'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(not_p2_fall, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(both_alive, 'B'))
not_both_alive = create_hud_node(graph, 'KismetMathLibrary.Not_PreBool', (8860, 620))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(both_alive, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(not_both_alive, 'A'))
latch_active = create_hud_node(graph, 'KismetMathLibrary.BooleanAND', (9040, 580))
unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(committed_getter, 'RoundCommitted'), unreal.BlueprintEditorLibrary.find_input_pin(latch_active, 'A'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(not_both_alive, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(latch_active, 'B'))
latch_or = create_hud_node(graph, 'KismetMathLibrary.BooleanOR', (9220, 520))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(latch_active, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(latch_or, 'A'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(commit_pulse, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(latch_or, 'B'))
latch_write = create_hud_node(graph, 'set self.RoundCommitted', (9040, 520))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(latch_or, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(latch_write, 'RoundCommitted'))

# Keep the final state visible after the last round has committed. This avoids
# relying on a numeric equality pin whose default value is not serializable in
# UE5.9's Python Blueprint API.
final_window = bool_and(compare_time('KismetMathLibrary.Greater_DoubleDouble', 38.0, 9220, 1400), compare_time('KismetMathLibrary.Less_DoubleDouble', 54.0, 9400, 1400), 9580, 1400)
final_timeout = compare_time('KismetMathLibrary.Greater_DoubleDouble', 54.0, 9220, 1580)
final_window_or_timeout = bool_or(final_window, final_timeout, 9760, 1400)
final_commit = bool_and(commit_pulse, final_window_or_timeout, 9940, 1400)
complete_old = create_hud_node(graph, 'self.MatchCompleteLatch', (10120, 1400))
complete_or = create_hud_node(graph, 'KismetMathLibrary.BooleanOR', (10300, 1400))
unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(complete_old, 'MatchCompleteLatch'), unreal.BlueprintEditorLibrary.find_input_pin(complete_or, 'A'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(final_commit, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(complete_or, 'B'))
complete_write = create_hud_node(graph, 'set self.MatchCompleteLatch', (10480, 1400))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(complete_or, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(complete_write, 'MatchCompleteLatch'))

def draw_hud_value(getter_reference, variable_name, label, y, color, value_type):
    getter = create_hud_node(graph, getter_reference, (7200, y))
    if value_type == 'Int':
        converter = create_hud_node(graph, 'KismetStringLibrary.Conv_IntToString', (7380, y))
        unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(getter, variable_name), unreal.BlueprintEditorLibrary.find_input_pin(converter, 'InInt'))
        source = converter
    else:
        source = getter
    concat = create_hud_node(graph, 'KismetStringLibrary.Concat_StrStr', (7560, y))
    unreal.BlueprintGraphPinLibrary.set_pin_value(unreal.BlueprintEditorLibrary.find_input_pin(concat, 'A'), label)
    unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(source, 'ReturnValue' if value_type == 'Int' else variable_name), unreal.BlueprintEditorLibrary.find_input_pin(concat, 'B'))
    draw = create_hud_node(graph, 'HUD.DrawText', (7740, y))
    unreal.BlueprintGraphPinLibrary.try_create_connection(previous_exec, unreal.BlueprintEditorLibrary.find_execute_pin(draw))
    unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(concat, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(draw, 'Text'))
    for pin_name, value in {'TextColor': color, 'ScreenX': '40.0', 'ScreenY': str(y), 'Scale': '0.82', 'bScalePosition': 'false'}.items():
        pin = unreal.BlueprintEditorLibrary.find_input_pin(draw, pin_name)
        if pin:
            unreal.BlueprintGraphPinLibrary.set_pin_value(pin, value)
    return unreal.BlueprintEditorLibrary.find_then_pin(draw)

for node, label in [(p1_match_write, 'match P1'), (p2_match_write, 'match P2'), (rounds_write, 'match rounds'), (latch_write, 'match latch'), (complete_write, 'match complete latch')]:
    unreal.BlueprintGraphPinLibrary.try_create_connection(previous_exec, unreal.BlueprintEditorLibrary.find_execute_pin(node))
    previous_exec = unreal.BlueprintEditorLibrary.find_then_pin(node)
final_p1 = create_hud_node(graph, 'self.MatchP1Score', (9400, 720))
final_p2 = create_hud_node(graph, 'self.MatchP2Score', (9400, 820))
final_equal = create_hud_node(graph, 'KismetMathLibrary.EqualEqual_IntInt', (9580, 720))
final_greater = create_hud_node(graph, 'KismetMathLibrary.Greater_IntInt', (9580, 820))
unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(final_p1, 'MatchP1Score'), unreal.BlueprintEditorLibrary.find_input_pin(final_equal, 'A'))
unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(final_p2, 'MatchP2Score'), unreal.BlueprintEditorLibrary.find_input_pin(final_equal, 'B'))
unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(final_p1, 'MatchP1Score'), unreal.BlueprintEditorLibrary.find_input_pin(final_greater, 'A'))
unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(final_p2, 'MatchP2Score'), unreal.BlueprintEditorLibrary.find_input_pin(final_greater, 'B'))
winner_by_score = create_hud_node(graph, 'KismetMathLibrary.SelectString', (9760, 760))
set_default(winner_by_score, 'A', 'P1_RED')
set_default(winner_by_score, 'B', 'P2_BLUE')
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(final_greater, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(winner_by_score, 'bPickA'))
winner_select = create_hud_node(graph, 'KismetMathLibrary.SelectString', (9940, 760))
set_default(winner_select, 'A', 'DRAW')
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(final_equal, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(winner_select, 'bPickA'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(winner_by_score, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(winner_select, 'B'))
complete_getter = create_hud_node(graph, 'self.MatchCompleteLatch', (9400, 980))
not_completed = create_hud_node(graph, 'KismetMathLibrary.Not_PreBool', (9580, 980))
unreal.BlueprintGraphPinLibrary.try_create_connection(value_pin(complete_getter, 'MatchCompleteLatch'), unreal.BlueprintEditorLibrary.find_input_pin(not_completed, 'A'))
final_display = create_hud_node(graph, 'KismetMathLibrary.SelectString', (9940, 980))
set_default(final_display, 'A', 'PENDING')
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(not_completed, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(final_display, 'bPickA'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(winner_select, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(final_display, 'B'))
state_display = create_hud_node(graph, 'KismetMathLibrary.SelectString', (10120, 980))
set_default(state_display, 'A', 'MATCH_ACTIVE')
set_default(state_display, 'B', 'MATCH_COMPLETE')
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(not_completed, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(state_display, 'bPickA'))
final_winner_write = create_hud_node(graph, 'set self.FinalWinner', (10120, 760))
match_state_write = create_hud_node(graph, 'set self.MatchState', (10300, 760))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(final_display, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(final_winner_write, 'FinalWinner'))
unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(state_display, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(match_state_write, 'MatchState'))
unreal.BlueprintGraphPinLibrary.try_create_connection(previous_exec, unreal.BlueprintEditorLibrary.find_execute_pin(final_winner_write))
previous_exec = unreal.BlueprintEditorLibrary.find_then_pin(final_winner_write)
unreal.BlueprintGraphPinLibrary.try_create_connection(previous_exec, unreal.BlueprintEditorLibrary.find_execute_pin(match_state_write))
previous_exec = unreal.BlueprintEditorLibrary.find_then_pin(match_state_write)
previous_exec = draw_hud_value('self.MatchP1Score', 'MatchP1Score', 'MATCH P1 / 总比分 ', 360, '(R=1.0,G=0.35,B=0.30,A=1.0)', 'Int')
previous_exec = draw_hud_value('self.MatchP2Score', 'MatchP2Score', 'MATCH P2 / 总比分 ', 396, '(R=0.35,G=0.72,B=1.0,A=1.0)', 'Int')
previous_exec = draw_hud_value('self.CompletedRounds', 'CompletedRounds', 'ROUNDS / 已完成 ', 432, '(R=1.0,G=0.84,B=0.25,A=1.0)', 'Int')

def draw_hud_string(source_pin, label, y, color):
    concat = create_hud_node(graph, 'KismetStringLibrary.Concat_StrStr', (10500, y))
    set_default(concat, 'A', label)
    unreal.BlueprintGraphPinLibrary.try_create_connection(source_pin, unreal.BlueprintEditorLibrary.find_input_pin(concat, 'B'))
    draw = create_hud_node(graph, 'HUD.DrawText', (10680, y))
    unreal.BlueprintGraphPinLibrary.try_create_connection(previous_exec, unreal.BlueprintEditorLibrary.find_execute_pin(draw))
    unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(concat, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_input_pin(draw, 'Text'))
    for pin_name, value in {'TextColor': color, 'ScreenX': '40.0', 'ScreenY': str(y), 'Scale': '0.82', 'bScalePosition': 'false'}.items():
        set_default(draw, pin_name, value)
    return unreal.BlueprintEditorLibrary.find_then_pin(draw)

previous_exec = draw_hud_string(unreal.BlueprintEditorLibrary.find_output_pin(final_display, 'ReturnValue'), 'FINAL / 最终 ', 468, '(R=1.0,G=0.65,B=0.25,A=1.0)')
draw_hud_string(unreal.BlueprintEditorLibrary.find_output_pin(state_display, 'ReturnValue'), 'STATE / 状态 ', 504, '(R=0.45,G=1.0,B=0.65,A=1.0)')

unreal.BlueprintEditorLibrary.compile_blueprint(hud_bp)
unreal.EditorAssetLibrary.save_loaded_asset(hud_bp)

# Attach it to the custom duo GameMode used by Lvl_Ring3D.
game_mode_bp = unreal.load_asset(GAME_MODE_PATH)
if not game_mode_bp: fail('Duo GameMode missing')
game_mode_class = unreal.BlueprintEditorLibrary.generated_class(game_mode_bp)
hud_class = unreal.BlueprintEditorLibrary.generated_class(hud_bp)
cdo = game_mode_class.get_default_object() if game_mode_class else None
if not cdo or not hud_class: fail('could not resolve Duo GameMode CDO or HUD class')
attached = False
for property_name in ['hud_class', 'HUDClass']:
    try:
        cdo.set_editor_property(property_name, hud_class)
        log('Duo GameMode HUD class attached via ' + property_name)
        attached = True
        break
    except Exception as error: log('GameMode property ' + property_name + ' unavailable: ' + str(error))
if not attached: fail('could not attach HUD class to Duo GameMode')
unreal.EditorAssetLibrary.save_loaded_asset(game_mode_bp)
log('HUD installed')
