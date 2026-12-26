import unreal


BP_PATH = "/Game/MutualNoYield/Blueprints/BP_PlayerBootstrap"
MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"


def fail(message):
    unreal.log_error("[MutualNoYield][BOOTSTRAP] " + message)
    raise RuntimeError(message)


tools = unreal.AssetToolsHelpers.get_asset_tools()
blueprint = unreal.load_asset(BP_PATH)
if not blueprint:
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", unreal.Actor)
    blueprint = tools.create_asset(
        "BP_PlayerBootstrap",
        "/Game/MutualNoYield/Blueprints",
        unreal.Blueprint,
        factory,
    )
if not blueprint:
    fail("could not create bootstrap blueprint")

graph = unreal.BlueprintEditorLibrary.find_event_graph(blueprint)
if not graph:
    fail("could not find bootstrap event graph")

event_node = unreal.BlueprintEditorLibrary.create_entry_point(
    graph, "entry self.ReceiveBeginPlay", unreal.Vector2D(0, 0)
)
if not event_node:
    fail("could not create BeginPlay event")

call_node = unreal.BlueprintEditorLibrary.create_node_from_reference(
    graph, "GameplayStatics.CreatePlayer", unreal.Vector2D(360, 0)
)
if not call_node:
    fail("could not create GameplayStatics.CreatePlayer node")

event_then = unreal.BlueprintEditorLibrary.find_then_pin(event_node)
call_execute = unreal.BlueprintEditorLibrary.find_execute_pin(call_node)
if not unreal.BlueprintGraphPinLibrary.try_create_connection(event_then, call_execute):
    fail("could not connect BeginPlay to CreatePlayer")

for pin_name, value in [("ControllerId", "1"), ("bSpawnPlayerController", "true")]:
    pin = unreal.BlueprintEditorLibrary.find_input_pin(call_node, pin_name)
    if pin:
        unreal.BlueprintGraphPinLibrary.set_pin_value(pin, value)
    else:
        unreal.log_warning("[MutualNoYield][BOOTSTRAP] input pin missing " + pin_name)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint)

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH):
    fail("could not load map")

bootstrap = None
for actor in unreal.EditorLevelLibrary.get_all_level_actors():
    if actor.get_actor_label() == "PlayerBootstrap":
        bootstrap = actor
        break
if not bootstrap:
    blueprint_class = unreal.load_class(None, BP_PATH + ".BP_PlayerBootstrap_C")
    bootstrap = unreal.EditorLevelLibrary.spawn_actor_from_class(
        blueprint_class, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0)
    )
    bootstrap.set_actor_label("PlayerBootstrap")

level_editor.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
unreal.log("[MutualNoYield][BOOTSTRAP] two-player bootstrap installed")
