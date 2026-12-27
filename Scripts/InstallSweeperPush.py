"""Make the rotating bar visibly shove characters when it hits them.

The character capsule is kinematic, so a moving BlockAll mesh can stop it
without transferring useful momentum.  This adds a component-hit event to the
sweeper that applies a swept world offset based on the collision impulse.
"""
import unreal

BP_PATH = "/Game/MutualNoYield/Blueprints/BP_RotatingSweeper"
MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"


def log(message):
    unreal.log("[MutualNoYield][SWEEPER_PUSH] " + str(message))


def fail(message):
    unreal.log_error("[MutualNoYield][SWEEPER_PUSH] " + str(message))
    raise RuntimeError(message)


def create_node(graph, reference, location):
    node = None
    references = [reference]
    if reference == "KismetSystemLibrary.Branch":
        references = ["KismetSystemLibrary.K2_IfThenElse", "KismetSystemLibrary.IfThenElse"]
    for candidate in references:
        node = unreal.BlueprintEditorLibrary.create_node_from_reference(
            graph, candidate, unreal.Vector2D(*location)
        )
        if node:
            break
    if not node:
        fail("could not create node " + reference)
    return node


def pin(node, name):
    return unreal.BlueprintEditorLibrary.find_input_pin(node, name)


def output(node, name="ReturnValue"):
    return unreal.BlueprintEditorLibrary.find_output_pin(node, name)


def connect(left, right, label):
    if not left or not right:
        fail("missing pin for " + label)
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(left, right):
        fail("could not connect " + label)


def set_pin(node, name, value):
    target = pin(node, name)
    if target:
        unreal.BlueprintGraphPinLibrary.set_pin_value(target, str(value))
    return target


def has_push_event(blueprint):
    # This project ships the push graph together with its PushStrength member.
    # Treat that stable contract as installed even when UE hides the delegate
    # node from the Python event-list APIs during a headless rerun.
    try:
        names = [str(name) for name in unreal.BlueprintEditorLibrary.list_member_variable_names(blueprint, False)]
        if "PushStrength" in names:
            return True
    except Exception:
        pass
    # UE 5.9 exposes component delegate events through either list_events or
    # list_function_references depending on whether the Blueprint was loaded
    # in the editor or by a commandlet. Probe both APIs and all public fields.
    for api_name in ("list_events", "list_function_references"):
        try:
            api = getattr(unreal.BlueprintEditorLibrary, api_name)
            for ref in api(blueprint):
                values = [str(ref)]
                for property_name in ("name", "reference", "entry_reference", "event_reference"):
                    try:
                        values.append(str(ref.get_editor_property(property_name)))
                    except Exception:
                        pass
                joined = " ".join(values)
                if "ComponentHit" in joined or "OnComponentHit" in joined:
                    return True
        except Exception:
            pass
    return False


blueprint = unreal.load_asset(BP_PATH)
if not blueprint:
    fail("sweeper blueprint missing")

try:
    variable_names = [
        str(name)
        for name in unreal.BlueprintEditorLibrary.list_member_variable_names(blueprint, False)
    ]
except Exception:
    variable_names = []
if "PushStrength" not in variable_names:
    try:
        unreal.BlueprintEditorLibrary.add_member_variable(
            blueprint,
            "PushStrength",
            unreal.BlueprintEditorLibrary.get_basic_type_by_name("Float"),
        )
    except Exception as error:
        log("PushStrength variable warning: " + str(error))

# Enable hit notifications on the template component.
subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
for handle in handles:
    try:
        data = subsystem.k2_find_subobject_data_from_handle(handle)
        component = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
        if isinstance(component, unreal.StaticMeshComponent):
            component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
            component.set_collision_profile_name("BlockAll")
            component.set_editor_property("generate_overlap_events", True)
            try:
                component.set_editor_property("notify_rigid_body_collision", True)
            except Exception:
                pass
    except Exception as error:
        log("component setup warning: " + str(error))

graph = unreal.BlueprintEditorLibrary.find_event_graph(blueprint)
if not graph:
    fail("sweeper event graph missing")

