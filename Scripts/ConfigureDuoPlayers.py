"""Create stable UE assets for the local two-player slice.

The ThirdPerson template already owns the movement graph and Enhanced Input
setup.  This script gives the project its own character, controller, and
game-mode assets so later gameplay work can evolve without editing the Epic
template assets in place.  Local player 0 is created by the game mode and
PlayerBootstrap creates local player 1 with ControllerId 1.
"""

import os
import unreal


BLUEPRINT_DIR = "/Game/MutualNoYield/Blueprints"
SOURCES = {
    "BP_DuoCharacter": "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter",
    "BP_DuoPlayerController": "/Game/ThirdPerson/Blueprints/BP_ThirdPersonPlayerController",
    "BP_DuoGameMode": "/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode",
}


def log(message):
    unreal.log("[MutualNoYield][DUO] " + message)


def fail(message):
    unreal.log_error("[MutualNoYield][DUO] " + message)
    raise RuntimeError(message)


def class_path(asset_path, asset_name):
    return asset_path + "." + asset_name + "_C"


def duplicate_or_load(asset_name, source_path):
    destination = BLUEPRINT_DIR + "/" + asset_name
    existing = unreal.load_asset(destination)
    if existing:
        log("kept existing " + destination)
        return existing
    source = unreal.load_asset(source_path)
    if not source:
        fail("source asset missing " + source_path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    created = tools.duplicate_asset(asset_name, BLUEPRINT_DIR, source)
    if not created:
        fail("could not duplicate " + source_path)
    log("created " + destination)
    return created


assets = {}
for name, source in SOURCES.items():
    assets[name] = duplicate_or_load(name, source)

for name, asset in assets.items():
    try:
        unreal.BlueprintEditorLibrary.compile_blueprint(asset)
    except Exception as error:
        log("compile warning " + name + " " + str(error))
    unreal.EditorAssetLibrary.save_loaded_asset(asset)

duo_character_class = unreal.load_class(
    None, class_path(BLUEPRINT_DIR + "/BP_DuoCharacter", "BP_DuoCharacter")
)
duo_controller_class = unreal.load_class(
    None,
    class_path(BLUEPRINT_DIR + "/BP_DuoPlayerController", "BP_DuoPlayerController"),
)
duo_game_mode_class = unreal.load_class(
    None, class_path(BLUEPRINT_DIR + "/BP_DuoGameMode", "BP_DuoGameMode")
)
if not duo_character_class or not duo_controller_class or not duo_game_mode_class:
    fail("generated Duo class could not be loaded")

game_mode_cdo = unreal.get_default_object(duo_game_mode_class)
game_mode_cdo.set_editor_property("default_pawn_class", duo_character_class)
game_mode_cdo.set_editor_property("player_controller_class", duo_controller_class)
unreal.EditorAssetLibrary.save_loaded_asset(assets["BP_DuoGameMode"])

# The ring map has its own WorldSettings override.  Point it at the project
# mode as well so launching the map directly uses the duo assets.
map_path = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(map_path):
    fail("could not load ring map")
world = unreal.EditorLevelLibrary.get_editor_world()
world_settings = world.get_world_settings()
world_settings.set_editor_property("default_game_mode", duo_game_mode_class)
level_editor.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
log("ring map WorldSettings now use BP_DuoGameMode")

# Keep the project-wide default in sync with the map's intended two-player mode.
# ConfigFile is not exposed by the UE 5.9 Python module, so preserve the
# existing ini and replace only the settings owned by this script.
config_path = os.path.join(unreal.Paths.project_dir(), "Config", "DefaultEngine.ini")
with open(config_path, "r", encoding="utf-8") as config_file:
    config_text = config_file.read()
replacements = {
    "GlobalDefaultGameMode=/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode.BP_ThirdPersonGameMode_C":
        "GlobalDefaultGameMode=/Game/MutualNoYield/Blueprints/BP_DuoGameMode.BP_DuoGameMode_C",
    "bUseSplitscreen=True": "bUseSplitscreen=True",
    "TwoPlayerSplitscreenLayout=Horizontal": "TwoPlayerSplitscreenLayout=Horizontal",
    "bOffsetPlayerGamepadIds=False": "bOffsetPlayerGamepadIds=False",
}
for old, new in replacements.items():
    config_text = config_text.replace(old, new)
with open(config_path, "w", encoding="utf-8") as config_file:
    config_file.write(config_text)

log("BP_DuoGameMode uses BP_DuoCharacter and BP_DuoPlayerController")
log("local player 0 uses the first gamepad, local player 1 uses ControllerId 1")
log("two-player assets installed")
