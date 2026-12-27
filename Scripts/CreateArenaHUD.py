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
    ('P1  RED / 红色    SCORE 0 / 得分 0', '40.0', '124.0', '1.0', '(R=1.0,G=0.25,B=0.24,A=1.0)'),
    ('P2  BLUE / 蓝色    SCORE 0 / 得分 0', '40.0', '160.0', '1.0', '(R=0.28,G=0.68,B=1.0,A=1.0)'),
    ('ROUND RESULT / 回合结算    FALL = OUT / 掉落淘汰', '40.0', '284.0', '0.86', '(R=0.40,G=1.0,B=0.62,A=1.0)'),
    ('ELAPSED / 已进行', '40.0', '208.0', '0.86', '(R=0.78,G=0.84,B=0.92,A=1.0)'),
    ('SURVIVAL = WIN / 撑到最后获胜', '40.0', '248.0', '0.82', '(R=0.40,G=1.0,B=0.62,A=1.0)'),
    ('RESULT / 结算    P1_ELIMINATED / P2_ELIMINATED / TIMEOUT', '40.0', '320.0', '0.82', '(R=1.0,G=0.58,B=0.25,A=1.0)'),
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





