"""Install a visible mechanical hub at the center of the sweeper arena."""
import unreal

MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
MATERIAL_DIR = "/Game/MutualNoYield/Materials"

def log(message):
    unreal.log("[MutualNoYield][HUB] " + str(message))

def fail(message):
    unreal.log_error("[MutualNoYield][HUB] " + str(message))
    raise RuntimeError(message)

def load_asset(path):
    asset = unreal.load_asset(path)
    if not asset:
        asset = unreal.load_object(None, path)
    return asset

def get_actor(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None

def ensure_mesh(label, mesh_path, location, scale, material_path):
    actor = get_actor(label)
    if not actor:
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.StaticMeshActor, unreal.Vector(*location), unreal.Rotator(0, 0, 0)
        )
        if not actor:
            fail("could not spawn " + label)
        actor.set_actor_label(label)
    component = actor.static_mesh_component
    mesh = load_asset(mesh_path)
    if not mesh:
        fail(mesh_path + " missing")
    component.set_static_mesh(mesh)
    component.set_editor_property("relative_scale3d", unreal.Vector(*scale))
    component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    component.set_collision_profile_name("NoCollision")
    material = load_asset(material_path)
    if material:
        component.set_material(0, material)
    component.set_editor_property("cast_shadow", True)
    return actor

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH):
    fail("could not load ring map")

# The hub is intentionally a visual/mechanical anchor with no collision. The
# three collars line up with the low, middle, and high sweeper heights.
ensure_mesh("ArenaHub_Core", "/Engine/BasicShapes/Cylinder.Cylinder", (0, 0, 285), (0.62, 0.62, 3.25), MATERIAL_DIR + "/M_PreviewReadablePurple")
ensure_mesh("ArenaHub_Base", "/Engine/BasicShapes/Cylinder.Cylinder", (0, 0, 145), (1.15, 1.15, 0.16), MATERIAL_DIR + "/M_PreviewReadableEdge")
for index, z in enumerate((170, 295, 420)):
    ensure_mesh("ArenaHub_Collar_{:02d}".format(index), "/Engine/BasicShapes/Cylinder.Cylinder", (0, 0, z), (0.92, 0.92, 0.08), MATERIAL_DIR + "/M_PreviewReadableYellow")
ensure_mesh("ArenaHub_Top", "/Engine/BasicShapes/Sphere.Sphere", (0, 0, 468), (0.42, 0.42, 0.42), MATERIAL_DIR + "/M_PreviewReadableCyan")

level_editor.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
log("center sweeper hub installed with three height collars")
