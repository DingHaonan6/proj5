"""Export a readable UE scene preview with upright two-player display models.

The playable map uses BP_DuoCharacter. This capture uses simple rounded
primitive characters so the still image cannot be affected by CharacterMovement
or an animation state while the editor is warming up.
"""
import time
import unreal

MAP_PATH = '/Game/MutualNoYield/Maps/Lvl_Ring3D'
OUT_DIR = unreal.Paths.project_saved_dir()

def fail(message):
    unreal.log_error('[MutualNoYield][DUO_CAPTURE] ' + str(message))
    raise RuntimeError(message)

def log(message):
    unreal.log('[MutualNoYield][DUO_CAPTURE] ' + str(message))

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH):
    fail('could not load map')
world = unreal.EditorLevelLibrary.get_editor_world()

def ensure_preview_material(name, color):
    path = '/Game/MutualNoYield/Materials/' + name
    material = unreal.load_asset(path)
    if not material:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        material = tools.create_asset(name, '/Game/MutualNoYield/Materials', unreal.Material, unreal.MaterialFactoryNew())
        if not material:
            fail('could not create ' + name)
    # Rebuild the legacy display assets as lit materials.  The old helper used
    # Emissive/Unlit, which made the character preview look flat even though
    # the arena itself had been upgraded to a lit toy-like material pass.
    unreal.MaterialEditingLibrary.delete_all_material_expressions(material)
    base = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, -300, 0
    )
    base.constant = unreal.LinearColor(color[0], color[1], color[2], 1.0)
    unreal.MaterialEditingLibrary.connect_material_property(base, '', unreal.MaterialProperty.MP_BASE_COLOR)
    roughness = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -300, 100
    )
    roughness.r = 0.28
    unreal.MaterialEditingLibrary.connect_material_property(roughness, '', unreal.MaterialProperty.MP_ROUGHNESS)
    specular = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -300, 140
    )
    specular.r = 0.52
    unreal.MaterialEditingLibrary.connect_material_property(specular, '', unreal.MaterialProperty.MP_SPECULAR)
    try:
        material.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
        material.set_editor_property('blend_mode', unreal.BlendMode.BLEND_OPAQUE)
    except Exception:
        pass
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material

red = ensure_preview_material('M_DuoPreviewRed', (0.95, 0.015, 0.04))
blue = ensure_preview_material('M_DuoPreviewBlue', (0.02, 0.20, 0.95))
white = ensure_preview_material('M_DuoPreviewBadge', (0.95, 0.95, 0.95))
visor = ensure_preview_material('M_DuoPreviewVisor', (0.012, 0.018, 0.035))

spawned = []

# Remove any preview pieces left by an interrupted editor capture before
# spawning the current set. This prevents stale default-material actors from
# being mistaken for the current team models.
for old_actor in list(unreal.EditorLevelLibrary.get_all_level_actors()):
    if old_actor.get_actor_label().startswith(('Preview_', 'P1_RED_', 'P2_BLUE_')):
        old_actor.destroy_actor()

def make_piece(label, mesh_path, location, scale, material):
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor, unreal.Vector(*location), unreal.Rotator(0, 0, 0)
    )
    if not actor:
        fail('could not spawn ' + label)
    actor.set_actor_label(label)
    component = actor.static_mesh_component
    component.set_static_mesh(unreal.load_asset(mesh_path))
    component.set_editor_property('relative_scale3d', unreal.Vector(*scale))
    component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    component.set_collision_profile_name('NoCollision')
    component.set_material(0, material)
    log(label + ' material=' + str(component.get_material(0).get_path_name() if component.get_material(0) else 'None'))
    spawned.append(actor)
    return actor

# Rounded upright display characters. The same team colors are used by the
# in-game color director, while these pieces remain independent of animation.
for team, x, y, material in [('P1_RED', -220, -210, red), ('P2_BLUE', 220, -210, blue)]:
    make_piece(team + '_Body', '/Engine/BasicShapes/Cylinder.Cylinder', (x, y, 160), (0.48, 0.48, 0.88), material)
    make_piece(team + '_Head', '/Engine/BasicShapes/Sphere.Sphere', (x, y, 255), (0.54, 0.54, 0.54), material)
    # Keep the display silhouette closer to the rounded bean proportions used
    # by the arena capture while retaining simple primitive geometry.
    make_piece(team + '_ArmL', '/Engine/BasicShapes/Sphere.Sphere', (x, y - 58, 184), (0.16, 0.18, 0.34), material)
    make_piece(team + '_ArmR', '/Engine/BasicShapes/Sphere.Sphere', (x, y + 58, 184), (0.16, 0.18, 0.34), material)
    make_piece(team + '_Visor', '/Engine/BasicShapes/Sphere.Sphere', (x, y - 46, 260), (0.28, 0.08, 0.16), visor)
    make_piece(team + '_Badge', '/Engine/BasicShapes/Cylinder.Cylinder', (x, y - 46, 168), (0.22, 0.08, 0.22), white)
    make_piece(team + '_FootL', '/Engine/BasicShapes.Sphere.Sphere', (x - 24, y - 4, 82), (0.20, 0.20, 0.20), material)
    make_piece(team + '_FootR', '/Engine/BasicShapes.Sphere.Sphere', (x + 24, y - 4, 82), (0.20, 0.20, 0.20), material)

# The arena's authored lights are reused here so the capture matches gameplay.

render_target = unreal.RenderingLibrary.create_render_target2d(
    world, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8
)
if not render_target:
    fail('could not create render target')
capture = unreal.EditorLevelLibrary.spawn_actor_from_class(
    unreal.SceneCapture2D,
    unreal.Vector(0, -1150, 760),
    unreal.MathLibrary.find_look_at_rotation(
        unreal.Vector(0, -1150, 760), unreal.Vector(0, 0, 135)
    ),
)
if not capture:
    fail('could not spawn capture')
capture_component = capture.capture_component2d
capture_component.texture_target = render_target
capture_component.fov_angle = 62.0
try:
    capture_component.capture_source = unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR
except Exception:
    pass
time.sleep(1.5)
capture_component.capture_scene()
time.sleep(0.75)
capture_component.capture_scene()
unreal.RenderingLibrary.export_render_target(world, render_target, OUT_DIR, 'DuoPreview.png')
log('exported ' + OUT_DIR + '/DuoPreview.png')
for actor in spawned + [capture]:
    actor.destroy_actor()
log('duo preview actors cleaned up')
