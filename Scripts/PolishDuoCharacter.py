import unreal

BP_PATH = '/Game/MutualNoYield/Blueprints/BP_DuoCharacter'
RED_PATH = '/Game/MutualNoYield/Materials/M_ArenaUnlitRed'

def log(message): unreal.log('[MutualNoYield][POLISH] ' + str(message))
def fail(message): unreal.log_error('[MutualNoYield][POLISH] ' + str(message)); raise RuntimeError(message)

blueprint = unreal.load_asset(BP_PATH)
if not blueprint: fail('BP_DuoCharacter is missing')
subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
existing = []
for handle in handles:
    try:
        data = subsystem.k2_find_subobject_data_from_handle(handle)
        obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
        if obj:
            existing.append(obj)
    except Exception as error:
        log('could not inspect subobject: ' + str(error))
accent = next((obj for obj in existing if obj.get_name().startswith('DuoAccent')), None)
if not accent:
    params = unreal.AddNewSubobjectParams()
    params.parent_handle = handles[0]
    params.new_class = unreal.StaticMeshComponent
    params.blueprint_context = blueprint
    handle, fail_reason = subsystem.add_new_subobject(params)
    if fail_reason and str(fail_reason): log('add component warning: ' + str(fail_reason))
    data = subsystem.k2_find_subobject_data_from_handle(handle)
    accent = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
    log('added accent component ' + str(accent))
else:
    log('accent component already exists ' + accent.get_name())
if not accent: fail('could not create accent component')
accent.rename('DuoAccentShell')
accent.set_editor_property('static_mesh', unreal.load_asset('/Engine/BasicShapes/Sphere.Sphere'))
accent.set_editor_property('relative_location', unreal.Vector(0, 0, 64))
accent.set_editor_property('relative_rotation', unreal.Rotator(0, 0, 0))
# Keep this as a small rounded chest badge. A full-size sphere obscures the
# mannequin silhouette in the scene capture and reads as a misplaced prop.
accent.set_editor_property('relative_scale3d', unreal.Vector(0.28, 0.28, 0.34))
accent.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
accent.set_editor_property('cast_shadow', True)
accent.set_editor_property('visible', True)
red = unreal.load_asset(RED_PATH)
if red: accent.set_material(0, red)
try: accent.set_editor_property('component_tags', ['DuoAccentShell'])
except Exception: pass
unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint)
log('saved polished DuoAccentShell')
