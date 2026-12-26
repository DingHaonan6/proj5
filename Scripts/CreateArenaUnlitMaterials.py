import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
MATERIAL_DIR = "/Game/MutualNoYield/Materials"


def find_actor(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def get_or_create(name, color):
    path = MATERIAL_DIR + "/" + name
    material = unreal.load_asset(path)
    if material:
        return material
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    unreal.MaterialEditingLibrary.delete_all_material_expressions(material)
    expression = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, -300, 0
    )
    expression.constant = unreal.LinearColor(color[0], color[1], color[2], 1.0)
    unreal.MaterialEditingLibrary.connect_material_property(
        expression, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR
    )
    try:
        material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    except Exception:
        pass
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH):
    raise RuntimeError("could not load arena map")

materials = {
    "ArenaUnlitCyan": get_or_create("M_ArenaUnlitCyan", (0.02, 0.68, 0.86)),
    "ArenaUnlitEdge": get_or_create("M_ArenaUnlitEdge", (0.01, 0.06, 0.16)),
    "ArenaUnlitOrange": get_or_create("M_ArenaUnlitOrange", (1.0, 0.18, 0.02)),
    "ArenaUnlitPurple": get_or_create("M_ArenaUnlitPurple", (0.52, 0.05, 0.95)),
    "ArenaUnlitYellow": get_or_create("M_ArenaUnlitYellow", (1.0, 0.76, 0.02)),
    "ArenaUnlitRed": get_or_create("M_ArenaUnlitRed", (0.92, 0.02, 0.06)),
    "ArenaUnlitBlue": get_or_create("M_ArenaUnlitBlue", (0.02, 0.24, 0.98)),
    "ArenaUnlitNavy": get_or_create("M_ArenaUnlitNavy", (0.01, 0.025, 0.14)),
}

assignments = {
    "ArenaPlatform": materials["ArenaUnlitCyan"],
    "ArenaPlatform_Collider": materials["ArenaUnlitEdge"],
    "ArenaRim": materials["ArenaUnlitPurple"],
    "ArenaOuterBase": materials["ArenaUnlitPurple"],
    "ArenaStartPad_P1": materials["ArenaUnlitRed"],
    "ArenaStartPad_P2": materials["ArenaUnlitBlue"],
    "Sweeper_Low_Instance": materials["ArenaUnlitOrange"],
    "Sweeper_Mid_Instance": materials["ArenaUnlitYellow"],
    "Sweeper_High_Instance": materials["ArenaUnlitPurple"],
    "ArenaBackdrop": materials["ArenaUnlitNavy"],
}

for label, material in assignments.items():
    actor = find_actor(label)
    if not actor:
        continue
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component:
        component.set_material(0, material)

level_editor.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
unreal.log("[MutualNoYield][UNLIT] stable color materials assigned")
