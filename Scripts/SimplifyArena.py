import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"


def find_label(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def remove_old_platform_parts():
    prefixes = ("RingDeck_", "RingInnerEdge_", "RingSegment_", "InnerRim_")
    for actor in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        if actor.get_actor_label().startswith(prefixes):
            unreal.EditorLevelLibrary.destroy_actor(actor)


def move_player_starts():
    p1 = find_label("PlayerStart_Ring")
    p2 = find_label("PlayerStart_Ring_P2")
    if p1:
        p1.set_actor_location(unreal.Vector(0, -460, 235), False, True)
        p1.set_actor_rotation(unreal.Rotator(0, 0, 0), False)
    if p2:
        p2.set_actor_location(unreal.Vector(0, 460, 235), False, True)
        p2.set_actor_rotation(unreal.Rotator(0, 180, 0), False)


def add_platform():
    existing = find_label("ArenaPlatform")
    if existing:
        return
    mesh = unreal.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")
    material = unreal.load_asset("/Game/MutualNoYield/Materials/M_RingTeal")
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(0, 0, 62),
        unreal.Rotator(0, 0, 0),
    )
    actor.set_actor_label("ArenaPlatform")
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_editor_property("relative_scale3d", unreal.Vector(7.4, 7.4, 0.32))
    if material:
        component.set_material(0, material)


def main():
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not level_editor.load_level(MAP_PATH):
        unreal.log_error("[MutualNoYield] Could not load " + MAP_PATH)
        return
    remove_old_platform_parts()
    move_player_starts()
    add_platform()
    level_editor.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    unreal.log("[MutualNoYield] Simplified arena to one playable platform")


main()
