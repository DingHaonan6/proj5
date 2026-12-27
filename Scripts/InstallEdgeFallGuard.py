"""Install a radial edge guard that makes leaving the playable disk decisive.

The visible cylinder is intentionally a simple static mesh. Its vertical side
can stop a Character capsule at the rim on some engine builds. This actor owns
an overlap sphere and listens for an end-overlap. When a player leaves the safe
radius, it is moved down through the stage with sweep disabled. The existing
ArenaDirector KillZ/elimination contract then records the drop.
"""
import unreal


BP_PATH = "/Game/MutualNoYield/Blueprints/BP_EdgeFallGuard"
MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"
# The Character capsule contributes roughly 40 cm to overlap distance.  Keep
# the sphere comfortably inside the 700 cm platform so EndOverlap fires before
# the cylinder side can act as an invisible wall.
SAFE_RADIUS = 620.0
DROP_OFFSET = -900.0


def log(message):
    unreal.log("[MutualNoYield][EDGE_GUARD] " + str(message))


def fail(message):
    unreal.log_error("[MutualNoYield][EDGE_GUARD] " + str(message))
    raise RuntimeError(message)


def input_pin(node, name):
    return unreal.BlueprintEditorLibrary.find_input_pin(node, name)


def output_pin(node, name="ReturnValue"):
    return unreal.BlueprintEditorLibrary.find_output_pin(node, name)


def connect(left, right, label):
    if not left or not right:
        fail("missing pin for " + label)
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(left, right):
        fail("could not connect " + label)


def set_pin(node, name, value):
    pin = input_pin(node, name)
    if not pin:
        for fallback in ("Value", "NewValue", "bNewValue", "InValue"):
            pin = input_pin(node, fallback)
            if pin:
                break
    if not pin:
        log("literal pin missing on {}: {}".format(node, name))
        return False
    unreal.BlueprintGraphPinLibrary.set_pin_value(pin, str(value))
    return True


def create_node(graph, reference, location):
    node = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, reference, unreal.Vector2D(*location)
    )
    if not node:
        fail("could not create node " + reference)
    return node


def add_component(subsystem, blueprint, parent_handle, component_class):
    params = unreal.AddNewSubobjectParams()
    params.parent_handle = parent_handle
    params.new_class = component_class
    params.blueprint_context = blueprint
    handle, fail_reason = subsystem.add_new_subobject(params)
    if fail_reason and str(fail_reason):
        log("component add warning: " + str(fail_reason))
    data = subsystem.k2_find_subobject_data_from_handle(handle)
    return unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)


def get_or_create_blueprint():
    blueprint = unreal.load_asset(BP_PATH)
    if blueprint:
        return blueprint
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", unreal.Actor)
    blueprint = tools.create_asset(
        "BP_EdgeFallGuard", "/Game/MutualNoYield/Blueprints", unreal.Blueprint, factory
    )
    if not blueprint:
        fail("could not create BP_EdgeFallGuard")
    return blueprint


def reset_previous_guard():
    """Remove a partially generated guard before rebuilding its graph.

    UE 5.9 can leave an event-only Blueprint behind when a node reference
    changes between engine builds. Reusing that asset hides the event from
    Python and prevents repair, so this state-less helper is rebuilt cleanly.
    """
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not level_editor.load_level(MAP_PATH):
        fail("could not load ring map while resetting edge guard")
    removed_actor = False
    for actor in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        if actor.get_actor_label() == "ArenaEdgeFallGuard":
            unreal.EditorLevelLibrary.destroy_actor(actor)
            removed_actor = True
    if removed_actor:
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    old = unreal.load_asset(BP_PATH)
    if old:
        unreal.EditorAssetLibrary.delete_asset(BP_PATH)
        log("removed previous edge guard for deterministic rebuild")


def get_or_add_sphere(blueprint):
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
    for handle in handles:
        try:
            data = subsystem.k2_find_subobject_data_from_handle(handle)
            component = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
            if isinstance(component, unreal.SphereComponent):
                return component
        except Exception:
            continue
    if not handles:
        fail("edge guard blueprint has no root subobject")
    return add_component(subsystem, blueprint, handles[0], unreal.SphereComponent)


def event_reference_candidates(sphere):
    # Actor end-overlap is emitted for the sphere component and is exposed as
    # a stable Blueprint entry point in UE 5.9. Keep component-specific names
    # as fallbacks for engine builds that expose them.
    names = ["entry self.ReceiveActorEndOverlap"]
    for name in ("Sphere", "SphereComponent", "BoundarySphere"):
        if name not in names:
            names.append(name)
    try:
        component_name = sphere.get_name()
        if component_name and component_name not in names:
            names.insert(0, component_name)
    except Exception:
        pass
    return names + ["entry self.{}.OnComponentEndOverlap".format(name) for name in names]


