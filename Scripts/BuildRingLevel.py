import math
import unreal


PROJECT_ROOT = "/Game/MutualNoYield"
MAP_PATH = PROJECT_ROOT + "/Maps/Lvl_Ring3D"
MATERIAL_PATH = PROJECT_ROOT + "/Materials"


def log(message):
    unreal.log("[MutualNoYield] " + str(message))


def load_mesh(path):
    mesh = unreal.load_asset(path)
    if not mesh:
        unreal.log_warning("[MutualNoYield] Could not load mesh " + path)
    return mesh


def make_material(name, color, metallic=0.0, roughness=0.55):
    path = MATERIAL_PATH + "/" + name
    existing = unreal.load_asset(path)
    if existing:
        return existing

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    factory = unreal.MaterialFactoryNew()
    material = tools.create_asset(name, MATERIAL_PATH, unreal.Material, factory)
    if not material:
        return None

    color_expression = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, -300, 0
    )
    color_expression.constant = unreal.LinearColor(color[0], color[1], color[2], 1.0)
    unreal.MaterialEditingLibrary.connect_material_property(
        color_expression, "", unreal.MaterialProperty.MP_BASE_COLOR
    )

    metallic_expression = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -300, 120
    )
    metallic_expression.r = metallic
    unreal.MaterialEditingLibrary.connect_material_property(
        metallic_expression, "", unreal.MaterialProperty.MP_METALLIC
    )

    roughness_expression = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -300, 240
    )
    roughness_expression.r = roughness
    unreal.MaterialEditingLibrary.connect_material_property(
        roughness_expression, "", unreal.MaterialProperty.MP_ROUGHNESS
    )
    try:
        unreal.MaterialEditingLibrary.recompile_material(material)
    except Exception as error:
        log("Material compile deferred to the normal editor: " + str(error))
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


def spawn_mesh(name, mesh, location, scale, rotation=None, material=None):
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(location[0], location[1], location[2]),
        unreal.Rotator(0, 0, 0) if rotation is None else unreal.Rotator(
            rotation[0], rotation[1], rotation[2]
        ),
    )
    actor.set_actor_label(name)
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_editor_property(
        "relative_scale3d", unreal.Vector(scale[0], scale[1], scale[2])
    )
    if material:
        component.set_material(0, material)
    return actor


def spawn_sweeper(name, mesh, material, height, length, inner_radius, rotation_rate):
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(0, 0, height),
        unreal.Rotator(0, 0, 0),
    )
    actor.set_actor_label(name)
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_editor_property(
        "relative_location",
        unreal.Vector(inner_radius + length * 0.5, 0, 0),
    )
    component.set_editor_property(
        "relative_scale3d",
        unreal.Vector(length / 100.0, 0.14, 0.14),
    )
    if material:
        component.set_material(0, material)

    try:
        rotator = unreal.new_object(
            unreal.RotatingMovementComponent,
            actor,
            name=name + "_Rotor",
        )
        actor.add_instance_component(rotator)
        rotator.register_component()
        rotator.set_editor_property(
            "rotation_rate",
            unreal.Rotator(0, 0, rotation_rate),
        )
    except Exception as error:
        log("RotatingMovementComponent could not be added: " + str(error))
    return actor


def build_level():
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not level_editor.new_level(MAP_PATH, False):
        log("Could not create level " + MAP_PATH)
        return

    cube = load_mesh("/Engine/BasicShapes/Cube.Cube")
    cylinder = load_mesh("/Engine/BasicShapes/Cylinder.Cylinder")
    sphere = load_mesh("/Engine/BasicShapes/Sphere.Sphere")

    ring_material = make_material("M_RingTeal", (0.05, 0.42, 0.48), 0.1, 0.36)
    rim_material = make_material("M_RimPurple", (0.22, 0.08, 0.55), 0.15, 0.4)
    pit_material = make_material("M_Pit", (0.015, 0.01, 0.03), 0.0, 0.82)
    low_material = make_material("M_LowSweeper", (1.0, 0.25, 0.03), 0.2, 0.3)
    high_material = make_material("M_HighSweeper", (0.08, 0.75, 1.0), 0.2, 0.3)
    accent_material = make_material("M_Accent", (0.85, 0.92, 0.1), 0.05, 0.32)

    outer_radius = 760.0
    inner_radius = 300.0
    mid_radius = (outer_radius + inner_radius) * 0.5
    deck_width = outer_radius - inner_radius + 56.0
    segment_count = 64

    for index in range(segment_count):
        angle = (math.pi * 2.0 * index) / segment_count
        wave = math.sin(angle * 3.0 + 0.4) * 34.0
        radius = mid_radius + wave
        z = 62.0 + math.sin(angle * 3.0 + 0.2) * 18.0
        x = math.cos(angle) * radius
        y = math.sin(angle) * radius
        yaw = math.degrees(angle) + 90.0
        dz_dangle = 18.0 * 3.0 * math.cos(angle * 3.0 + 0.2)
        pitch = math.degrees(math.atan2(dz_dangle, mid_radius))
        spawn_mesh(
            "RingDeck_{:02d}".format(index),
            cube,
            (x, y, z),
            (1.08, deck_width / 100.0, 0.28),
            (pitch, yaw, 0),
            ring_material,
        )

        inner_edge_radius = radius - deck_width * 0.5 + 20.0
        ix = math.cos(angle) * inner_edge_radius
        iy = math.sin(angle) * inner_edge_radius
        spawn_mesh(
            "RingInnerEdge_{:02d}".format(index),
            cube,
            (ix, iy, z + 18.0),
            (1.08, 0.12, 0.12),
            (pitch, yaw, 0),
            rim_material,
        )

    spawn_mesh(
        "Pit",
        cylinder,
        (0, 0, -160),
        (6.4, 6.4, 0.3),
        (0, 0, 0),
        pit_material,
    )

    spawn_sweeper(
        "Sweeper_Low",
        cube,
        low_material,
        170.0,
        850.0,
        inner_radius,
        52.0,
    )
    spawn_sweeper(
        "Sweeper_High",
        cube,
        high_material,
        420.0,
        850.0,
        inner_radius,
        -38.0,
    )

    for index in range(8):
        angle = (math.pi * 2.0 * index) / 8.0
        x = math.cos(angle) * (outer_radius + 140.0)
        y = math.sin(angle) * (outer_radius + 140.0)
        spawn_mesh(
            "OuterAccent_{:02d}".format(index),
            sphere,
            (x, y, 150.0),
            (0.55, 0.55, 0.55),
            (0, 0, 0),
            accent_material,
        )

    spawn_point = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.PlayerStart,
        unreal.Vector(0, -650, 235),
        unreal.Rotator(0, 0, 0),
    )
    spawn_point.set_actor_label("PlayerStart_Ring")

    world = unreal.EditorLevelLibrary.get_editor_world()
    settings = world.get_world_settings()

    game_mode = unreal.load_class(
        None,
        "/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode.BP_ThirdPersonGameMode_C",
    )
    if game_mode:
        settings.set_editor_property("default_game_mode", game_mode)

    level_editor.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    unreal.EditorAssetLibrary.save_directory(PROJECT_ROOT)
    saved_actors = unreal.EditorLevelLibrary.get_all_level_actors()
    log("Saved actor count: " + str(len(saved_actors)))
    log("Ring level created at " + MAP_PATH)


build_level()
