import math
import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
MATERIAL_DIR = "/Game/MutualNoYield/Materials"


def get_actor(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def make_lit_material(name, color):
    path = MATERIAL_DIR + "/" + name
    material = unreal.load_asset(path)
    if material:
        return material
    if not material:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        material = tools.create_asset(name, MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    unreal.MaterialEditingLibrary.delete_all_material_expressions(material)
    base = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, -300, 0
    )
    base.constant = unreal.LinearColor(color[0], color[1], color[2], 1.0)
    unreal.MaterialEditingLibrary.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    roughness = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -300, 100
    )
    roughness.r = 0.42
    unreal.MaterialEditingLibrary.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)
    specular = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -300, 140
    )
    specular.r = 0.52
    unreal.MaterialEditingLibrary.connect_material_property(specular, "", unreal.MaterialProperty.MP_SPECULAR)
    glow = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, -300, 200
    )
    glow.constant = unreal.LinearColor(color[0] * 0.18, color[1] * 0.18, color[2] * 0.18, 1.0)
    unreal.MaterialEditingLibrary.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    try:
        material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    except Exception:
        pass
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


def make_emissive_material(name, color):
    path = MATERIAL_DIR + "/" + name
    material = unreal.load_asset(path)
    if material:
        return material
    if not material:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        material = tools.create_asset(name, MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    unreal.MaterialEditingLibrary.delete_all_material_expressions(material)
    expression = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, -300, 0
    )
    expression.constant = unreal.LinearColor(color[0], color[1], color[2], 1.0)
    unreal.MaterialEditingLibrary.connect_material_property(expression, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    try:
        material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    except Exception:
        pass
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


def assign(label, material, cast_shadow=True):
    actor = get_actor(label)
    if not actor:
        return
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component:
        if not component.get_material(0):
            component.set_material(0, material)
        component.set_editor_property("cast_shadow", cast_shadow)


def ensure_mesh(label, mesh_path, location, scale, material):
    actor = get_actor(label)
    if not actor:
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(*location),
            unreal.Rotator(0, 0, 0),
        )
        actor.set_actor_label(label)
    component = actor.static_mesh_component
    component.set_static_mesh(unreal.load_asset(mesh_path))
    component.set_editor_property("relative_scale3d", unreal.Vector(*scale))
    component.set_editor_property("cast_shadow", True)
    component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    component.set_collision_profile_name("NoCollision")
    if not component.get_material(0):
        component.set_material(0, material)
    return actor


def ensure_backdrop(material):
    actor = get_actor("ArenaBackdrop")
    if not actor:
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(0, 900, 520),
            unreal.Rotator(0, 0, 0),
        )
        actor.set_actor_label("ArenaBackdrop")
    component = actor.static_mesh_component
    component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"))
    component.set_editor_property("relative_scale3d", unreal.Vector(42.0, 0.2, 28.0))
    component.set_editor_property("cast_shadow", False)
    component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    component.set_collision_profile_name("NoCollision")
    if not component.get_material(0):
        component.set_material(0, material)


def ensure_light(label, light_class, location, rotation, intensity, cast_shadows, color=None):
    actor = get_actor(label)
    if not actor:
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            light_class, unreal.Vector(*location), unreal.Rotator(*rotation)
        )
        actor.set_actor_label(label)
    component_class = unreal.PointLightComponent if light_class == unreal.PointLight else unreal.DirectionalLightComponent
    component = actor.get_component_by_class(component_class)
    if component:
        component.set_editor_property("intensity", intensity)
        component.set_editor_property("cast_shadows", cast_shadows)
        if color:
            component.set_editor_property("light_color", unreal.Color(*color))
        if light_class == unreal.PointLight:
            component.set_editor_property("attenuation_radius", 2600.0)


level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH):
    raise RuntimeError("could not load arena map")

cyan = make_lit_material("M_PreviewReadableCyan", (0.02, 0.70, 0.88))
edge = make_lit_material("M_PreviewReadableEdge", (0.02, 0.16, 0.32))
orange = make_lit_material("M_PreviewReadableOrange", (1.0, 0.18, 0.02))
purple = make_lit_material("M_PreviewReadablePurple", (0.42, 0.05, 1.0))
yellow = make_lit_material("M_PreviewReadableYellow", (1.0, 0.82, 0.02))
red = make_lit_material("M_PlayerReadableRed", (0.95, 0.02, 0.08))
blue = make_lit_material("M_PlayerReadableBlue", (0.02, 0.20, 1.0))
navy = make_emissive_material("M_PreviewBackdrop", (0.028, 0.075, 0.24))

