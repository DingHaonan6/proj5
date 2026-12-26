import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"


def find_actor(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH):
    raise RuntimeError("could not load arena map")

for label, height in [
    ("Sweeper_Low_Instance", 120),
    ("Sweeper_Mid_Instance", 190),
    ("Sweeper_High_Instance", 260),
]:
    actor = find_actor(label)
    if not actor:
        continue
    actor.set_actor_location(unreal.Vector(0, 0, height), False, True)
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component:
        component.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
        component.set_editor_property("relative_scale3d", unreal.Vector(8.8, 0.14, 0.14))
        component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
        component.set_collision_profile_name("BlockAll")

level_editor.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
unreal.log("[MutualNoYield][GEOMETRY] sweepers centered and contained")
