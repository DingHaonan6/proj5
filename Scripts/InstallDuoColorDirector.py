import unreal

BP_PATH = '/Game/MutualNoYield/Blueprints/BP_DuoColorDirector'
MAP_PATH = '/Game/MutualNoYield/Maps/Lvl_Ring3D'

def log(message): unreal.log('[MutualNoYield][COLOR_DIRECTOR] ' + str(message))
def fail(message): unreal.log_error('[MutualNoYield][COLOR_DIRECTOR] ' + str(message)); raise RuntimeError(message)

tools = unreal.AssetToolsHelpers.get_asset_tools()
old = unreal.load_asset(BP_PATH)
if old:
    unreal.EditorAssetLibrary.delete_asset(BP_PATH)
blueprint = unreal.load_asset(BP_PATH)
if not blueprint:
    factory = unreal.BlueprintFactory(); factory.set_editor_property('parent_class', unreal.Actor)
    blueprint = tools.create_asset('BP_DuoColorDirector', '/Game/MutualNoYield/Blueprints', unreal.Blueprint, factory)
if not blueprint: fail('could not create color director blueprint')
graph = unreal.BlueprintEditorLibrary.find_event_graph(blueprint)
if not graph: fail('could not find color director graph')
# Build only when the asset is new or has no nodes. This script is intended to be run once.
try:
    graph_nodes = graph.get_editor_property('nodes')
except Exception:
    graph_nodes = []
begin_play_implemented = False
try:
    for event_info in unreal.BlueprintEditorLibrary.list_events(blueprint):
        try:
            event_name = event_info.get_editor_property('name')
            implemented = event_info.get_editor_property('is_implemented')
        except Exception:
            event_name = getattr(event_info, 'name', '')
            implemented = getattr(event_info, 'is_implemented', False)
        if str(event_name) == 'ReceiveBeginPlay' and bool(implemented):
            begin_play_implemented = True
            break
except Exception as error:
    log('event inspection warning ' + str(error))

