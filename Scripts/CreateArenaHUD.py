import unreal

HUD_PATH = '/Game/MutualNoYield/Blueprints/BP_ArenaHUD'
GAME_MODE_PATH = '/Game/MutualNoYield/Blueprints/BP_DuoGameMode'

def log(msg): unreal.log('[MutualNoYield][HUD] ' + str(msg))
def fail(msg): unreal.log_error('[MutualNoYield][HUD] ' + str(msg)); raise RuntimeError(msg)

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
    ('ROUND 1 / 第 1 回合    READY / 准备    ROUND_OVER / 结算', '40.0', '86.0', '1.0', '(R=1.0,G=0.82,B=0.18,A=1.0)'),
    ('ELAPSED / 已进行', '40.0', '208.0', '0.86', '(R=0.78,G=0.84,B=0.92,A=1.0)'),
    ('SURVIVAL = WIN / 撑到最后获胜', '40.0', '248.0', '0.82', '(R=0.40,G=1.0,B=0.62,A=1.0)'),
    ('MOVE WASD / 左摇杆       JUMP SPACE / A', '40.0', '690.0', '0.82', '(R=0.92,G=0.96,B=1.0,A=1.0)'),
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





