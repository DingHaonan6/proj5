import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
OUTPUT_DIR = unreal.Paths.project_saved_dir()
OUTPUT_NAME = "ArenaPreview.png"


def fail(message):
    unreal.log_error("[MutualNoYield][CAPTURE] " + message)
    raise RuntimeError(message)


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

render_target = unreal.RenderingLibrary.create_render_target2d(
    world,
    1280,
    720,
    unreal.TextureRenderTargetFormat.RTF_RGBA8,
)
if not render_target:
    fail("could not create render target")

light = unreal.EditorLevelLibrary.spawn_actor_from_class(
    unreal.DirectionalLight,
    unreal.Vector(0, -400, 900),
    unreal.Rotator(-55, -35, 0),
)
if light:
    light_component = light.get_component_by_class(unreal.DirectionalLightComponent)
    if light_component:
        light_component.set_editor_property("intensity", 8.0)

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
component.capture_scene()

unreal.RenderingLibrary.export_render_target(world, render_target, OUTPUT_DIR, OUTPUT_NAME)
unreal.log("[MutualNoYield][CAPTURE] exported " + OUTPUT_DIR + "/" + OUTPUT_NAME)
