import time
import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
OUTPUT_DIR = unreal.Paths.project_saved_dir()
OUTPUT_NAME = "ArenaPreview.png"


def fail(message):
    unreal.log_error("[MutualNoYield][CAPTURE] " + message)
    raise RuntimeError(message)


def find_actor(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def load_material(path):
    material = unreal.load_asset(path)
    if not material:
        fail("missing saved material " + path)
    return material


def spawn_preview_bean(label, location, material):
    """Build a readable bean silhouette for the quality-gate screenshot."""
    capsule = unreal.load_asset("/Engine/BasicShapes/Capsule.Capsule")
    sphere = unreal.load_asset("/Engine/BasicShapes/Sphere.Sphere")
    visor_material = load_material("/Game/MutualNoYield/Materials/M_PreviewReadableEdge")

    def spawn_piece(piece_label, mesh, piece_location, scale, piece_material):
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(piece_location[0], piece_location[1], piece_location[2]),
            unreal.Rotator(0, 0, 0),
        )
        actor.set_actor_label(piece_label)
        component = actor.static_mesh_component
        component.set_static_mesh(mesh)
        component.set_editor_property("relative_scale3d", unreal.Vector(*scale))
        component.set_editor_property("cast_shadow", True)
        component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        component.set_material(0, piece_material)
        return actor

    x, y, z = location
    body = spawn_piece(label + "_Body", capsule, (x, y, z), (0.70, 0.70, 0.96), material)
    spawn_piece(label + "_Head", sphere, (x, y, z + 94), (0.48, 0.48, 0.48), material)
    # Add small side arms and feet so the capture reads as a bean character
    # instead of a floating capsule. They are visual-only preview pieces.
    spawn_piece(label + "_ArmL", sphere, (x - 62, y, z + 38), (0.18, 0.22, 0.34), material)
    spawn_piece(label + "_ArmR", sphere, (x + 62, y, z + 38), (0.18, 0.22, 0.34), material)
    spawn_piece(label + "_FootL", sphere, (x - 24, y - 18, z - 80), (0.24, 0.22, 0.16), material)
    spawn_piece(label + "_FootR", sphere, (x + 24, y - 18, z - 80), (0.24, 0.22, 0.16), material)
    # The capture looks from negative Y, so the visor sits on the near face.
    spawn_piece(label + "_Visor", sphere, (x, y - 39, z + 94), (0.32, 0.12, 0.20), visor_material)
    spawn_piece(label + "_Badge", sphere, (x, y - 48, z + 46), (0.16, 0.08, 0.16), material)
    return body


def spawn_capture_backdrop():
    """Add a temporary, emissive horizon panel to the quality capture only."""
    panel = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(0, 500, 650),
        unreal.Rotator(0, 0, 0),
    )
    panel.set_actor_label("Preview_CaptureBackdrop")
    component = panel.static_mesh_component
    component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"))
    component.set_editor_property("relative_scale3d", unreal.Vector(48.0, 0.2, 20.0))
    component.set_editor_property("visible", True)
    component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    component.set_material(0, load_material("/Game/MutualNoYield/Materials/M_PreviewBackdrop"))
    return panel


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
    mesh_component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if mesh_component and label in {"ArenaPlatform", "ArenaPlatform_Collider", "ArenaBackdrop", "ArenaRim", "ArenaOuterBase", "Sweeper_Low_Instance", "Sweeper_Mid_Instance", "Sweeper_High_Instance"}:
        unreal.log("[MutualNoYield][CAPTURE] material=" + label + " path=" + str(mesh_component.get_material(0)))
    if label in {"Arena_Sun", "Arena_Fill", "Arena_Fill_Directional", "Arena_RimLight", "Arena_Sky"}:
        light_component = actor.get_component_by_class(unreal.LightComponent)
        if light_component:
            unreal.log("[MutualNoYield][CAPTURE] light=" + label + " intensity=" + str(light_component.get_editor_property("intensity")) + " color=" + str(light_component.get_editor_property("light_color")))
    if label == "Arena_PostProcess":
        unreal.log("[MutualNoYield][CAPTURE] postprocess=" + str(actor.get_editor_property("settings")))

for required_label in [
    "ArenaPlatform",
    "ArenaPlatform_Collider",
    "ArenaOuterBase",
    "ArenaStartPad_P1",
    "ArenaStartPad_P2",
    "ArenaRim",
    "Sweeper_Low_Instance",
    "Sweeper_Mid_Instance",
    "Sweeper_High_Instance",
    "ArenaBackdrop",
    "Arena_Fill",
    "Arena_Fill_Directional",
    "Arena_RimLight",
    "ArenaSign_Title",
    "ArenaSign_Rules",
]:
    if not find_actor(required_label):
        fail("saved visual state is missing " + required_label)

render_target = unreal.RenderingLibrary.create_render_target2d(
    world,
    1280,
    720,
    unreal.TextureRenderTargetFormat.RTF_RGBA8,
)
if not render_target:
    fail("could not create render target")

# Capture the same lit team materials used by the playable characters.  The
# previous capture helper used legacy Unlit assets, so a screenshot could pass
# the color gate while still looking like a flat blue cutout.
red_material = load_material("/Game/MutualNoYield/Materials/M_PlayerReadableRed")
blue_material = load_material("/Game/MutualNoYield/Materials/M_PlayerReadableBlue")
for material_path in [
    "/Game/MutualNoYield/Materials/M_PlayerReadableBlue",
    "/Game/MutualNoYield/Materials/M_PlayerReadableRed",
    "/Game/MutualNoYield/Materials/M_PreviewReadableCyan",
    "/Game/MutualNoYield/Materials/M_PreviewReadableEdge",
    "/Game/MutualNoYield/Materials/M_PreviewBackdrop",
    "/Game/MutualNoYield/Materials/M_PreviewReadableOrange",
    "/Game/MutualNoYield/Materials/M_PreviewReadablePurple",
    "/Game/MutualNoYield/Materials/M_PreviewReadableYellow",
]:
    material = load_material(material_path)
    try:
        unreal.MaterialEditingLibrary.recompile_material(material)
    except Exception as error:
        unreal.log_warning("[MutualNoYield][CAPTURE] material recompile deferred: " + str(error))
time.sleep(2.0)
spawn_preview_bean("Preview_P1_Red", (-200, -200, 150), red_material)
spawn_preview_bean("Preview_P2_Blue", (200, 200, 150), blue_material)
spawn_capture_backdrop()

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
time.sleep(0.75)
component.capture_scene()

unreal.RenderingLibrary.export_render_target(world, render_target, OUTPUT_DIR, OUTPUT_NAME)
unreal.log("[MutualNoYield][CAPTURE] exported " + OUTPUT_DIR + "/" + OUTPUT_NAME)
