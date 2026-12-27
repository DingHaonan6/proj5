"""Install isolated P2 keyboard input assets."""
import unreal

CONTEXT_PATH = "/Game/MutualNoYield/Input/IMC_P2Keyboard"
ACTION_DIR = "/Game/MutualNoYield/Input/P2"

def log(message): unreal.log("[MutualNoYield][P2_INPUT] " + str(message))
def fail(message):
    unreal.log_error("[MutualNoYield][P2_INPUT] " + str(message)); raise RuntimeError(message)

def make_key(name):
    key = unreal.Key()
    if not key.import_text(name): fail("could not import key " + name)
    return key

def make_action(name):
    path = ACTION_DIR + "/" + name
    action = unreal.load_asset(path)
    if action: return action
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    factory_type = getattr(unreal, "InputAction_Factory", None)
    if factory_type:
        factory = factory_type()
        try: factory.set_editor_property("input_action_class", unreal.InputAction)
        except Exception: pass
    else:
        factory = unreal.DataAssetFactory(); factory.set_editor_property("data_asset_class", unreal.InputAction)
    action = tools.create_asset(name, ACTION_DIR, unreal.InputAction, factory)
    if not action: fail("could not create InputAction " + name)
    action.set_editor_property("value_type", unreal.InputActionValueType.BOOLEAN)
    try: action.set_editor_property("consume_input", True)
    except Exception: pass
    unreal.EditorAssetLibrary.save_loaded_asset(action)
    return action

def make_context():
    context = unreal.load_asset(CONTEXT_PATH)
    if context: return context
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    factory_type = getattr(unreal, "InputMappingContext_Factory", None)
    if factory_type:
        factory = factory_type()
        try: factory.set_editor_property("input_mapping_context_class", unreal.InputMappingContext)
        except Exception: pass
    else:
        factory = unreal.DataAssetFactory(); factory.set_editor_property("data_asset_class", unreal.InputMappingContext)
    context = tools.create_asset("IMC_P2Keyboard", "/Game/MutualNoYield/Input", unreal.InputMappingContext, factory)
    if not context: fail("could not create IMC_P2Keyboard")
    return context

context = make_context()
actions = {name: make_action("IA_P2_" + name) for name in ("Up", "Down", "Left", "Right", "Jump", "Crouch")}
try: context.unmap_all()
except Exception: pass
for name, key_name in (("Up", "Up"), ("Down", "Down"), ("Left", "Left"), ("Right", "Right"), ("Jump", "Enter"), ("Crouch", "RightShift")):
    context.map_key(actions[name], make_key(key_name)); log("mapped IA_P2_" + name + " -> " + key_name)
unreal.EditorAssetLibrary.save_loaded_asset(context)

# The stock controller installs IMC_Default for each local player.  Put these
# actions in that context as well so the keyboard events are actually delivered
# without relying on an unavailable SubsystemBlueprintLibrary node.
default_context = unreal.load_asset("/Game/Input/IMC_Default")
if not default_context:
    fail("IMC_Default missing")
for name, key_name in (("Up", "Up"), ("Down", "Down"), ("Left", "Left"), ("Right", "Right"), ("Jump", "Enter"), ("Crouch", "RightShift")):
    try: default_context.unmap_action(actions[name])
    except Exception:
        try: default_context.unmap_all_keys_from_action(actions[name])
        except Exception: pass
    default_context.map_key(actions[name], make_key(key_name))
# Also bind the stock movement/jump/crouch actions. This is the runtime-safe
# fallback for UE 5.9 builds where Python cannot create a new Enhanced Input
# entry-point node after the template graph has been compiled.
stock_move = unreal.load_asset("/Game/Input/Actions/IA_Move")
stock_jump = unreal.load_asset("/Game/Input/Actions/IA_Jump")
stock_crouch = unreal.load_asset("/Game/MutualNoYield/Input/IA_Crouch")
if stock_move:
    for key_name in ("Up", "Down", "Left", "Right"):
        default_context.map_key(stock_move, make_key(key_name))
if stock_jump:
    default_context.map_key(stock_jump, make_key("Enter"))
if stock_crouch:
    default_context.map_key(stock_crouch, make_key("RightShift"))
unreal.EditorAssetLibrary.save_loaded_asset(default_context)
log("P2 actions and stock movement fallback mapped in IMC_Default")
contract_path = unreal.Paths.project_dir() + "Scripts/P2KeyboardInputContract.txt"
with open(contract_path, "w", encoding="utf-8") as contract:
    contract.write("IMC_P2Keyboard=/Game/MutualNoYield/Input/IMC_P2Keyboard\nLocalPlayerIndex=1\nControllerId=1\nUp=Up\nDown=Down\nLeft=Left\nRight=Right\nJump=Enter\nCrouch=RightShift\nRouting=IMC_Default delivery for the local duo\n")
unreal.log("[MutualNoYield][P2_INPUT] P2 keyboard assets installed")
