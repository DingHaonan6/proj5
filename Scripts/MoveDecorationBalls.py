"""Move existing decorative spheres away from the playable ring."""
import math
import unreal

MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
RADIUS = 1050.0

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH):
    raise RuntimeError("could not load arena map")

for index in range(8):
    label = "ArenaBumper_{:02d}".format(index)
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() != label:
            continue
        angle = math.radians(index * 45.0)
        actor.set_actor_location(
            unreal.Vector(RADIUS * math.cos(angle), RADIUS * math.sin(angle), 260.0),
            False,
            True,
        )
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component:
            component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            component.set_collision_profile_name("NoCollision")
        break

level_editor.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
unreal.log("[MutualNoYield][DECORATION] balls moved to perimeter and set NoCollision")
