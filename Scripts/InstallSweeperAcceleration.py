"""Add a deterministic time-based speed curve to the rotating sweeper actor.

The existing sweeper blueprint already owns the mesh and collision. This script
keeps that asset and adds one idempotent ReceiveTick chain that rotates the
actor locally. The RotatingMovementComponent default rate is cleared so the
actor has one authoritative rotation path.
"""
import unreal


BP_PATH = "/Game/MutualNoYield/Blueprints/BP_RotatingSweeper"


def log(message):
    unreal.log("[MutualNoYield][SWEEPER_ACCEL] " + str(message))


def fail(message):
    unreal.log_error("[MutualNoYield][SWEEPER_ACCEL] " + str(message))
    raise RuntimeError(message)


def node(graph, reference, location):
    created = unreal.BlueprintEditorLibrary.create_node_from_reference(
        graph, reference, unreal.Vector2D(*location)
    )
    if not created:
        fail("could not create node " + reference)
    return created


def output(created, name="ReturnValue"):
    return unreal.BlueprintEditorLibrary.find_output_pin(created, name)


def input_pin(created, name):
    return unreal.BlueprintEditorLibrary.find_input_pin(created, name)


def connect(left, right, label):
    if not left or not right:
        fail("missing pin for " + label)
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(left, right):
        fail("could not connect " + label)


def set_default(created, name, value):
    pin = input_pin(created, name)
    if pin:
        unreal.BlueprintGraphPinLibrary.set_pin_value(pin, str(value))
    return pin


def enable_swept_rotation(graph_nodes):
    """Keep the rotating collision body swept between frames.

    A rotating mesh moved with K2_AddActorLocalRotation otherwise behaves like
    a teleport for collision purposes. That lets the bar visually pass through
    a capsule and is the main reason a stationary player can appear immune.
    The node list is available in the UE editor Python binding used by this
    project. We deliberately look for the pin instead of relying on an
    internal node class name so this survives Blueprint API changes.
    """
    changed = 0
    for candidate in graph_nodes:
        try:
            sweep_pin = input_pin(candidate, "bSweep")
            if sweep_pin:
                unreal.BlueprintGraphPinLibrary.set_pin_value(sweep_pin, "true")
                changed += 1
        except Exception:
            continue
    return changed


blueprint = unreal.load_asset(BP_PATH)
if not blueprint:
    fail("sweeper blueprint missing")

graph = unreal.BlueprintEditorLibrary.find_event_graph(blueprint)
if not graph:
    fail("sweeper event graph missing")

try:
    graph_nodes = graph.get_editor_property("nodes")
except Exception:
    graph_nodes = []

try:
    # Blueprint.new_variables is not consistently exposed on UE 5.9. The
    # editor library gives a stable read-back of both local and inherited names.
    variable_names = [
        str(name)
        for name in unreal.BlueprintEditorLibrary.list_member_variable_names(
            blueprint, False
        )
    ]
except Exception:
    variable_names = []
has_acceleration_vars = "BaseSpeed" in variable_names and "Acceleration" in variable_names

try:
    has_receive_tick = any(
        str(event.get_editor_property("name")) == "ReceiveTick"
        and bool(event.get_editor_property("is_implemented"))
        for event in unreal.BlueprintEditorLibrary.list_events(blueprint)
    )
except Exception:
    has_receive_tick = False

if graph_nodes or has_acceleration_vars or has_receive_tick:
    sweep_nodes = enable_swept_rotation(graph_nodes)
    log("acceleration graph already exists, swept rotation pins updated: " + str(sweep_nodes))
else:
    for name, type_name in [("BaseSpeed", "Float"), ("Acceleration", "Float")]:
        try:
            unreal.BlueprintEditorLibrary.add_member_variable(
                blueprint,
                name,
                unreal.BlueprintEditorLibrary.get_basic_type_by_name(type_name),
            )
        except Exception as error:
            log("variable " + name + " already exists or could not be added: " + str(error))

    tick = unreal.BlueprintEditorLibrary.create_entry_point(
        graph, "entry self.ReceiveTick", unreal.Vector2D(0, 0)
    )
    if not tick:
        fail("could not create sweeper Tick event")

    time_get = node(graph, "GameplayStatics.GetTimeSeconds", (300, 160))
    acceleration_get = node(graph, "self.Acceleration", (300, 320))
    time_accel = node(graph, "KismetMathLibrary.Multiply_DoubleDouble", (520, 220))
    base_get = node(graph, "self.BaseSpeed", (300, 500))
    speed = node(graph, "KismetMathLibrary.Add_DoubleDouble", (740, 300))
    frame_speed = node(graph, "KismetMathLibrary.Multiply_DoubleDouble", (960, 460))
    make_rotation = node(graph, "KismetMathLibrary.MakeRotator", (1180, 460))
    add_rotation = node(graph, "Actor.K2_AddActorLocalRotation", (1420, 0))

    connect(output(time_get), input_pin(time_accel, "A"), "time to acceleration")
    connect(output(acceleration_get, "Acceleration"), input_pin(time_accel, "B"), "acceleration value")
    connect(output(base_get, "BaseSpeed"), input_pin(speed, "A"), "base speed")
    connect(output(time_accel), input_pin(speed, "B"), "time speed")
    connect(unreal.BlueprintEditorLibrary.find_output_pin(tick, "DeltaSeconds"), input_pin(frame_speed, "A"), "tick delta")
    connect(output(speed), input_pin(frame_speed, "B"), "current speed")
    connect(output(frame_speed), input_pin(make_rotation, "Yaw"), "yaw rotation")
    connect(output(make_rotation), input_pin(add_rotation, "DeltaRotation"), "local rotation")
    connect(unreal.BlueprintEditorLibrary.find_then_pin(tick), unreal.BlueprintEditorLibrary.find_execute_pin(add_rotation), "Tick to rotation")

    set_default(make_rotation, "Roll", 0.0)
    set_default(make_rotation, "Pitch", 0.0)
    set_default(add_rotation, "bSweep", True)

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated:
        cdo = generated.get_default_object()
        cdo.set_editor_property("BaseSpeed", 50.0)
        cdo.set_editor_property("Acceleration", 0.7)
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)

    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
    for handle in handles:
        data = subsystem.k2_find_subobject_data_from_handle(handle)
        component = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
        if isinstance(component, unreal.RotatingMovementComponent):
            component.set_editor_property("rotation_rate", unreal.Rotator(0, 0, 0))

    unreal.EditorAssetLibrary.save_loaded_asset(blueprint)
    log("time-based acceleration graph installed")

if graph_nodes or has_acceleration_vars or has_receive_tick:
    # The existing graph branch can still change the bSweep pin. Compile and
    # save there too so the fix is present in the asset before runtime launch.
    generated = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated:
        cdo = generated.get_default_object()
        cdo.set_editor_property("BaseSpeed", 50.0)
        cdo.set_editor_property("Acceleration", 2.5)
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_loaded_asset(blueprint)

unreal.log("[MutualNoYield][SWEEPER_ACCEL] installed")
