import math
import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
MATERIAL_DIR = "/Game/MutualNoYield/Materials"


def get_actor(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def make_lit_material(name, color, metallic=0.08, roughness_value=0.32):
    """Rebuild the small procedural material so the visual pass is deterministic.

    Older runs could leave an unlit asset with the same name.  Returning early
    for an existing asset made later captures inherit that flat material.  The
    materials are tiny and cheap to rebuild, so always replacing their graph is
    safer and keeps the arena readable under the current light rig.
    """
    path = MATERIAL_DIR + "/" + name
    material = unreal.load_asset(path)
    if not material:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        material = tools.create_asset(name, MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if not material:
        return None
    unreal.MaterialEditingLibrary.delete_all_material_expressions(material)
    base = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, -300, 0
    )
    base.constant = unreal.LinearColor(color[0], color[1], color[2], 1.0)
    unreal.MaterialEditingLibrary.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    roughness = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -300, 100
    )
    roughness.r = roughness_value
    unreal.MaterialEditingLibrary.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)
    specular = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -300, 140
    )
    specular.r = 0.52
    unreal.MaterialEditingLibrary.connect_material_property(specular, "", unreal.MaterialProperty.MP_SPECULAR)
    metallic_expression = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -300, 180
    )
    metallic_expression.r = metallic
    unreal.MaterialEditingLibrary.connect_material_property(
        metallic_expression, "", unreal.MaterialProperty.MP_METALLIC
    )
    # A restrained clear coat provides the soft toy-like highlight expected on
    # the bean shells and sweepers without turning the whole arena into chrome.
    try:
        clear_coat = unreal.MaterialEditingLibrary.create_material_expression(
            material, unreal.MaterialExpressionConstant, -300, 220
        )
        clear_coat.r = 0.22
        unreal.MaterialEditingLibrary.connect_material_property(
            clear_coat, "", unreal.MaterialProperty.MP_CLEAR_COAT
        )
        clear_coat_roughness = unreal.MaterialEditingLibrary.create_material_expression(
            material, unreal.MaterialExpressionConstant, -300, 260
        )
        clear_coat_roughness.r = 0.18
        unreal.MaterialEditingLibrary.connect_material_property(
            clear_coat_roughness, "", unreal.MaterialProperty.MP_CLEAR_COAT_ROUGHNESS
        )
    except Exception as error:
        unreal.log_warning("[MutualNoYield][VISUALS] clear coat property unavailable: " + str(error))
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
    if not material:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        material = tools.create_asset(name, MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if not material:
        return None
    # Rebuild this graph on every visual pass so an older lit asset cannot
    # leave the capture horizon black.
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
        # Always replace the template material.  Keeping an existing template
        # slot was the reason the saved map could still render as a flat blue
        # slice after this visual pass had run.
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
    component.set_material(0, material)
    return actor


def ensure_backdrop(material):
    actor = get_actor("ArenaBackdrop")
    if not actor:
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(0, 350, 700),
            unreal.Rotator(0, 0, 0),
        )
        actor.set_actor_label("ArenaBackdrop")
    else:
        actor.set_actor_location(unreal.Vector(0, 350, 700), False, True)
    component = actor.static_mesh_component
    component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"))
    component.set_editor_property("relative_scale3d", unreal.Vector(42.0, 0.2, 20.0))
    component.set_editor_property("cast_shadow", False)
    component.set_editor_property("visible", True)
    component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    component.set_collision_profile_name("NoCollision")
    component.set_material(0, material)
    actor.set_actor_hidden_in_game(False)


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

