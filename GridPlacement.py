import bpy

for index, obj in enumerate(bpy.context.selected_objects):
    
    obj.location[0] = index % 5
    obj.location[1] = index // 5
    
    obj.location[2] = 0