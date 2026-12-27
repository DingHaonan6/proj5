import time
import unreal
MAP_PATH = '/Game/MutualNoYield/Maps/Lvl_Ring3D'
OUT_DIR = unreal.Paths.project_saved_dir()
def fail(msg): unreal.log_error('[MutualNoYield][DUO_CAPTURE] '+msg); raise RuntimeError(msg)
def log(msg): unreal.log('[MutualNoYield][DUO_CAPTURE] '+str(msg))
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH): fail('could not load map')
world = unreal.EditorLevelLibrary.get_editor_world()
character_class = unreal.load_class(None, '/Game/MutualNoYield/Blueprints/BP_DuoCharacter.BP_DuoCharacter_C')
if not character_class: fail('BP_DuoCharacter class missing')
red = unreal.load_asset('/Game/MutualNoYield/Materials/M_ArenaUnlitRed')
blue = unreal.load_asset('/Game/MutualNoYield/Materials/M_ArenaUnlitBlue')
spawned=[]
for label, loc, material, yaw in [('Preview_Duo_P1',(-200,-200,150),red,45),('Preview_Duo_P2',(200,200,150),blue,225)]:
    actor=unreal.EditorLevelLibrary.spawn_actor_from_class(character_class,unreal.Vector(*loc),unreal.Rotator(0,yaw,0))
    if not actor: fail('could not spawn '+label)
    actor.set_actor_label(label); actor.set_actor_enable_collision(False)
    for comp in actor.get_components_by_class(unreal.SkeletalMeshComponent):
        comp.set_visibility(True)
        try:
            for index in range(comp.get_num_materials()): comp.set_material(index, material)
        except Exception as error: log(label+' material assignment: '+str(error))
    spawned.append(actor)
rt=unreal.RenderingLibrary.create_render_target2d(world,1280,720,unreal.TextureRenderTargetFormat.RTF_RGBA8)
if not rt: fail('could not create render target')
capture=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SceneCapture2D,unreal.Vector(0,-1150,760),unreal.MathLibrary.find_look_at_rotation(unreal.Vector(0,-1150,760),unreal.Vector(0,0,120)))
if not capture: fail('could not spawn capture')
comp=capture.capture_component2d; comp.texture_target=rt; comp.fov_angle=62.0
try: comp.capture_source=unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR
except Exception: pass
time.sleep(2.0); comp.capture_scene(); time.sleep(0.75); comp.capture_scene()
unreal.RenderingLibrary.export_render_target(world,rt,OUT_DIR,'DuoPreview.png')
log('exported '+OUT_DIR+'/DuoPreview.png')
for actor in spawned+[capture]: actor.destroy_actor()
log('duo preview actors cleaned up')