def graph_has_end_overlap(blueprint):
    try:
        events = unreal.BlueprintEditorLibrary.list_events(blueprint)
        for event in events:
            try:
                name = event.get_editor_property("name")
                implemented = event.get_editor_property("is_implemented")
            except Exception:
                name = getattr(event, "name", "")
                implemented = getattr(event, "is_implemented", False)
            if str(name) == "ReceiveActorEndOverlap" and bool(implemented):
                return True
    except Exception:
        pass
    # list_function_references returns palette entries as well as placed graph
    # nodes in UE 5.9. Its overlap entries therefore cannot be used as an
    # implementation test. A false result here lets create_entry_point create
    # the actual Actor event node.
    return False


def install_graph(blueprint, sphere):
    # reset_previous_guard() removes the prior asset on every install, so do
    # not treat the auto-generated delegate stub as an installed gameplay
    # graph. The actual event and radial drop chain must be rebuilt below.
    graph = unreal.BlueprintEditorLibrary.find_event_graph(blueprint)
    if not graph:
        fail("edge guard event graph missing")
    event = None
    for reference in event_reference_candidates(sphere):
        try:
            event = unreal.BlueprintEditorLibrary.create_entry_point(
                graph, reference, unreal.Vector2D(0, 0)
            )
        except Exception as error:
            log("event reference warning {}: {}".format(reference, error))
        if event:
            log("using " + reference)
            break
    if not event:
        fail("could not create Sphere OnComponentEndOverlap entry")

    previous_exec = unreal.BlueprintEditorLibrary.find_then_pin(event)
    for index, row in ((0, 360), (1, 760)):
        player = create_node(graph, "GameplayStatics.GetPlayerCharacter", (320, row))
        set_pin(player, "PlayerIndex", index)
        compare = create_node(
            graph, "KismetMathLibrary.EqualEqual_ObjectObject", (520, row)
        )
        connect(output_pin(event, "OtherActor"), input_pin(compare, "A"), "actor compare {}".format(index))
        connect(output_pin(player), input_pin(compare, "B"), "player compare {}".format(index))

        pick = create_node(graph, "KismetMathLibrary.SelectFloat", (720, row))
        set_pin(pick, "A", 1.0)
        set_pin(pick, "B", 0.0)
        connect(output_pin(compare), input_pin(pick, "bPickA"), "player gate {}".format(index))

        # UE 5.9 exposes numeric multiplication as the double variant. The
        # selected 0/1 value is promoted automatically when connected here.
        z_offset = create_node(graph, "KismetMathLibrary.Multiply_DoubleDouble", (900, row))
        connect(output_pin(pick), input_pin(z_offset, "A"), "drop gate {}".format(index))
        set_pin(z_offset, "B", DROP_OFFSET)

        delta = create_node(graph, "KismetMathLibrary.MakeVector", (1100, row))
        set_pin(delta, "X", 0.0)
        set_pin(delta, "Y", 0.0)
        connect(output_pin(z_offset), input_pin(delta, "Z"), "drop vector {}".format(index))

        move = create_node(graph, "Actor.K2_AddActorWorldOffset", (1340, row))
        connect(output_pin(player), unreal.BlueprintEditorLibrary.find_self_pin(move), "drop target {}".format(index))
        connect(output_pin(delta), input_pin(move, "DeltaLocation"), "drop offset {}".format(index))
        # UE 5.9 exposes this bool as bSweep on the native function pin.
        set_pin(move, "bSweep", False)
        connect(previous_exec, unreal.BlueprintEditorLibrary.find_execute_pin(move), "drop exec {}".format(index))
        previous_exec = unreal.BlueprintEditorLibrary.find_then_pin(move)

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    log("radial edge drop graph installed")


def find_actor(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def place_guard(blueprint):
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not level_editor.load_level(MAP_PATH):
        fail("could not load ring map")
    generated = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if not generated:
        fail("edge guard generated class missing")
    actor = find_actor("ArenaEdgeFallGuard")
    if not actor:
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            generated, unreal.Vector(0, 0, 150), unreal.Rotator(0, 0, 0)
        )
        actor.set_actor_label("ArenaEdgeFallGuard")
    else:
        actor.set_actor_location(unreal.Vector(0, 0, 150), False, True)
    actor.set_actor_rotation(unreal.Rotator(0, 0, 0), False)
    actor.set_actor_scale3d(unreal.Vector(1, 1, 1))
    level_editor.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    log("placed ArenaEdgeFallGuard at center with safe radius {}".format(SAFE_RADIUS))


reset_previous_guard()
blueprint = get_or_create_blueprint()
sphere = get_or_add_sphere(blueprint)
try:
    sphere.set_editor_property("sphere_radius", SAFE_RADIUS)
except Exception as error:
    log("sphere radius warning: " + str(error))
sphere.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
sphere.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
sphere.set_collision_profile_name("OverlapAllDynamic")
sphere.set_editor_property("generate_overlap_events", True)

install_graph(blueprint, sphere)
unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint)
place_guard(blueprint)
unreal.log("[MutualNoYield][EDGE_GUARD] installed")
