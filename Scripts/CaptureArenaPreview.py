import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
OUTPUT_DIR = unreal.Paths.project_saved_dir()
OUTPUT_NAME = "ArenaPreview.png"
MATERIAL_DIR = "/Game/MutualNoYield/Materials"


def fail(message):
    unreal.log_error("[MutualNoYield][CAPTURE] " + message)
    raise RuntimeError(message)


def find_actor(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def make_lit_material(name, color):
    path = MATERIAL_DIR + "/" + name
    existing = unreal.load_asset(path)
    if existing:
        material = existing
    else:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        material = tools.create_asset(name, MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    expression = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, -300, 0
    )
    expression.constant = unreal.LinearColor(color[0], color[1], color[2], 1.0)
    unreal.MaterialEditingLibrary.connect_material_property(expression, "", unreal.MaterialProperty.MP_BASE_COLOR)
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
    except Exception as error:
        unreal.log_warning("[MutualNoYield][CAPTURE] default lit shading model fallback: " + str(error))
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


def make_emissive_material(name, color):
    path = MATERIAL_DIR + "/" + name
    material = unreal.load_asset(path)
    if not material:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        material = tools.create_asset(name, MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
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


def assign_material(label, material):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() != label:
            continue
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component:
            component.set_material(0, material)
        return


def spawn_preview_bean(label, location, material):
    mesh = unreal.load_asset("/Engine/BasicShapes/Capsule.Capsule")
    if not mesh:
        mesh = unreal.load_asset("/Engine/BasicShapes/Sphere.Sphere")
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(location[0], location[1], location[2]),
        unreal.Rotator(0, 0, 0),
    )
    actor.set_actor_label(label)
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_editor_property("relative_scale3d", unreal.Vector(0.7, 0.7, 1.05))
    component.set_editor_property("cast_shadow", True)
    component.set_material(0, material)
    return actor


level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH):
    fail("could not load map")

world = unreal.EditorLevelLibrary.get_editor_world()
if not world:
    fail("could not get editor world")

actors = unreal.EditorLevelLibrary.get_all_level_actors()
unreal.log("[MutualNoYield][CAPTURE] actor_count=" + str(len(actors)))
for actor in actors:
    label = actor.get_actor_label()
    if "PlayerStart" in label or "Sweeper" in label or "Platform" in label or "Collider" in label:
        unreal.log("[MutualNoYield][CAPTURE] actor=" + label + " loc=" + str(actor.get_actor_location()))
    if label == "Arena_Sun":
        sun_component = actor.get_component_by_class(unreal.DirectionalLightComponent)
        if sun_component:
            sun_component.set_editor_property("intensity", 1.0)
            sun_component.set_editor_property("cast_shadows", False)
    if label == "Arena_Sky":
        sky_component = actor.get_component_by_class(unreal.SkyLightComponent)
        if sky_component:
            sky_component.set_editor_property("intensity", 1.5)
    if label == "Arena_PostProcess":
        try:
            settings = actor.get_editor_property("settings")
            settings.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM)
            settings.set_editor_property("exposure_compensation", 0.5)
            actor.set_editor_property("settings", settings)
        except Exception as error:
            unreal.log_warning("[MutualNoYield][CAPTURE] exposure tuning fallback: " + str(error))

render_target = unreal.RenderingLibrary.create_render_target2d(
    world,
    1280,
    720,
    unreal.TextureRenderTargetFormat.RTF_RGBA8,
)
if not render_target:
    fail("could not create render target")

light = find_actor("Arena_Fill_Directional")
if light:
    light_component = light.get_component_by_class(unreal.DirectionalLightComponent)
    if light_component:
        light_component.set_editor_property("intensity", 1.2)
        light_component.set_editor_property("cast_shadows", False)

fill = find_actor("Arena_Fill")
if fill:
    fill_component = fill.get_component_by_class(unreal.PointLightComponent)
    if fill_component:
        fill_component.set_editor_property("intensity", 420.0)
        fill_component.set_editor_property("attenuation_radius", 2600.0)
        fill_component.set_editor_property("cast_shadows", False)

