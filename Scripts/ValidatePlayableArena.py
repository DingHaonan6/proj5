import math
import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"


def find_label(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def fail(message):
    unreal.log_error("[MutualNoYield][VALIDATION][FAIL] " + message)
    raise RuntimeError(message)


def main():
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not level_editor.load_level(MAP_PATH):
        fail("could not load map")

    platform = find_label("ArenaPlatform")
    collider = find_label("ArenaPlatform_Collider")
    bootstrap = find_label("PlayerBootstrap")
    if not platform or not collider:
        fail("platform or collider is missing")
    if not bootstrap:
        fail("PlayerBootstrap is missing")

    platform_component = platform.get_component_by_class(unreal.StaticMeshComponent)
    if not platform_component:
        fail("visible platform has no mesh component")
    platform_scale = platform_component.get_editor_property("relative_scale3d")
    if platform_scale.x < 13.5 or platform_scale.y < 13.5:
        fail("visible platform is smaller than the playable target")

    collider_component = collider.get_component_by_class(unreal.StaticMeshComponent)
    if not collider_component:
        fail("platform collider has no mesh component")
    collider_mesh = collider_component.get_editor_property("static_mesh")
    collider_mesh_path = collider_mesh.get_path_name() if collider_mesh else ""
    if "Cylinder" not in collider_mesh_path:
        fail("platform collider must use a circular cylinder footprint")
    collider_scale = collider_component.get_editor_property("relative_scale3d")
    if collider_scale.x < 13.5 or collider_scale.y < 13.5:
        fail("platform collider is smaller than the visible disk")

    edge_guard = find_label("ArenaEdgeFallGuard")
    if not edge_guard:
        fail("ArenaEdgeFallGuard is missing")
    guard_sphere = edge_guard.get_component_by_class(unreal.SphereComponent)
    if not guard_sphere:
        fail("ArenaEdgeFallGuard has no SphereComponent")
    guard_radius = guard_sphere.get_editor_property("sphere_radius")
    if guard_radius < 580.0 or guard_radius >= 660.0:
        fail("edge guard radius must leave capsule clearance inside the 700 cm disk")

    expected_radius = 700.0
    for label in ["PlayerStart_Ring", "PlayerStart_Ring_P2"]:
        start = find_label(label)
        if not start:
            fail(label + " is missing")
        location = start.get_actor_location()
        distance = math.sqrt(location.x * location.x + location.y * location.y)
        if distance >= expected_radius - 80.0:
            fail("{} is outside the safe spawn radius: {}".format(label, distance))
        if location.z < 100.0 or location.z > 220.0:
            fail("{} has an unsafe spawn height: {}".format(label, location.z))

    # GameMode searches all PlayerStart actors. Template leftovers make P2's
    # spawn order nondeterministic, so only the two ring starts are allowed.
    starts = []
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        try:
            is_player_start = isinstance(actor, unreal.PlayerStart)
        except Exception:
            is_player_start = actor.get_class().get_name().startswith("PlayerStart")
        if is_player_start:
            starts.append(actor.get_actor_label())
    if sorted(starts) != ["PlayerStart_Ring", "PlayerStart_Ring_P2"]:
        fail("unexpected PlayerStart actors: " + ", ".join(sorted(starts)))

    for label in ["Sweeper_Low_Instance", "Sweeper_Mid_Instance", "Sweeper_High_Instance"]:
        sweeper = find_label(label)
        if not sweeper:
            fail(label + " is missing")
        component = sweeper.get_component_by_class(unreal.StaticMeshComponent)
        if not component:
            fail(label + " has no mesh component")
        relative_location = component.get_editor_property("relative_location")
        relative_scale = component.get_editor_property("relative_scale3d")
        if abs(relative_location.x) > 1.0 or abs(relative_location.y) > 1.0:
            fail(label + " bar is offset outside the arena")
        if relative_scale.x < 8.0:
            fail(label + " bar is too short")
        if relative_scale.y < 0.20 or relative_scale.z < 0.20:
            fail(label + " bar is too thin for readable collision")
        if component.get_collision_enabled() != unreal.CollisionEnabled.QUERY_AND_PHYSICS:
            fail(label + " collision is not enabled for query and physics")
        if component.get_collision_profile_name() != "BlockAll":
            fail(label + " collision profile is not BlockAll")

    unreal.log("[MutualNoYield][VALIDATION][PASS] platform, spawns and sweepers are inside the playable arena")


main()
