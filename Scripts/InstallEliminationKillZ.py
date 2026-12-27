"""Install the real UE world KillZ fallback and elimination state contract."""
import unreal

MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
BP_PATH = "/Game/MutualNoYield/Blueprints/BP_ArenaDirector"


def log(message):
    unreal.log("[MutualNoYield][ELIMINATION] " + str(message))


def fail(message):
    unreal.log_error("[MutualNoYield][ELIMINATION] " + str(message))
    raise RuntimeError(message)

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH):
    fail("could not load ring map")
world = unreal.EditorLevelLibrary.get_editor_world()
if not world:
    fail("could not get editor world")
world_settings = world.get_world_settings()
try:
    world_settings.set_editor_property("kill_z", -2000.0)
except Exception as error:
    fail("could not set WorldSettings KillZ: " + str(error))
log("WorldSettings KillZ=-2000.0")

blueprint = unreal.load_asset(BP_PATH)
if not blueprint:
    fail("ArenaDirector blueprint missing")
variables = [
    ("P1Eliminated", "Bool", False),
    ("P2Eliminated", "Bool", False),
    ("EliminationHeight", "Float", -500.0),
    ("EliminationWinner", "String", "PENDING"),
    ("EliminationReason", "String", "FELL_OUT_OF_WORLD"),
    ("EliminationState", "String", "ROUND_OVER_ELIMINATION"),
]
for name, type_name, _ in variables:
    try:
        unreal.BlueprintEditorLibrary.add_member_variable(
            blueprint,
            name,
            unreal.BlueprintEditorLibrary.get_basic_type_by_name(type_name),
        )
        log("added variable " + name)
    except Exception as error:
        log("kept variable " + name + ": " + str(error))
try:
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    cdo = generated_class.get_default_object() if generated_class else None
    if cdo:
        for name, _, value in variables:
            try:
                cdo.set_editor_property(name, value)
            except Exception as error:
                log("default " + name + " warning: " + str(error))
except Exception as error:
    log("CDO defaults warning: " + str(error))
unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint)
level_editor.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
unreal.log("[MutualNoYield][ELIMINATION] KillZ and elimination state contract installed")
