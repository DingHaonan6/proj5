import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
BP_PATH = "/Game/MutualNoYield/Blueprints/BP_RotatingSweeper.BP_RotatingSweeper_C"


def find_label(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def main():
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not level_editor.load_level(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)

    actor = find_label("Sweeper_Mid_Instance")
    if not actor:
        blueprint_class = unreal.load_class(None, BP_PATH)
        if not blueprint_class:
            raise RuntimeError("Missing rotating sweeper blueprint")
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            blueprint_class,
            unreal.Vector(0, 0, 190),
            unreal.Rotator(0, 45, 0),
        )
        actor.set_actor_label("Sweeper_Mid_Instance")
    else:
        actor.set_actor_location(unreal.Vector(0, 0, 190), False, True)
        actor.set_actor_rotation(unreal.Rotator(0, 45, 0), False)

    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component:
        component.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
        component.set_editor_property("relative_scale3d", unreal.Vector(10.0, 0.14, 0.14))
        component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
        component.set_collision_profile_name("BlockAll")
        material = unreal.load_asset("/Game/MutualNoYield/Materials/M_PreviewReadableYellow")
        if material:
            component.set_material(0, material)

    level_editor.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    unreal.log("[MutualNoYield][SWEEPERS] mid sweeper installed")


main()
