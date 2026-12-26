import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
BP_PATH = "/Game/MutualNoYield/Blueprints/BP_RotatingSweeper.BP_RotatingSweeper_C"


def log(message):
    unreal.log("[MutualNoYield] " + str(message))


def remove_static_sweepers():
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        label = actor.get_actor_label()
        if label in ["Sweeper_Low", "Sweeper_High", "Sweeper_Low_Instance", "Sweeper_High_Instance"]:
            unreal.EditorLevelLibrary.destroy_actor(actor)


unreal.EditorLevelLibrary.load_level(MAP_PATH)
remove_static_sweepers()

blueprint_class = unreal.load_class(None, BP_PATH)
low_material = unreal.load_asset("/Game/MutualNoYield/Materials/M_LowSweeper")
high_material = unreal.load_asset("/Game/MutualNoYield/Materials/M_HighSweeper")

low = unreal.EditorLevelLibrary.spawn_actor_from_class(
    blueprint_class,
    unreal.Vector(0, 0, 170),
    unreal.Rotator(0, 0, 0),
)
low.set_actor_label("Sweeper_Low_Instance")
low_component = low.get_component_by_class(unreal.StaticMeshComponent)
if low_component and low_material:
    low_component.set_material(0, low_material)

high = unreal.EditorLevelLibrary.spawn_actor_from_class(
    blueprint_class,
    unreal.Vector(0, 0, 420),
    unreal.Rotator(0, 0, 90),
)
high.set_actor_label("Sweeper_High_Instance")
high_component = high.get_component_by_class(unreal.StaticMeshComponent)
if high_component and high_material:
    high_component.set_material(0, high_material)

unreal.EditorLevelLibrary.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
log("Installed rotating sweeper Blueprint instances")
