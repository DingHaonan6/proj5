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
    ('ROUND 1 / 第 1 回合    READY / 准备', '40.0', '86.0', '1.0', '(R=1.0,G=0.82,B=0.18,A=1.0)'),
    ('P1  RED / 红色    SCORE 0 / 得分 0', '40.0', '124.0', '1.0', '(R=1.0,G=0.25,B=0.24,A=1.0)'),
    ('P2  BLUE / 蓝色    SCORE 0 / 得分 0', '40.0', '160.0', '1.0', '(R=0.28,G=0.68,B=1.0,A=1.0)'),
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





