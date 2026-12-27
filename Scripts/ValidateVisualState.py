import math
import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"


def fail(message):
    unreal.log_error("[MutualNoYield][VISUAL][FAIL] " + message)
    raise RuntimeError(message)


def find_actor(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH):
    fail("could not load arena map")

required = [
    "ArenaPlatform",
    "ArenaPlatform_Collider",
    "ArenaOuterBase",
    "ArenaStartPad_P1",
    "ArenaStartPad_P2",
    "ArenaRim",
    "Sweeper_Low_Instance",
    "Sweeper_High_Instance",
    "ArenaBackdrop",
    "ArenaWorldBase",
    "Arena_Sun",
    "Arena_Sky",
    "Arena_Fill",
    "Arena_Fill_Directional",
    "Arena_RimLight",
    "Sweeper_Mid_Instance",
    "ArenaSign_Title",
    "ArenaSign_Rules",
]
for label in required:
    if not find_actor(label):
        fail("missing saved visual actor " + label)

for label, expected_material in [
    ("ArenaPlatform", "M_PreviewReadableCyan"),
    ("ArenaPlatform_Collider", "M_PreviewReadableEdge"),
    ("ArenaOuterBase", "M_PreviewReadablePurple"),
    ("ArenaStartPad_P1", "M_PlayerReadableRed"),
    ("ArenaStartPad_P2", "M_PlayerReadableBlue"),
    ("ArenaRim", "M_PreviewReadablePurple"),
    ("Sweeper_Low_Instance", "M_PreviewReadableOrange"),
    ("Sweeper_Mid_Instance", "M_PreviewReadableYellow"),
    ("Sweeper_High_Instance", "M_PreviewReadablePurple"),
]:
    actor = find_actor(label)
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if not component:
        fail(label + " has no StaticMeshComponent")
    material = component.get_material(0)
    if not material or expected_material not in material.get_path_name():
        fail(label + " material mismatch")

start_locations = []
for label in ["PlayerStart_Ring", "PlayerStart_Ring_P2"]:
    start = find_actor(label)
    if not start:
        fail("missing " + label)
    start_locations.append(start.get_actor_location())

decorative_prefixes = ("OuterAccent_", "ArenaBumper_", "ArenaOuterBase", "ArenaStartPad_", "ArenaBackdrop")
for actor in unreal.EditorLevelLibrary.get_all_level_actors():
    label = actor.get_actor_label()
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if not component:
        continue

    # Decorative geometry must never enter the gameplay collision channel. This
    # catches a future asset replacement that silently restores BlockAll.
    if label.startswith(decorative_prefixes):
        collision = component.get_collision_enabled()
        if collision != unreal.CollisionEnabled.NO_COLLISION:
            fail(label + " must remain NoCollision")

    # Check the actual colliding bounds of every non-floor mesh against both
    # start envelopes. A center-point check misses long meshes that cross a
    # spawn point, which is how the old decorative balls caused false starts.
    if label in {
        "ArenaPlatform",
        "ArenaPlatform_Collider",
        "ArenaRim",
        "ArenaOuterBase",
        "ArenaStartPad_P1",
        "ArenaStartPad_P2",
        "ArenaBackdrop",
    }:
        continue
    if component.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION:
        continue
    try:
        bounds_origin, bounds_extent = actor.get_actor_bounds(True, False)
    except Exception:
        bounds_origin = actor.get_actor_location()
        bounds_extent = unreal.Vector(0.0, 0.0, 0.0)
    for start_location in start_locations:
        dx = max(abs(bounds_origin.x - start_location.x) - bounds_extent.x, 0.0)
        dy = max(abs(bounds_origin.y - start_location.y) - bounds_extent.y, 0.0)
        horizontal_gap = math.sqrt(dx * dx + dy * dy)
        vertical_gap = max(abs(bounds_origin.z - start_location.z) - bounds_extent.z, 0.0)
        if horizontal_gap < 140.0 and vertical_gap < 180.0:
            fail(
                label
                + " collides with a PlayerStart envelope at bounds origin="
                + str(bounds_origin)
                + " extent="
                + str(bounds_extent)
                + " horizontal_gap="
                + str(horizontal_gap)
                + " vertical_gap="
                + str(vertical_gap)
            )

unreal.log("[MutualNoYield][VISUAL][PASS] saved materials, lights, decoration collision, and PlayerStart clearance")
