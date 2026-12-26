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

    if not find_label("PlayerStart_Ring_P2"):
        player_start = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.PlayerStart,
            unreal.Vector(0, 650, 235),
            unreal.Rotator(0, 180, 0),
        )
        player_start.set_actor_label("PlayerStart_Ring_P2")

    level_editor.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    log("Second local PlayerStart installed")


main()
