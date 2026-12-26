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
    "Arena_Sun",
    "Arena_Sky",
    "Arena_Fill",
    "Arena_Fill_Directional",
    "Arena_RimLight",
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
    if not label.startswith(decorative_prefixes):
        continue
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component:
        collision = component.get_collision_enabled()
        if collision != unreal.CollisionEnabled.NO_COLLISION:
            fail(label + " must remain NoCollision")
        if label.startswith("ArenaStartPad_"):
            continue
        location = actor.get_actor_location()
        for start_location in start_locations:
            distance = math.sqrt(
                (location.x - start_location.x) ** 2 + (location.y - start_location.y) ** 2
            )
            if distance < 140.0 and abs(location.z - start_location.z) < 180.0:
                fail(label + " overlaps a PlayerStart clearance")

unreal.log("[MutualNoYield][VISUAL][PASS] saved materials, lights, decoration collision, and PlayerStart clearance")
