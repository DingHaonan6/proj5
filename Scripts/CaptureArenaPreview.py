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
    component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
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

for required_label in [
    "ArenaPlatform",
    "ArenaPlatform_Collider",
    "ArenaOuterBase",
    "ArenaStartPad_P1",
    "ArenaStartPad_P2",
    "ArenaRim",
    "Sweeper_Low_Instance",
    "Sweeper_High_Instance",
    "ArenaBackdrop",
    "Arena_Fill",
    "Arena_Fill_Directional",
    "Arena_RimLight",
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

red_material = load_material("/Game/MutualNoYield/Materials/M_PlayerReadableRed")
blue_material = load_material("/Game/MutualNoYield/Materials/M_PlayerReadableBlue")
spawn_preview_bean("Preview_P1_Red", (-140, -190, 150), red_material)
spawn_preview_bean("Preview_P2_Blue", (140, 190, 150), blue_material)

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
