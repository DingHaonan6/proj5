import unreal

unreal.log("Actor methods: " + str([name for name in dir(unreal.StaticMeshActor) if "component" in name.lower() or "instance" in name.lower()]))
unreal.log("Actor base methods: " + str([name for name in dir(unreal.Actor) if "component" in name.lower() or "instance" in name.lower()]))
unreal.log("Rotating movement methods: " + str([name for name in dir(unreal.RotatingMovementComponent) if "rotation" in name.lower() or "register" in name.lower()]))
unreal.log("Blueprint editor methods: " + str([name for name in dir(unreal.BlueprintEditorLibrary) if "component" in name.lower() or "blueprint" in name.lower()]))
unreal.log("add_component_node doc: " + str(unreal.BlueprintEditorLibrary.add_component_node.__doc__))
unreal.log("Subobject subsystem: " + str([name for name in dir(unreal.SubobjectDataSubsystem) if "object" in name.lower() or "sub" in name.lower() or "component" in name.lower()]))
unreal.log("create_new_bp_component doc: " + str(unreal.SubobjectDataSubsystem.create_new_bp_component.__doc__))
unreal.log("add_new_subobject doc: " + str(unreal.SubobjectDataSubsystem.add_new_subobject.__doc__))
unreal.log("Subobject params types: " + str([name for name in dir(unreal) if "Subobject" in name or "Subobject" in name]))
unreal.log("Add params attrs: " + str([name for name in dir(unreal.AddNewSubobjectParams) if not name.startswith("_")]))
unreal.log("Add params doc: " + str(unreal.AddNewSubobjectParams.__doc__))
try:
    unreal.log("Add params default: " + str(unreal.AddNewSubobjectParams().to_dict()))
except Exception as error:
    unreal.log("Add params default error: " + str(error))
unreal.log("Subobject BP library: " + str([name for name in dir(unreal.SubobjectDataBlueprintFunctionLibrary) if "object" in name.lower() or "component" in name.lower()]))
unreal.log("Saving utilities: " + str([name for name in dir(unreal.EditorLoadingAndSavingUtils) if "save" in name.lower() or "package" in name.lower()]))
unreal.log("Level editor subsystem: " + str([name for name in dir(unreal.LevelEditorSubsystem) if "level" in name.lower() or "map" in name.lower()]))
unreal.log("Level editor new doc: " + str(unreal.LevelEditorSubsystem.new_level.__doc__))
unreal.log("Level editor template doc: " + str(unreal.LevelEditorSubsystem.new_level_from_template.__doc__))