assign("ArenaPlatform", cyan)
assign("ArenaPlatform_Collider", edge)
assign("ArenaRim", purple)
assign("Sweeper_Low_Instance", orange)
assign("Sweeper_Mid_Instance", yellow)
assign("Sweeper_High_Instance", purple)
for sweeper_label in ["Sweeper_Low_Instance", "Sweeper_Mid_Instance", "Sweeper_High_Instance"]:
    sweeper = get_actor(sweeper_label)
    if sweeper:
        sweeper_component = sweeper.get_component_by_class(unreal.StaticMeshComponent)
        if sweeper_component:
            sweeper_component.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
            sweeper_component.set_editor_property("relative_scale3d", unreal.Vector(8.8, 0.14, 0.14))
ensure_mesh("ArenaOuterBase", "/Engine/BasicShapes/Cylinder.Cylinder", (0, 0, 8), (11.6, 11.6, 0.14), purple)
ensure_mesh("ArenaStartPad_P1", "/Engine/BasicShapes/Cylinder.Cylinder", (-200, -200, 72), (1.9, 1.9, 0.10), red)
ensure_mesh("ArenaStartPad_P2", "/Engine/BasicShapes/Cylinder.Cylinder", (200, 200, 72), (1.9, 1.9, 0.10), blue)
for start_label, start_location, start_yaw in [
    ("PlayerStart_Ring", (-200, -200, 150), 45),
    ("PlayerStart_Ring_P2", (200, 200, 150), 225),
]:
    start = get_actor(start_label)
    if start:
        start.set_actor_location(unreal.Vector(*start_location), False, True)
        start.set_actor_rotation(unreal.Rotator(0, start_yaw, 0), False)
protected = {
    "ArenaPlatform",
    "ArenaPlatform_Collider",
    "ArenaRim",
    "ArenaOuterBase",
    "ArenaStartPad_P1",
    "ArenaStartPad_P2",
    "Sweeper_Low_Instance",
    "Sweeper_Mid_Instance",
    "Sweeper_High_Instance",
    "ArenaBackdrop",
}
for actor in unreal.EditorLevelLibrary.get_all_level_actors():
    if actor.get_actor_label() in protected or actor.get_actor_label().startswith("ArenaBumper_"):
        continue
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component:
        if not component.get_material(0):
            component.set_material(0, yellow)
        component.set_editor_property("cast_shadow", True)

ensure_backdrop(navy)
ensure_light("Arena_Fill", unreal.PointLight, (0, -500, 1000), (0, 0, 0), 260.0, False, (255, 255, 255, 255))
ensure_light("Arena_Fill_Directional", unreal.DirectionalLight, (0, -400, 900), (-55, -35, 0), 0.85, False, (255, 255, 255, 255))
ensure_light("Arena_RimLight", unreal.PointLight, (0, -850, 520), (0, 0, 0), 260.0, False, (255, 255, 255, 255))

for actor in list(unreal.EditorLevelLibrary.get_all_level_actors()):
    if actor.get_actor_label().startswith("OuterAccent_"):
        unreal.EditorLevelLibrary.destroy_actor(actor)
# Keep the decorative spheres in a separate perimeter band. They are visual
# markers only and must stay well outside the ring's playable deck and spawn
# envelopes.
decoration_radius = 1050.0
for index in range(8):
    angle = math.radians(index * 45.0)
    ensure_mesh(
        "ArenaBumper_{:02d}".format(index),
        "/Engine/BasicShapes/Sphere.Sphere",
        (decoration_radius * math.cos(angle), decoration_radius * math.sin(angle), 260.0),
        (0.62, 0.62, 0.62),
        yellow,
    )

for actor in unreal.EditorLevelLibrary.get_all_level_actors():
    label = actor.get_actor_label()
    unreal.log("[MutualNoYield][VISUALS] actor=" + label + " loc=" + str(actor.get_actor_location()))
    if label == "Arena_Sun":
        component = actor.get_component_by_class(unreal.DirectionalLightComponent)
        if component:
            component.set_editor_property("intensity", 1.0)
            component.set_editor_property("light_color", unreal.Color(255, 255, 255, 255))
            component.set_editor_property("cast_shadows", True)
    elif label == "Arena_Sky":
        component = actor.get_component_by_class(unreal.SkyLightComponent)
        if component:
            component.set_editor_property("intensity", 1.5)
    elif label == "Arena_PostProcess":
        try:
            actor.set_editor_property("unbound", False)
            settings = actor.get_editor_property("settings")
            settings.set_editor_property("override_auto_exposure_method", False)
            settings.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM)
            settings.set_editor_property("override_auto_exposure_bias", False)
            settings.set_editor_property("override_color_saturation", False)
            settings.set_editor_property("exposure_compensation", 0.5)
            settings.set_editor_property("ambient_occlusion_intensity", 1.3)
            settings.set_editor_property("ambient_occlusion_radius", 180.0)
            actor.set_editor_property("settings", settings)
        except Exception:
            pass

level_editor.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
unreal.log("[MutualNoYield][VISUALS] arena materials, lights, and backdrop saved")
