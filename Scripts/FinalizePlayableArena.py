import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"


def find_label(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def ensure_mesh_actor(label, mesh_path, location, scale, material_path):
    actor = find_label(label)
    if not actor:
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(*location),
            unreal.Rotator(0, 0, 0),
        )
        actor.set_actor_label(label)

    actor.set_actor_location(unreal.Vector(*location), False, True)
    actor.set_actor_rotation(unreal.Rotator(0, 0, 0), False)
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    component.set_static_mesh(unreal.load_asset(mesh_path))
    component.set_editor_property("relative_scale3d", unreal.Vector(*scale))
    component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    component.set_collision_profile_name("BlockAll")
    material = unreal.load_asset(material_path)
    if material:
        component.set_material(0, material)
    return actor


def main():
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not level_editor.load_level(MAP_PATH):
        unreal.log_error("[MutualNoYield] Could not load " + MAP_PATH)
        return

    # Keep the first playable slice intentionally simple. The cylinder is the
    # visible floor and the collision body uses the same circular footprint.
    # The 700 cm radius leaves room for two beans and gives the sweepers a
    # readable run-up from the oblique camera.
    # A square collision body lets a player stand on invisible corner areas
    # beyond the visible disk and makes falling elimination look broken.
    ensure_mesh_actor(
        "ArenaPlatform",
        "/Engine/BasicShapes/Cylinder.Cylinder",
        (0, 0, 40),
        (14.0, 14.0, 0.5),
        "/Game/MutualNoYield/Materials/M_RingTeal",
    )
    ensure_mesh_actor(
        "ArenaPlatform_Collider",
        "/Engine/BasicShapes/Cylinder.Cylinder",
        (0, 0, 28),
        (14.0, 14.0, 0.28),
        "/Game/MutualNoYield/Materials/M_RingTeal",
    )
    ensure_mesh_actor(
        "ArenaRim",
        "/Engine/BasicShapes/Cylinder.Cylinder",
        (0, 0, 12),
        (14.45, 14.45, 0.18),
        "/Game/MutualNoYield/Materials/M_RimPurple",
    )

    # The previous starts were at +/-420 cm while the platform edge was only
    # about +/-360 cm. Both pawns therefore spawned outside the floor and fell
    # forever. Put them well inside the 1400 cm diameter platform.
    for label, x, y, yaw in [
        ("PlayerStart_Ring", -200, -200, 45),
        ("PlayerStart_Ring_P2", 200, 200, 225),
    ]:
        start = find_label(label)
        if not start:
            start = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.PlayerStart,
                unreal.Vector(x, y, 150),
                unreal.Rotator(0, yaw, 0),
            )
            start.set_actor_label(label)
        else:
            start.set_actor_location(unreal.Vector(x, y, 150), False, True)
            start.set_actor_rotation(unreal.Rotator(0, yaw, 0), False)

    # Remove template spawn points so GameMode cannot select an old location
    # outside the ring when it creates local player 1.
    desired_starts = {"PlayerStart_Ring", "PlayerStart_Ring_P2"}
    for actor in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        label = actor.get_actor_label()
        if label in desired_starts:
            continue
        try:
            is_player_start = isinstance(actor, unreal.PlayerStart)
        except Exception:
            is_player_start = actor.get_class().get_name().startswith("PlayerStart")
        if is_player_start:
            unreal.EditorLevelLibrary.destroy_actor(actor)

    # Keep the sweepers above the floor so they remain a later gameplay layer,
    # without making them part of this basic spawn-and-stand validation.
    low = find_label("Sweeper_Low_Instance")
    high = find_label("Sweeper_High_Instance")
    for sweeper, height in [(low, 120), (high, 260)]:
        if sweeper:
            sweeper.set_actor_location(unreal.Vector(0, 0, height), False, True)
            component = sweeper.get_component_by_class(unreal.StaticMeshComponent)
            if component:
                # The original blueprint placed the bar 725 cm from its pivot,
                # which was correct for the old 760 cm ring and put it mostly
                # outside the old 500 cm radius platform. Center it and span
                # the full arena so rotation can reach both players.
                component.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
                component.set_editor_property("relative_scale3d", unreal.Vector(14.2, 0.28, 0.28))
                component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
                component.set_collision_profile_name("BlockAll")
                if sweeper == high:
                    purple = unreal.load_asset("/Game/MutualNoYield/Materials/M_RimPurple")
                    if purple:
                        component.set_material(0, purple)

    level_editor.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    unreal.log("[MutualNoYield] Final playable arena geometry installed")


main()
