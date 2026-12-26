import unreal


BP_PATH = "/Game/MutualNoYield/Blueprints/BP_RotatingSweeper"


blueprint = unreal.load_asset(BP_PATH)
if not blueprint:
    unreal.log_error("[MutualNoYield] Sweeper blueprint is missing")
    raise RuntimeError("missing sweeper blueprint")

subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
updated = False
for handle in handles:
    data = subsystem.k2_find_subobject_data_from_handle(handle)
    component = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
    if isinstance(component, unreal.StaticMeshComponent):
        component.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
        component.set_editor_property("relative_scale3d", unreal.Vector(10.0, 0.14, 0.14))
        component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
        component.set_collision_profile_name("BlockAll")
        updated = True
        unreal.log("[MutualNoYield] Sweeper blueprint mesh defaults updated")

if not updated:
    unreal.log_error("[MutualNoYield] Sweeper mesh component was not found")
    raise RuntimeError("missing sweeper mesh component")

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint)
unreal.log("[MutualNoYield] Sweeper blueprint saved")
