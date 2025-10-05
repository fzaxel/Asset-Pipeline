import bpy

bb = bpy.context.active_object.bound_box
print("\n")
print("Bounding Box:")
for x in range(0,8):
    print("\n")
    for y in range (0,3):
        print(bb[x][y], "   ", end='')
