import math
import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
RING_MATERIAL = "/Game/MutualNoYield/Materials/M_RingTeal"
RIM_MATERIAL = "/Game/MutualNoYield/Materials/M_RimPurple"


def log(message):
    unreal.log("[MutualNoYield] " + str(message))


def destroy_old_ring():
    for actor in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        label = actor.get_actor_label()
        if (
            label.startswith("RingSegment_")
            or label.startswith("InnerRim_")
            or label.startswith("RingDeck_")
            or label.startswith("RingInnerEdge_")
        ):
            unreal.EditorLevelLibrary.destroy_actor(actor)


def spawn_segment(name, mesh, material, location, scale, rotation):
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(location[0], location[1], location[2]),
        unreal.Rotator(rotation[0], rotation[1], rotation[2]),
    )
    actor.set_actor_label(name)
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_editor_property(
        "relative_scale3d", unreal.Vector(scale[0], scale[1], scale[2])
    )
    component.set_material(0, material)
    return actor


def rebuild():
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not level_editor.load_level(MAP_PATH):
        log("Could not load " + MAP_PATH)
        return

    cube = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
    ring_material = unreal.load_asset(RING_MATERIAL)
    rim_material = unreal.load_asset(RIM_MATERIAL)
    destroy_old_ring()

    # A broad overlapping deck reads as one continuous ring instead of 36 dominoes.
    outer_radius = 760.0
    inner_radius = 300.0
    mid_radius = (outer_radius + inner_radius) * 0.5
    deck_width = outer_radius - inner_radius + 56.0
    segment_count = 64

    for index in range(segment_count):
        angle = (math.pi * 2.0 * index) / segment_count
        radial_wave = math.sin(angle * 3.0 + 0.4) * 34.0
        center_radius = mid_radius + radial_wave
        z = 62.0 + math.sin(angle * 3.0 + 0.2) * 18.0
        x = math.cos(angle) * center_radius
        y = math.sin(angle) * center_radius
        yaw = math.degrees(angle) + 90.0
        dz_dangle = 18.0 * 3.0 * math.cos(angle * 3.0 + 0.2)
        pitch = math.degrees(math.atan2(dz_dangle, mid_radius))
        spawn_segment(
            "RingDeck_{:02d}".format(index),
            cube,
            ring_material,
            (x, y, z),
            (1.08, deck_width / 100.0, 0.28),
            (pitch, yaw, 0),
        )

        # Low-profile purple edge markers keep the ring readable without a block wall.
        edge_radius = center_radius - deck_width * 0.5 + 20.0
        edge_x = math.cos(angle) * edge_radius
        edge_y = math.sin(angle) * edge_radius
        spawn_segment(
            "RingInnerEdge_{:02d}".format(index),
            cube,
            rim_material,
            (edge_x, edge_y, z + 18.0),
            (1.08, 0.12, 0.12),
            (pitch, yaw, 0),
        )

    level_editor.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    log("Continuous ring rebuilt with {} deck segments".format(segment_count))


rebuild()
