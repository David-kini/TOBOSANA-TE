import bpy,math
from mathutils import Matrix,Vector
def rot(name,axis,deg):
    pb=bpy.data.objects['Squelette'].pose.bones[name];bpy.context.view_layer.update()
    M=pb.matrix.copy();h=M.to_translation()
    R=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,Vector(axis))@Matrix.Translation(-h)
    pb.matrix=R@M;bpy.context.view_layer.update()
def combat(arm):
    for s,k in [('Left',1),('Right',-1)]:
        rot(s+'UpperArm',(0,1,0),k*45)     # bras le long du corps
        rot(s+'UpperArm',(1,0,0),-35)       # bras vers l'avant
        rot(s+'LowerArm',(1,0,0),-70)       # coude plié
        for f in ['Index','Middle','Ring','Little']:
            for seg,a in [('Proximal',60),('Intermediate',70),('Distal',50)]:
                pb=arm.pose.bones[s+f+seg];bpy.context.view_layer.update()
                ax=(bpy.data.objects['Squelette'].matrix_world.to_3x3()@ (pb.matrix.to_3x3()@Vector((1,0,0)))).normalized()
                rot(s+f+seg,ax,a*k*-1)
        rot(s+'UpperLeg',(1,0,0),-25 if s=='Left' else 10)
        rot(s+'LowerLeg',(1,0,0),40 if s=='Left' else 15)
    rot('Spine',(1,0,0),10);rot('Head',(0,0,1),25)
