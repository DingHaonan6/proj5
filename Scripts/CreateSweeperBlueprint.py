import unreal


BP_PATH = "/Game/MutualNoYield/Blueprints/BP_RotatingSweeper"
MESH_PATH = "/Engine/BasicShapes/Cube.Cube"


def log(message):
    unreal.log("[MutualNoYield] " + str(message))


def get_or_create_blueprint():
    existing = unreal.load_asset(BP_PATH)
    if existing:
        return existing

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", unreal.Actor)
    blueprint = tools.create_asset(
        "BP_RotatingSweeper",
        "/Game/MutualNoYield/Blueprints",
        unreal.Blueprint,
        factory,
    )
    return blueprint


def add_component(subsystem, blueprint, parent_handle, component_class):
    params = unreal.AddNewSubobjectParams()
    params.parent_handle = parent_handle
    params.new_class = component_class
    params.blueprint_context = blueprint
    handle, fail_reason = subsystem.add_new_subobject(params)
    if fail_reason and str(fail_reason):
        log("Could not add component: " + str(fail_reason))
    data = subsystem.k2_find_subobject_data_from_handle(handle)
    component = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
    return component


blueprint = get_or_create_blueprint()
subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
root_handle = handles[0]

mesh_component = add_component(subsystem, blueprint, root_handle, unreal.StaticMeshComponent)
rotator_component = add_component(subsystem, blueprint, root_handle, unreal.RotatingMovementComponent)

mesh_component.set_editor_property("static_mesh", unreal.load_asset(MESH_PATH))
mesh_component.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
mesh_component.set_editor_property("relative_scale3d", unreal.Vector(10.0, 0.14, 0.14))
mesh_component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
mesh_component.set_collision_profile_name("BlockAll")
rotator_component.set_editor_property("rotation_rate", unreal.Rotator(0, 0, 50))

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint)
log("Created " + BP_PATH)
