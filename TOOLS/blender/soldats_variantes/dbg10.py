import sys; sys.path.insert(0,'/tmp/w/s')
exec(open('/tmp/w/s/bake_export.py').read().split("# référence")[0])
act=bpy.data.actions['accroupi_changer_arme']
for l in act.layers:
  for st in l.strips:
    for cb in st.channelbags:
      print("CB",cb.slot.identifier if cb.slot else None,len(cb.fcurves),flush=True)
      for fc in cb.fcurves:
        if fc.data_path=='pose.bones["LeftHandIndex2"].location':
            print("FC",fc.array_index,[round(k.co[1],3) for k in fc.keyframe_points][:40],flush=True)
