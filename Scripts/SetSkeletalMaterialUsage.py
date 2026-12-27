import unreal

for path in [
    '/Game/MutualNoYield/Materials/M_ArenaUnlitRed',
    '/Game/MutualNoYield/Materials/M_ArenaUnlitBlue',
]:
    material = unreal.load_asset(path)
    if not material:
        unreal.log_error('[MutualNoYield][MATERIAL_USAGE] missing ' + path)
        raise RuntimeError(path)
    try:
        usage = unreal.MaterialUsage.MATUSAGE_SkeletalMesh
        result = unreal.MaterialEditingLibrary.set_material_usage(material, usage)
        unreal.log('[MutualNoYield][MATERIAL_USAGE] ' + path + ' result=' + str(result))
    except Exception as error:
        unreal.log_error('[MutualNoYield][MATERIAL_USAGE] ' + path + ' error=' + str(error))
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
unreal.log('[MutualNoYield][MATERIAL_USAGE] done')
