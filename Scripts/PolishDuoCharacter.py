import unreal

BP_PATH = '/Game/MutualNoYield/Blueprints/BP_DuoCharacter'
RED_PATH = '/Game/MutualNoYield/Materials/M_PlayerReadableRed'
LEGACY_RED_PATH = '/Game/MutualNoYield/Materials/M_ArenaUnlitRed'

def log(message): unreal.log('[MutualNoYield][POLISH] ' + str(message))
def fail(message): unreal.log_error('[MutualNoYield][POLISH] ' + str(message)); raise RuntimeError(message)
def load_asset(path):
    asset = unreal.load_asset(path)
    if not asset:
        asset = unreal.load_object(None, path)
    return asset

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
accent_mesh = load_asset('/Engine/BasicShapes/Sphere.Sphere')
if not accent_mesh: fail('sphere mesh missing')
accent.set_editor_property('static_mesh', accent_mesh)
accent.set_editor_property('relative_location', unreal.Vector(0, 0, 64))
accent.set_editor_property('relative_rotation', unreal.Rotator(0, 0, 0))
# Keep this as a small rounded chest badge. A full-size sphere obscures the
# mannequin silhouette in the scene capture and reads as a misplaced prop.
accent.set_editor_property('relative_scale3d', unreal.Vector(0.28, 0.28, 0.34))
accent.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
accent.set_editor_property('cast_shadow', True)
accent.set_editor_property('visible', True)
red = unreal.load_asset(RED_PATH) or unreal.load_asset(LEGACY_RED_PATH)
if red: accent.set_material(0, red)
try: accent.set_editor_property('component_tags', ['DuoAccentShell'])
except Exception: pass

def ensure_round_shell(name, mesh_path, location, scale):
    current = next((obj for obj in existing if obj.get_name().startswith(name)), None)
    if not current:
        params = unreal.AddNewSubobjectParams()
        params.parent_handle = handles[0]
        params.new_class = unreal.StaticMeshComponent
        params.blueprint_context = blueprint
        new_handle, new_reason = subsystem.add_new_subobject(params)
        if new_reason and str(new_reason):
            log('add shell warning: ' + str(new_reason))
        data = subsystem.k2_find_subobject_data_from_handle(new_handle)
        current = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
        if current:
            current.rename(name)
    if not current: fail('could not create ' + name)
    mesh = load_asset(mesh_path)
    if not mesh: fail(mesh_path + ' missing')
    current.set_editor_property('static_mesh', mesh)
    current.set_editor_property('relative_location', unreal.Vector(*location))
    current.set_editor_property('relative_scale3d', unreal.Vector(*scale))
    current.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    current.set_editor_property('cast_shadow', True)
    shell_material = unreal.load_asset('/Game/MutualNoYield/Materials/M_PreviewReadableCyan')
    if shell_material: current.set_material(0, shell_material)
    try: current.set_editor_property('component_tags', [name])
    except Exception: pass
    return current

# Rounded shells give the template skeleton a readable bean-like silhouette
# while keeping the original skeletal animation and collision capsule.
ensure_round_shell('DuoBeanBody', '/Engine/BasicShapes/Sphere.Sphere', (0, 0, 58), (0.46, 0.40, 0.62))
ensure_round_shell('DuoBeanHead', '/Engine/BasicShapes/Sphere.Sphere', (0, 0, 132), (0.44, 0.42, 0.44))

# A small dark visor breaks up the smooth head shell and gives the bean a
# readable face direction in the oblique camera.  It is intentionally tagged
# separately so the runtime team-color pass leaves it dark for both players.
visor = next((obj for obj in existing if obj.get_name().startswith('DuoVisor')), None)
if not visor:
    params = unreal.AddNewSubobjectParams()
    params.parent_handle = handles[0]
    params.new_class = unreal.StaticMeshComponent
    params.blueprint_context = blueprint
    visor_handle, visor_reason = subsystem.add_new_subobject(params)
    if visor_reason and str(visor_reason): log('add visor warning: ' + str(visor_reason))
    visor_data = subsystem.k2_find_subobject_data_from_handle(visor_handle)
    visor = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(visor_data)
    if visor: visor.rename('DuoVisorPanel')
if visor:
    visor.set_editor_property('static_mesh', accent_mesh)
    # The template character faces +X.  Keep the panel close to the head so it
    # remains visible without becoming a separate floating prop.
    visor.set_editor_property('relative_location', unreal.Vector(34, 0, 136))
    visor.set_editor_property('relative_rotation', unreal.Rotator(0, 0, 0))
    visor.set_editor_property('relative_scale3d', unreal.Vector(0.12, 0.27, 0.13))
    visor.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    visor.set_editor_property('cast_shadow', True)
    visor.set_editor_property('visible', True)
    visor_material = load_asset('/Game/MutualNoYield/Materials/M_PreviewReadableEdge')
    if visor_material: visor.set_material(0, visor_material)
    try: visor.set_editor_property('component_tags', ['DuoVisorPanel'])
    except Exception: pass
unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint)
log('saved rounded DuoBeanBody and DuoBeanHead shells')
