import unreal


MAP_PATH = "/Game/MutualNoYield/Maps/Lvl_Ring3D"


def log(message):
    unreal.log("[MutualNoYield] " + str(message))


def find_label(label):
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def add_directional_light():
    if find_label("Arena_Sun"):
        return
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(-400, -500, 900),
        unreal.Rotator(-45, -35, 0),
    )
    actor.set_actor_label("Arena_Sun")
    component = actor.get_component_by_class(unreal.DirectionalLightComponent)
    component.set_editor_property("intensity", 6.0)
    component.set_editor_property("light_color", unreal.Color(255, 200, 160, 255))
    component.set_editor_property("cast_shadows", True)


def add_sky_light():
    if find_label("Arena_Sky"):
        return
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.SkyLight,
        unreal.Vector(0, 0, 1200),
        unreal.Rotator(0, 0, 0),
    )
    actor.set_actor_label("Arena_Sky")
    component = actor.get_component_by_class(unreal.SkyLightComponent)
    component.set_editor_property("intensity", 1.8)
    component.set_editor_property("real_time_capture", True)
    try:
        component.recapture_sky()
    except Exception as error:
        log("Sky recapture deferred: " + str(error))


def add_fog():
    if find_label("Arena_Fog"):
        return
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.ExponentialHeightFog,
        unreal.Vector(0, 0, 0),
        unreal.Rotator(0, 0, 0),
    )
    actor.set_actor_label("Arena_Fog")
    component = actor.get_component_by_class(unreal.ExponentialHeightFogComponent)
    component.set_editor_property("fog_density", 0.012)
    component.set_editor_property("fog_height_falloff", 0.2)


def add_post_process():
    if find_label("Arena_PostProcess"):
        return
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.PostProcessVolume,
        unreal.Vector(0, 0, 0),
        unreal.Rotator(0, 0, 0),
    )
    actor.set_actor_label("Arena_PostProcess")
    actor.set_editor_property("unbound", True)
    settings = actor.get_editor_property("settings")
    settings.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM)
    settings.set_editor_property("vignette_intensity", 0.25)
    settings.set_editor_property("color_saturation", unreal.Vector4(1.15, 1.15, 1.15, 1.0))


def main():
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not level_editor.load_level(MAP_PATH):
        log("Could not load " + MAP_PATH)
        return
    add_directional_light()
    add_sky_light()
    add_fog()
    add_post_process()
    level_editor.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    log("Arena lighting installed")


main()
