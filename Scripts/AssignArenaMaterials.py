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

materials = {
    "ArenaPlatform": "/Game/MutualNoYield/Materials/M_PreviewReadableCyan",
    "ArenaPlatform_Collider": "/Game/MutualNoYield/Materials/M_PreviewReadableEdge",
    "ArenaRim": "/Game/MutualNoYield/Materials/M_PreviewReadablePurple",
    "ArenaOuterBase": "/Game/MutualNoYield/Materials/M_PreviewReadablePurple",
    "ArenaStartPad_P1": "/Game/MutualNoYield/Materials/M_PlayerReadableRed",
    "ArenaStartPad_P2": "/Game/MutualNoYield/Materials/M_PlayerReadableBlue",
    "Sweeper_Low_Instance": "/Game/MutualNoYield/Materials/M_PreviewReadableOrange",
    "Sweeper_Mid_Instance": "/Game/MutualNoYield/Materials/M_PreviewReadableYellow",
    "Sweeper_High_Instance": "/Game/MutualNoYield/Materials/M_PreviewReadablePurple",
    "ArenaBackdrop": "/Game/MutualNoYield/Materials/M_PreviewBackdrop",
}

for label, material_path in materials.items():
    actor = find_actor(label)
    if not actor:
        continue
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    material = unreal.load_asset(material_path)
    if component and material:
        component.set_material(0, material)

level_editor.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
unreal.log("[MutualNoYield][MATERIALS] preview materials assigned")
