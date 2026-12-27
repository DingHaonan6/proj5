"""Tune the local duo camera for a readable oblique arena view."""
import unreal


BP_PATH = "/Game/MutualNoYield/Blueprints/BP_DuoCharacter"


def log(message):
    unreal.log("[MutualNoYield][CAMERA] " + str(message))


def fail(message):
    unreal.log_error("[MutualNoYield][CAMERA] " + str(message))
    raise RuntimeError(message)


blueprint = unreal.load_asset(BP_PATH)
if not blueprint:
    fail("BP_DuoCharacter missing")

changed_arm = False
changed_camera = False
subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
for handle in handles:
    try:
        data = subsystem.k2_find_subobject_data_from_handle(handle)
        component = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
    except Exception as error:
        log("component probe warning: " + str(error))
        continue
    if isinstance(component, unreal.SpringArmComponent):
        component.set_editor_property("target_arm_length", 750.0)
        component.set_editor_property("relative_rotation", unreal.Rotator(-52.0, -35.0, 0.0))
        # Keep both local-player views pointed at the same arena landmark. The
        # two PlayerStarts face opposite directions, so a relative-only yaw
        # would make P2's split-screen view rotate 180 degrees at spawn.
        try:
            component.set_editor_property("absolute_rotation", True)
        except Exception as error:
            log("absolute rotation property unavailable: " + str(error))
        component.set_editor_property("socket_offset", unreal.Vector(0.0, 0.0, 120.0))
        component.set_editor_property("use_pawn_control_rotation", False)
        try:
            component.set_editor_property("do_collision_test", False)
        except Exception:
            pass
        changed_arm = True
    elif isinstance(component, unreal.CameraComponent):
        component.set_editor_property("field_of_view", 65.0)
        component.set_editor_property("use_pawn_control_rotation", False)
        changed_camera = True

if not changed_arm or not changed_camera:
    # The generated CDO route handles template variants that hide subobject
    # data from Python.
    try:
        generated = unreal.BlueprintEditorLibrary.generated_class(blueprint)
        cdo = generated.get_default_object() if generated else None
        if cdo:
            for component in cdo.get_components_by_class(unreal.SpringArmComponent):
                component.set_editor_property("target_arm_length", 750.0)
                component.set_editor_property("relative_rotation", unreal.Rotator(-52.0, -35.0, 0.0))
                try:
                    component.set_editor_property("absolute_rotation", True)
                except Exception as error:
                    log("CDO absolute rotation property unavailable: " + str(error))
                component.set_editor_property("socket_offset", unreal.Vector(0.0, 0.0, 120.0))
                component.set_editor_property("use_pawn_control_rotation", False)
                changed_arm = True
            for component in cdo.get_components_by_class(unreal.CameraComponent):
                component.set_editor_property("field_of_view", 65.0)
                component.set_editor_property("use_pawn_control_rotation", False)
                changed_camera = True
    except Exception as error:
        log("CDO camera fallback warning: " + str(error))

if not changed_arm:
    fail("SpringArmComponent not found")
if not changed_camera:
    fail("CameraComponent not found")

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint)
log("oblique arena camera installed: arm=750 pitch=-52 yaw=-35 fov=65")
