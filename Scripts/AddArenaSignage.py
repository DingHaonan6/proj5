import unreal
MAP_PATH='/Game/MutualNoYield/Maps/Lvl_Ring3D'
OUT='E:/gpt_workspace/proj3/Saved/signage_result.txt'
lines=[]
try:
 level_editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
 level_editor.load_level(MAP_PATH)
 def find(label):
  for a in unreal.EditorLevelLibrary.get_all_level_actors():
   if a.get_actor_label()==label:return a
  return None
 def ensure(label, text, loc, yaw, color):
  a=find(label)
  if not a:
   a=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(*loc), unreal.Rotator(0,yaw,0)); a.set_actor_label(label)
  else:
   a.set_actor_location(unreal.Vector(*loc),False,True); a.set_actor_rotation(unreal.Rotator(0,yaw,0),False)
  c=a.get_component_by_class(unreal.TextRenderComponent)
  c.set_editor_property('text',text)
  c.set_editor_property('text_render_color',unreal.Color(*color))
  c.set_editor_property('world_size',32.0)
  try:c.set_editor_property('horizontal_alignment',unreal.HorizTextAligment.CENTER)
  except Exception as e:lines.append('align='+str(e))
  return a
 ensure('ArenaSign_Title','互不相让',(0,430,170),180,(255,255,255,255))
 ensure('ArenaSign_Rules','低杆跳跃  ·  高杆下蹲',(0,425,125),180,(255,218,70,255))
 level_editor.save_current_level(); unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False,True); lines.append('ok')
except Exception as e:
 lines.append('error='+str(e)); unreal.log_error('[SIGNAGE] '+str(e))
with open(OUT,'w') as f:f.write('\n'.join(lines))
unreal.log('[SIGNAGE] done')
