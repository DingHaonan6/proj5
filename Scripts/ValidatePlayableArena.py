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

    platform_scale = platform.get_actor_scale3d()
    if platform_scale.x < 9.5 or platform_scale.y < 9.5:
        fail("visible platform is smaller than the playable target")

    expected_radius = 500.0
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
        if relative_scale.x < 9.0:
            fail(label + " bar is too short")

    unreal.log("[MutualNoYield][VALIDATION][PASS] platform, spawns and sweepers are inside the playable arena")


main()