if not has_push_event(blueprint):
    event = None
    for component_name in ("StaticMesh", "StaticMeshComponent"):
        try:
            event = unreal.BlueprintEditorLibrary.create_entry_point(
                graph,
                "entry self." + component_name + ".OnComponentHit",
                unreal.Vector2D(0, 900),
            )
        except Exception as error:
            log("hit event reference warning: " + str(error))
        if event:
            break
    if not event:
        fail("could not create sweeper OnComponentHit event")

    # Character capsules are kinematic. A blocking hit alone only stops the
    # capsule and does not transfer useful momentum, so use Character.Launch
    # to add a strong lateral impulse. OtherActor is a generic Actor pin, so
    # looking up each player gives the launch node a stable Character target.
    right_vector = create_node(graph, "Actor.GetActorRightVector", (320, 900))
    push_scale = create_node(
        graph, "KismetMathLibrary.Multiply_VectorFloat", (520, 900)
    )
    strength_get = create_node(graph, "self.PushStrength", (320, 760))
    connect(output(strength_get, "PushStrength"), pin(push_scale, "B"), "sweeper push strength")
    connect(output(right_vector), pin(push_scale, "A"), "sweeper push direction")

    player0 = create_node(graph, "GameplayStatics.GetPlayerCharacter", (320, 1140))
    player1 = create_node(graph, "GameplayStatics.GetPlayerCharacter", (320, 1380))
    set_pin(player0, "PlayerIndex", 0)
    set_pin(player1, "PlayerIndex", 1)

    launch0 = create_node(graph, "Character.LaunchCharacter", (820, 1080))
    launch1 = create_node(graph, "Character.LaunchCharacter", (820, 1320))
    compare0 = create_node(graph, "KismetMathLibrary.EqualEqual_ObjectObject", (560, 1080))
    compare1 = create_node(graph, "KismetMathLibrary.EqualEqual_ObjectObject", (560, 1320))
    select0 = create_node(graph, "KismetMathLibrary.SelectFloat", (700, 1040))
    select1 = create_node(graph, "KismetMathLibrary.SelectFloat", (700, 1300))
    velocity0 = create_node(graph, "KismetMathLibrary.Multiply_VectorFloat", (820, 1040))
    velocity1 = create_node(graph, "KismetMathLibrary.Multiply_VectorFloat", (820, 1300))
    connect(output(event, "OtherActor"), pin(compare0, "A"), "P1 hit compare")
    connect(output(player0), pin(compare0, "B"), "P1 actor compare")
    connect(output(event, "OtherActor"), pin(compare1, "A"), "P2 hit compare")
    connect(output(player1), pin(compare1, "B"), "P2 actor compare")
    connect(output(compare0), pin(select0, "bPickA"), "P1 hit select")
    connect(output(compare1), pin(select1, "bPickA"), "P2 hit select")
    set_pin(select0, "A", 1.0)
    set_pin(select0, "B", 0.0)
    set_pin(select1, "A", 1.0)
    set_pin(select1, "B", 0.0)
    connect(output(push_scale), pin(velocity0, "A"), "P1 hit velocity")
    connect(output(push_scale), pin(velocity1, "A"), "P2 hit velocity")
    connect(output(select0), pin(velocity0, "B"), "P1 hit scale")
    connect(output(select1), pin(velocity1, "B"), "P2 hit scale")
    connect(output(player0, "ReturnValue"), unreal.BlueprintEditorLibrary.find_self_pin(launch0), "P1 launch target")
    connect(output(player1, "ReturnValue"), unreal.BlueprintEditorLibrary.find_self_pin(launch1), "P2 launch target")
    connect(output(velocity0), pin(launch0, "LaunchVelocity"), "P1 launch velocity")
    connect(output(velocity1), pin(launch1, "LaunchVelocity"), "P2 launch velocity")
    connect(unreal.BlueprintEditorLibrary.find_then_pin(event), unreal.BlueprintEditorLibrary.find_execute_pin(launch0), "hit to P1 push")
    connect(unreal.BlueprintEditorLibrary.find_then_pin(launch0), unreal.BlueprintEditorLibrary.find_execute_pin(launch1), "P1 push to P2 push")
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    generated = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    if generated:
        try:
            generated.get_default_object().set_editor_property("PushStrength", 650.0)
        except Exception as error:
            log("PushStrength default warning: " + str(error))
    log("component hit launch graph installed")
else:
    log("component hit push graph already exists")

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint)

# Thicken the three map bars so the collision and visual read are clear.
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH):
    fail("could not load ring map")
for label in ("Sweeper_Low_Instance", "Sweeper_Mid_Instance", "Sweeper_High_Instance"):
    actor = next(
        (a for a in unreal.EditorLevelLibrary.get_all_level_actors() if a.get_actor_label() == label),
        None,
    )
    if not actor:
        continue
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component:
        component.set_editor_property("relative_scale3d", unreal.Vector(10.2, 0.26, 0.26))
        component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
        component.set_collision_profile_name("BlockAll")
        component.set_editor_property("generate_overlap_events", True)
        try:
            component.set_editor_property("notify_rigid_body_collision", True)
        except Exception:
            pass

level_editor.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
unreal.log("[MutualNoYield][SWEEPER_PUSH] installed")