# EdGraph.nodes is protected in UE 5.9. When an older color director asset is
# still loaded, delete_asset can return Error32 and the existing BeginPlay
# event is the reliable idempotence signal. Preserve that valid graph and let
# the installer continue to map placement and save the level.
if not graph_nodes and not begin_play_implemented:
    event_node = unreal.BlueprintEditorLibrary.create_entry_point(graph, 'entry self.ReceiveBeginPlay', unreal.Vector2D(0, 0))
    delay_node = unreal.BlueprintEditorLibrary.create_node_from_reference(graph, 'KismetSystemLibrary.Delay', unreal.Vector2D(300, 0))
    if not event_node or not delay_node: fail('could not create BeginPlay/Delay nodes')
    if not unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_then_pin(event_node), unreal.BlueprintEditorLibrary.find_execute_pin(delay_node)):
        fail('could not connect BeginPlay to Delay')
    duration_pin = unreal.BlueprintEditorLibrary.find_input_pin(delay_node, 'Duration')
    if duration_pin: unreal.BlueprintGraphPinLibrary.set_pin_value(duration_pin, '0.35')
    previous_exec = unreal.BlueprintEditorLibrary.find_then_pin(delay_node)
    # Use the lit team materials.  The old unlit assets made the character
    # shells read as one flat blue shape under the new arena light rig.
    for index, material_path in [(0, '/Game/MutualNoYield/Materials/M_PlayerReadableRed'), (1, '/Game/MutualNoYield/Materials/M_PlayerReadableBlue')]:
        pc = unreal.BlueprintEditorLibrary.create_node_from_reference(graph, 'GameplayStatics.GetPlayerController', unreal.Vector2D(520, index * 260))
        character = unreal.BlueprintEditorLibrary.create_node_from_reference(graph, 'GameplayStatics.GetPlayerCharacter', unreal.Vector2D(760, index * 260))
        component = unreal.BlueprintEditorLibrary.create_node_from_reference(graph, 'Actor.GetComponentByClass', unreal.Vector2D(980, index * 260))
        set_material = unreal.BlueprintEditorLibrary.create_node_from_reference(graph, 'PrimitiveComponent.SetMaterial', unreal.Vector2D(1240, index * 260))
        print_node = unreal.BlueprintEditorLibrary.create_node_from_reference(graph, 'KismetSystemLibrary.PrintString', unreal.Vector2D(1860, index * 420))
        log('player ' + str(index) + ' nodes pc=' + str(pc) + ' character=' + str(character) + ' component=' + str(component) + ' set=' + str(set_material))
        if not pc or not character or not component or not set_material or not print_node: fail('could not create color graph nodes for player ' + str(index))
        idx_pin = unreal.BlueprintEditorLibrary.find_input_pin(pc, 'PlayerIndex')
        if idx_pin: unreal.BlueprintGraphPinLibrary.set_pin_value(idx_pin, str(index))
        idx_pin = unreal.BlueprintEditorLibrary.find_input_pin(character, 'PlayerIndex')
        if idx_pin: unreal.BlueprintGraphPinLibrary.set_pin_value(idx_pin, str(index))
        if not unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(character, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_self_pin(component)):
            fail('could not connect character to component lookup ' + str(index))
        class_pin = unreal.BlueprintEditorLibrary.find_input_pin(component, 'ComponentClass')
        if class_pin: unreal.BlueprintGraphPinLibrary.set_pin_value(class_pin, '/Script/Engine.SkeletalMeshComponent')
        if not unreal.BlueprintGraphPinLibrary.try_create_connection(unreal.BlueprintEditorLibrary.find_output_pin(component, 'ReturnValue'), unreal.BlueprintEditorLibrary.find_self_pin(set_material)):
            fail('could not connect component to set material ' + str(index))
        element_pin = unreal.BlueprintEditorLibrary.find_input_pin(set_material, 'ElementIndex')
        if element_pin: unreal.BlueprintGraphPinLibrary.set_pin_value(element_pin, '0')
        material_pin = unreal.BlueprintEditorLibrary.find_input_pin(set_material, 'Material')
        if material_pin: unreal.BlueprintGraphPinLibrary.set_pin_value(material_pin, material_path)
        message_pin = unreal.BlueprintEditorLibrary.find_input_pin(print_node, 'InString')
        if message_pin: unreal.BlueprintGraphPinLibrary.set_pin_value(message_pin, 'DUO_COLOR_APPLIED_P' + str(index + 1))
        execute_pin = unreal.BlueprintEditorLibrary.find_execute_pin(set_material)
        log('execution player ' + str(index) + ' previous=' + str(previous_exec) + ' prev_name=' + str(previous_exec.get_pin_name() if previous_exec else 'None') + ' execute=' + str(execute_pin) + ' exec_name=' + str(execute_pin.get_pin_name() if execute_pin else 'None') + ' then=' + str(unreal.BlueprintEditorLibrary.find_then_pin(set_material)))
        if not unreal.BlueprintGraphPinLibrary.try_create_connection(previous_exec, execute_pin):
            fail('could not connect execution for player ' + str(index))
        previous_exec = unreal.BlueprintEditorLibrary.find_then_pin(set_material)

        # The rounded bean silhouette is made from StaticMeshComponents.  A
        # skeletal-only material assignment leaves those shells cyan, so set
        # all tagged shell pieces to the same team material at runtime.  The
        # tag lookup is per character and does not rely on component ordering.
        for shell_index, shell_tag in enumerate(('DuoBeanBody', 'DuoBeanHead', 'DuoAccentShell')):
            shell_component = unreal.BlueprintEditorLibrary.create_node_from_reference(
                graph, 'Actor.GetComponentByTag', unreal.Vector2D(1020, index * 420 + shell_index * 120)
            )
            shell_set = unreal.BlueprintEditorLibrary.create_node_from_reference(
                graph, 'PrimitiveComponent.SetMaterial', unreal.Vector2D(1400, index * 420 + shell_index * 120)
            )
            if not shell_component or not shell_set:
                log('shell tag node unavailable for ' + shell_tag + ', player ' + str(index))
                continue
            if not unreal.BlueprintGraphPinLibrary.try_create_connection(
                unreal.BlueprintEditorLibrary.find_output_pin(character, 'ReturnValue'),
                unreal.BlueprintEditorLibrary.find_self_pin(shell_component),
            ):
                log('could not connect shell lookup target ' + shell_tag + ' player ' + str(index))
            class_pin = unreal.BlueprintEditorLibrary.find_input_pin(shell_component, 'ComponentClass')
            if class_pin:
                unreal.BlueprintGraphPinLibrary.set_pin_value(class_pin, '/Script/Engine.StaticMeshComponent')
            tag_pin = unreal.BlueprintEditorLibrary.find_input_pin(shell_component, 'Tag')
            if not tag_pin:
                tag_pin = unreal.BlueprintEditorLibrary.find_input_pin(shell_component, 'ComponentTag')
            if tag_pin:
                unreal.BlueprintGraphPinLibrary.set_pin_value(tag_pin, shell_tag)
            if not unreal.BlueprintGraphPinLibrary.try_create_connection(
                unreal.BlueprintEditorLibrary.find_output_pin(shell_component, 'ReturnValue'),
                unreal.BlueprintEditorLibrary.find_self_pin(shell_set),
            ):
                log('could not connect shell material target ' + shell_tag + ' player ' + str(index))
            element_pin = unreal.BlueprintEditorLibrary.find_input_pin(shell_set, 'ElementIndex')
            if element_pin:
                unreal.BlueprintGraphPinLibrary.set_pin_value(element_pin, '0')
            material_pin = unreal.BlueprintEditorLibrary.find_input_pin(shell_set, 'Material')
            if material_pin:
                unreal.BlueprintGraphPinLibrary.set_pin_value(material_pin, material_path)
            if not unreal.BlueprintGraphPinLibrary.try_create_connection(
                previous_exec, unreal.BlueprintEditorLibrary.find_execute_pin(shell_set)
            ):
                log('could not sequence shell material ' + shell_tag + ' player ' + str(index))
            previous_exec = unreal.BlueprintEditorLibrary.find_then_pin(shell_set)

        message_pin = unreal.BlueprintEditorLibrary.find_input_pin(print_node, 'InString')
        if message_pin:
            unreal.BlueprintGraphPinLibrary.set_pin_value(
                message_pin, 'DUO_COLOR_APPLIED_P' + str(index + 1) + '_SHELLS'
            )
        if not unreal.BlueprintGraphPinLibrary.try_create_connection(
            previous_exec, unreal.BlueprintEditorLibrary.find_execute_pin(print_node)
        ):
            fail('could not connect color confirmation print ' + str(index))
        previous_exec = unreal.BlueprintEditorLibrary.find_then_pin(print_node)
else:
    log('color graph already exists, leaving it unchanged')
unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint)

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not level_editor.load_level(MAP_PATH): fail('could not load map')
actor = None
for candidate in unreal.EditorLevelLibrary.get_all_level_actors():
    if candidate.get_actor_label() == 'DuoColorDirector': actor = candidate; break
if not actor:
    cls = unreal.load_class(None, BP_PATH + '.BP_DuoColorDirector_C')
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    actor.set_actor_label('DuoColorDirector')
level_editor.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
log('installed DuoColorDirector')

