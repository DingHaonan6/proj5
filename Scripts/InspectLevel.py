import unreal

path = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
unreal.EditorLevelLibrary.load_level(path)
actors = unreal.EditorLevelLibrary.get_all_level_actors()
unreal.log("[MutualNoYield] level actors=" + str(len(actors)))
for actor in actors:
    unreal.log("[MutualNoYield] actor=" + actor.get_actor_label() + " class=" + actor.get_class().get_name())