preview_cyan = make_lit_material("M_PreviewReadableCyan", (0.02, 0.70, 0.88))
preview_edge = make_lit_material("M_PreviewReadableEdge", (0.02, 0.16, 0.32))
preview_orange = make_lit_material("M_PreviewReadableOrange", (1.0, 0.18, 0.02))
preview_purple = make_lit_material("M_PreviewReadablePurple", (0.42, 0.05, 1.0))
preview_yellow = make_lit_material("M_PreviewReadableYellow", (1.0, 0.82, 0.02))
red_material = make_lit_material("M_PlayerReadableRed", (0.95, 0.02, 0.08))
blue_material = make_lit_material("M_PlayerReadableBlue", (0.02, 0.20, 1.0))
assign_material("ArenaPlatform", preview_cyan)
assign_material("ArenaPlatform_Collider", preview_edge)
assign_material("ArenaRim", preview_purple)
assign_material("Sweeper_Low_Instance", preview_orange)
assign_material("Sweeper_High_Instance", preview_purple)
protected_labels = {
    "ArenaPlatform",
    "ArenaPlatform_Collider",
    "ArenaRim",
    "ArenaOuterBase",
    "ArenaStartPad_P1",
    "ArenaStartPad_P2",
    "Sweeper_Low_Instance",
    "Sweeper_High_Instance",
    "ArenaBackdrop",
}
for actor in unreal.EditorLevelLibrary.get_all_level_actors():
    if actor.get_actor_label() in protected_labels:
        continue
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component:
        # The map's floating accent meshes become flat yellow markers in the
        # preview, so they do not introduce black lighting artifacts.
        component.set_material(0, preview_yellow)
        component.set_editor_property("cast_shadow", True)
spawn_preview_bean("Preview_P1_Red", (-140, -190, 150), red_material)
spawn_preview_bean("Preview_P2_Blue", (140, 190, 150), blue_material)

backdrop = find_actor("ArenaBackdrop")
if not backdrop:
    backdrop = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(0, 900, 520),
        unreal.Rotator(0, 0, 0),
    )
if backdrop:
    if backdrop.get_actor_label() == "None":
        backdrop.set_actor_label("ArenaBackdrop")
    backdrop_component = backdrop.static_mesh_component
    backdrop_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"))
    backdrop_component.set_editor_property("relative_scale3d", unreal.Vector(42.0, 0.2, 28.0))
    backdrop_component.set_editor_property("cast_shadow", False)
    backdrop_component.set_material(0, make_emissive_material("M_PreviewBackdrop", (0.028, 0.075, 0.24)))

capture_class = unreal.SceneCapture2D
capture = unreal.EditorLevelLibrary.spawn_actor_from_class(
    capture_class,
    unreal.Vector(0, -1150, 760),
    unreal.MathLibrary.find_look_at_rotation(
        unreal.Vector(0, -1150, 760),
        unreal.Vector(0, 0, 100),
    ),
)
if not capture:
    fail("could not spawn SceneCapture2D")

unreal.log("[MutualNoYield][CAPTURE] capture_loc=" + str(capture.get_actor_location()))
unreal.log("[MutualNoYield][CAPTURE] capture_rot=" + str(capture.get_actor_rotation()))

component = capture.capture_component2d
component.texture_target = render_target
component.fov_angle = 62.0
try:
    component.capture_source = unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR
except Exception as error:
    unreal.log_warning("[MutualNoYield][CAPTURE] final color capture fallback: " + str(error))
component.capture_scene()

unreal.RenderingLibrary.export_render_target(world, render_target, OUTPUT_DIR, OUTPUT_NAME)
unreal.log("[MutualNoYield][CAPTURE] exported " + OUTPUT_DIR + "/" + OUTPUT_NAME)
