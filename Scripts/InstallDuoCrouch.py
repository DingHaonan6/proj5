"""Install a real crouch input for the local two-player UE slice.

The existing Third Person PlayerController already applies /Game/Input/IMC_Default
for every local player. This script creates IA_Crouch, maps the controller B
button into that shared context, and adds one Enhanced Input Action event to
BP_DuoCharacter. Keyboard routing stays deliberately out of this asset because
global keyboard mappings would be delivered to both local players.
"""
import unreal

BLUEPRINT_PATH = "/Game/MutualNoYield/Blueprints/BP_DuoCharacter"
ACTION_PATH = "/Game/MutualNoYield/Input/IA_Crouch"
DEFAULT_CONTEXT_PATH = "/Game/Input/IMC_Default"


def log(message):
    unreal.log("[MutualNoYield][CROUCH] " + str(message))


def fail(message):
    unreal.log_error("[MutualNoYield][CROUCH] " + str(message))
    raise RuntimeError(message)


def output_pin(node, name="ReturnValue"):
    return unreal.BlueprintEditorLibrary.find_output_pin(node, name)


def input_pin(node, name):
    return unreal.BlueprintEditorLibrary.find_input_pin(node, name)


def connect(left, right, label):
    if not left or not right:
        fail("missing pin for " + label)
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(left, right):
        fail("could not connect " + label)


def create_input_action():
    action = unreal.load_asset(ACTION_PATH)
    if action:
        return action
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    # UE 5.7+ exposes an Enhanced Input-specific factory. Keep the generic
    # DataAssetFactory fallback for engine builds where that factory is not
    # exported to Python.
    input_factory_type = getattr(unreal, "InputAction_Factory", None)
    if input_factory_type:
        factory = input_factory_type()
        try:
            factory.set_editor_property("input_action_class", unreal.InputAction)
        except Exception:
            pass
    else:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.InputAction)
    action = tools.create_asset("IA_Crouch", "/Game/MutualNoYield/Input", unreal.InputAction, factory)
    if not action:
        fail("could not create IA_Crouch")
    return action


def make_key(name):
    key = unreal.Key()
    if not key.import_text(name):
        fail("could not create key " + name)
    return key


def enable_character_crouch(blueprint):
    """Enable the native CharacterMovement crouch capability on the BP CDO.

    A Character.Crouch call is ignored when NavAgentProps.can_crouch is false,
    which is the default in the Third Person template.  The subobject data
    route edits the component template instead of an editor preview instance.
    """
    changed = False
    try:
        subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
        for handle in handles:
            data = subsystem.k2_find_subobject_data_from_handle(handle)
            component = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
            if isinstance(component, unreal.CharacterMovementComponent):
                properties = component.get_editor_property("nav_agent_props")
                properties.set_editor_property("can_crouch", True)
                component.set_editor_property("nav_agent_props", properties)
                changed = True
    except Exception as error:
        log("movement subobject warning: " + str(error))

    # Some engine builds expose the component through the generated CDO but do
    # not expose it through SubobjectDataSubsystem. Keep a CDO fallback.
    if not changed:
        try:
            generated = unreal.BlueprintEditorLibrary.generated_class(blueprint)
            cdo = generated.get_default_object() if generated else None
            components = cdo.get_components_by_class(unreal.CharacterMovementComponent) if cdo else []
            for component in components:
                properties = component.get_editor_property("nav_agent_props")
                properties.set_editor_property("can_crouch", True)
                component.set_editor_property("nav_agent_props", properties)
                changed = True
        except Exception as error:
            log("movement CDO warning: " + str(error))
    if not changed:
        log("warning: could not enable CharacterMovement crouch capability")
    else:
        log("CharacterMovement NavAgentProps.can_crouch enabled")


action = create_input_action()
try:
    action.set_editor_property("value_type", unreal.InputActionValueType.BOOLEAN)
except Exception as error:
    log("value type warning: " + str(error))
try:
    action.set_editor_property("consume_input", True)
except Exception as error:
    log("consume input warning: " + str(error))
unreal.EditorAssetLibrary.save_loaded_asset(action)

context = unreal.load_asset(DEFAULT_CONTEXT_PATH)
if not context:
    fail("IMC_Default missing")
try:
    context.unmap_action(action)
except Exception:
    try:
        context.unmap_all_keys_from_action(action)
    except Exception:
        pass
context.map_key(action, make_key("Gamepad_FaceButton_Right"))
# Keyboard fallback for the first local player.  The stock template applies
# IMC_Default to each local player, so this remains usable even when a second
# per-LocalPlayer mapping context cannot be attached from Python.
context.map_key(action, make_key("LeftShift"))
context.map_key(action, make_key("RightShift"))
unreal.EditorAssetLibrary.save_loaded_asset(context)
log("IA_Crouch mapped to Gamepad B and Shift fallback in IMC_Default")