cyan = make_lit_material("M_PreviewReadableCyan", (0.02, 0.70, 0.88), metallic=0.04, roughness_value=0.30)
edge = make_lit_material("M_PreviewReadableEdge", (0.02, 0.16, 0.32), metallic=0.18, roughness_value=0.26)
orange = make_lit_material("M_PreviewReadableOrange", (1.0, 0.18, 0.02), metallic=0.06, roughness_value=0.28)
purple = make_lit_material("M_PreviewReadablePurple", (0.42, 0.05, 1.0), metallic=0.08, roughness_value=0.30)
yellow = make_lit_material("M_PreviewReadableYellow", (1.0, 0.82, 0.02), metallic=0.04, roughness_value=0.28)
red = make_lit_material("M_PlayerReadableRed", (0.95, 0.02, 0.08), metallic=0.05, roughness_value=0.25)
blue = make_lit_material("M_PlayerReadableBlue", (0.02, 0.20, 1.0), metallic=0.05, roughness_value=0.25)
# A readable indigo backdrop gives depth while preserving the red/blue team
# colors.  The previous navy was nearly black in the scene capture, so the
# horizon disappeared behind the ring.
navy = make_emissive_material("M_PreviewBackdrop", (0.10, 0.16, 0.36))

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
            # Keep the gameplay-approved sweepers thick and long.  This script
            # may run after the collision installer, so it must not silently
            # restore the old thin visual-only dimensions.
            sweeper_component.set_editor_property("relative_scale3d", unreal.Vector(10.2, 0.26, 0.26))
# Keep the lower accent under the expanded 700 cm playable disk.  A smaller
# base exposed a dark gap around the rim from the oblique camera.
ensure_mesh("ArenaOuterBase", "/Engine/BasicShapes/Cylinder.Cylinder", (0, 0, 8), (15.6, 15.6, 0.14), purple)
# A broad, non-colliding world plate gives the oblique camera a readable
# horizon and color separation when a bean falls off the ring.  It is placed
# well below the kill zone, so it cannot prevent elimination or catch players.
ensure_mesh("ArenaWorldBase", "/Engine/BasicShapes/Cylinder.Cylinder", (0, 0, -180), (30.0, 30.0, 0.36), navy)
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
    "ArenaWorldBase",
    "ArenaSkyBeacon_00",
    "ArenaSkyBeacon_01",
    "ArenaSkyBeacon_02",
    "ArenaSkyBeacon_03",
    "ArenaSkyBeacon_04",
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
        component.set_material(0, yellow)
        component.set_editor_property("cast_shadow", True)

ensure_backdrop(navy)
ensure_light("Arena_Fill", unreal.PointLight, (0, -500, 1000), (0, 0, 0), 1400.0, False, (255, 248, 238, 255))
ensure_light("Arena_Fill_Directional", unreal.DirectionalLight, (0, -400, 900), (-55, -35, 0), 1.25, False, (255, 248, 230, 255))
ensure_light("Arena_RimLight", unreal.PointLight, (0, -850, 520), (0, 0, 0), 1100.0, False, (120, 190, 255, 255))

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

# Readable silhouettes in the horizon give the camera a sense of place beyond
# the playable disk. These markers stay far outside both spawn envelopes.
for label, location, scale, material in [
    ("ArenaSkyBeacon_00", (-820, 680, 430), (1.45, 1.45, 1.45), purple),
    ("ArenaSkyBeacon_01", (820, 700, 520), (1.70, 1.70, 1.70), blue),
    ("ArenaSkyBeacon_02", (-560, 880, 760), (1.10, 1.10, 1.10), yellow),
    ("ArenaSkyBeacon_03", (560, 900, 680), (1.25, 1.25, 1.25), orange),
    ("ArenaSkyBeacon_04", (0, 1050, 980), (1.00, 1.00, 1.00), cyan),
]:
    ensure_mesh(label, "/Engine/BasicShapes/Sphere.Sphere", location, scale, material)

for actor in unreal.EditorLevelLibrary.get_all_level_actors():
    label = actor.get_actor_label()
    unreal.log("[MutualNoYield][VISUALS] actor=" + label + " loc=" + str(actor.get_actor_location()))
    if label == "Arena_Sun":
        component = actor.get_component_by_class(unreal.DirectionalLightComponent)
        if component:
            component.set_editor_property("intensity", 4.0)
            component.set_editor_property("light_color", unreal.Color(255, 215, 185, 255))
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