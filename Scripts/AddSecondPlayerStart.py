import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"


def log(message):
    unreal.log("[MutualNoYield] " + str(message))


def find_label(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def main():
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not level_editor.load_level(MAP_PATH):
        log("Could not load " + MAP_PATH)
        return

    for label, location, yaw in [
        ("PlayerStart_Ring", (-200, -200, 150), 45),
        ("PlayerStart_Ring_P2", (200, 200, 150), 225),
    ]:
        player_start = find_label(label)
        if not player_start:
            player_start = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.PlayerStart,
                unreal.Vector(*location),
                unreal.Rotator(0, yaw, 0),
            )
            player_start.set_actor_label(label)
        else:
            player_start.set_actor_location(unreal.Vector(*location), False, True)
            player_start.set_actor_rotation(unreal.Rotator(0, yaw, 0), False)

    level_editor.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    log("Second local PlayerStart installed")


main()