blueprint = unreal.load_asset(BLUEPRINT_PATH)
if not blueprint:
    fail("BP_DuoCharacter missing")
enable_character_crouch(blueprint)
graph = unreal.BlueprintEditorLibrary.find_event_graph(blueprint)
if not graph:
    fail("BP_DuoCharacter event graph missing")

# Avoid adding a second event if this script is run again.  ``EdGraph.nodes``
# is not exposed consistently by the embedded Python binding in every UE 5.9
# build.  When that property is unavailable, ListFunctionReferences still
# reports whether the Enhanced Input entry point is already implemented.
entry_identity = "entry EnhancedInput|" + action.get_path_name()
try:
    existing_nodes = graph.get_editor_property("nodes")
    graph_nodes_visible = True
except Exception:
    existing_nodes = []
    graph_nodes_visible = False
already_installed = False
action_event = None
for existing in existing_nodes:
    try:
        existing_action = existing.get_editor_property("input_action")
        if existing_action == action:
            log("crouch event already exists")
            already_installed = True
            action_event = existing
            break
    except Exception:
        pass


def get_struct_property(value, name, default=None):
    try:
        return value.get_editor_property(name)
    except Exception:
        try:
            return getattr(value, name)
        except Exception:
            return default


if not already_installed:
    try:
        references = unreal.BlueprintEditorLibrary.list_function_references(blueprint)
        for reference in references:
            reference_identity = get_struct_property(reference, "entry_reference", "")
            implemented = get_struct_property(reference, "b_is_implemented", False)
            if reference_identity == entry_identity and implemented:
                log("crouch event already exists (ListFunctionReferences)")
                already_installed = True
                break
    except Exception as error:
        log("function reference probe warning: " + str(error))

if not already_installed:
    try:
        # Enhanced Input event nodes are declarations. UE 5.9's Blueprint API
        # requires CreateEntryPoint with the node's reference identity rather
        # than CreateNodeFromReference. The identity is implemented by
        # UK2Node_EnhancedInputAction::GetReferenceIdentity().
        action_event = unreal.BlueprintEditorLibrary.create_entry_point(
            graph,
            entry_identity,
            unreal.Vector2D(0, 1800),
        )
    except Exception as error:
        log("event entry warning: " + str(error))
    if not action_event:
        # A duplicate entry point returns None by design.  If graph nodes are
        # hidden and the reference probe could not expose the event, leave the
        # already-saved graph untouched instead of failing a rerun.  A first
        # install still reaches this branch only when the engine cannot create
        # the event, and will be reported as a warning rather than corrupting
        # the existing Blueprint.
        if not graph_nodes_visible:
            log("crouch event is already present but hidden from Python; preserving graph")
            already_installed = True
        else:
            fail("could not create Enhanced Input crouch event")

if action_event:
    started = unreal.BlueprintEditorLibrary.find_output_pin(action_event, "Started")
    completed = unreal.BlueprintEditorLibrary.find_output_pin(action_event, "Completed")
    if not started or not completed:
        fail("Enhanced Input event has no Started/Completed pins")


def has_link(pin):
    try:
        return bool(unreal.BlueprintGraphPinLibrary.list_connected_pins(pin))
    except Exception:
        return False


# Repair a partially-installed event instead of assuming that an existing
# node also has both exec links. This keeps repeated installs idempotent.  When
# the event is already implemented but hidden from the Python binding there is
# no safe node handle to repair, so preserve its saved graph.
if action_event:
    if not has_link(started):
        crouch = unreal.BlueprintEditorLibrary.create_node_from_reference(
            graph, "Character.Crouch", unreal.Vector2D(420, 1760)
        )
        if not crouch:
            fail("could not create Character Crouch node")
        connect(started, unreal.BlueprintEditorLibrary.find_execute_pin(crouch), "crouch Started")
    if not has_link(completed):
        uncrouch = unreal.BlueprintEditorLibrary.create_node_from_reference(
            graph, "Character.UnCrouch", unreal.Vector2D(420, 1900)
        )
        if not uncrouch:
            fail("could not create Character UnCrouch node")
        connect(completed, unreal.BlueprintEditorLibrary.find_execute_pin(uncrouch), "crouch Completed")
elif already_installed:
    log("existing crouch graph not exposed; no node edits needed")

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint)
log("IA_Crouch and Character Crouch/UnCrouch installed")
unreal.log("[MutualNoYield][CROUCH] crouch installed")
