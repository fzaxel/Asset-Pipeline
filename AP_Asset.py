from cgitb import text
import datetime
import bpy
from . import AP_Library as AP

# ---------functions----------------
def registerPropGroups():
    bpy.types.Object.Asset_Manager = bpy.props.PointerProperty(
        type=AssetProperties_Manager
    )
    bpy.types.Object.Save_Stack = bpy.props.CollectionProperty(
        type=AssetProperties_SaveStack
    )


def unregisterPropGroups():
    del bpy.types.Object.Asset_Manager
    del bpy.types.Object.Save_Stack


def get_update_helper_prop(self):
    obj = self.id_data
    # SECTION code to execute via menu draw

    if self.Update_Initializer == False:
        set_update_helper_prop(self, "")
        self.Update_Initializer = True
    return self["Update"]


def set_update_helper_prop(self, value):
    value = self.id_data.name
    self["Update"] = value


def get_backup_name(self):
    return self["Backup_Name"]


def set_backup_name(self, value):
    if value != "":
        self["Backup_Name"] = value


# -----------------custom properties-------------------
class AssetProperties_Manager(bpy.types.PropertyGroup):

    Update: bpy.props.StringProperty(
        name="Panel Update Helper Property",
        default="",
        get=get_update_helper_prop,
        set=set_update_helper_prop,
    )

    Update_Initializer: bpy.props.BoolProperty(name="Update Initializer", default=False)

    Stack_Size: bpy.props.IntProperty(name="Stack Size", default=0, min=0, soft_max=10)

    Color: bpy.props.FloatVectorProperty(
        name="Saved Object Color", size=4, default=(1.0, 1.0, 1.0, 1.0)
    )


class AssetProperties_SaveStack(bpy.types.PropertyGroup):
    Backup: bpy.props.PointerProperty(type=bpy.types.Object, name="Asset Save")
    Backup_Name: bpy.props.StringProperty(
        name="Backup Name", get=get_backup_name, set=set_backup_name
    )


# ---------------Operators------------------
class APWorkflow_OT_Safe_State_Add(bpy.types.Operator):
    bl_idname = "ap_asset.safe_state_add"
    bl_label = "Add Safe State"

    validate_stack_count: bpy.props.BoolProperty(
        name="Validate Stack Count", default=True
    )

    @classmethod
    def poll(self, context: bpy.types.Context):
        if context.active_object is None:
            return False
        if context.active_object.type != "MESH":
            return False
        return True

    def execute(self, context):
        obj = context.active_object
        date = str(datetime.datetime.now())
        # TODO use duplicate operator instead
        saveObjData = obj.data.copy()
        saveObj = bpy.data.objects.new(name=obj.name + date, object_data=saveObjData)
        saveObjData.name = obj.data.name + "-" + date
        saveItem = obj.Save_Stack.add()
        AP.Linking.copyAttributes(saveObj, obj, exclude_name=True)
        saveItem.Backup = saveObj
        saveItem.Backup_Name = saveObj.name

        for mod in obj.modifiers:
            saveMod = saveObj.modifiers.new(mod.name, mod.type)
            AP.Linking.copyAttributes(saveMod, mod)

        if obj.Asset_Manager.Stack_Size > 0 and self.validate_stack_count is True:
            if len(obj.Save_Stack) > obj.Asset_Manager.Stack_Size:
                obj.Save_Stack.remove(0)

        return {"FINISHED"}


class APWorkflow_OT_Safe_State_Remove(bpy.types.Operator):
    bl_idname = "ap_asset.safe_state_remove"
    bl_label = "Remove Safe State"

    index: bpy.props.IntProperty(name="Index")

    @classmethod
    def poll(self, context: bpy.types.Context):
        if context.active_object is None:
            return False
        if context.active_object.type != "MESH":
            return False
        return True

    def execute(self, context):
        obj = context.active_object
        obj.Save_Stack.remove(self.index)

        return {"FINISHED"}


class APWorkflow_OT_Safe_State_Select(bpy.types.Operator):
    bl_idname = "ap_asset.safe_state_select"
    bl_label = "Select Safe State"

    index: bpy.props.IntProperty(name="Index")

    @classmethod
    def poll(self, context: bpy.types.Context):
        if context.active_object is None:
            return False
        if context.active_object.type != "MESH":
            return False
        return True

    def execute(self, context):
        obj = context.active_object
        saveObj = obj.Save_Stack[self.index].Backup
        obj.Save_Stack.remove(self.index)
        bpy.ops.ap_asset.safe_state_add(validate_stack_count=False)

        for mod in reversed(obj.modifiers):
            obj.modifiers.remove(mod)
        obj.data = saveObj.data

        AP.Linking.copyAttributes(obj, saveObj, exclude_name=True, exclude_data=True)

        for mod in saveObj.modifiers:
            saveMod = obj.modifiers.new(mod.name, mod.type)
            AP.Linking.copyAttributes(saveMod, mod)

        return {"FINISHED"}


class APWorkflow_OT_Safe_State_Spawn(bpy.types.Operator):
    bl_idname = "ap_asset.safe_state_spawn"
    bl_label = "Spawn Safe State"

    index: bpy.props.IntProperty(name="Index")

    @classmethod
    def poll(self, context: bpy.types.Context):
        if context.active_object is None:
            return False
        if context.active_object.type != "MESH":
            return False
        return True

    def execute(self, context):

        obj = context.active_object
        activeColl = context.collection
        userColls = obj.users_collection
        masterColl = context.scene.collection
        dupColls = []
        if len(userColls) == 1:
            coll = userColls[0]
        else:

            AP.derive_parent_collection_from_object(masterColl, dupColls, obj)

            if len(dupColls) == 1:
                coll = dupColls[0]
            if dupColls.__contains__(activeColl):
                coll = activeColl
                self.report({"INFO"}, "Object has been linked to: " + coll.name)
            else:
                self.report(
                    {"ERROR"},
                    "Object is linked {} times in scene. Select valid parent collection Unable to spawn".format(
                        len(dupColls)
                    ),
                )
                return {"CANCELLED"}
        saveObj = obj.Save_Stack[self.index].Backup
        spawnObjData = saveObj.data.copy()
        spawnObj = bpy.data.objects.new(
            obj.Save_Stack[self.index].Backup_Name + "_Spawn", spawnObjData
        )
        AP.Linking.copyAttributes(
            spawnObj, saveObj, exclude_name=True, exclude_data=True
        )
        for mod in saveObj.modifiers:
            sMod = spawnObj.modifiers.new(mod.name, mod.type)
            AP.Linking.copyAttributes(sMod, mod)
        coll.objects.link(spawnObj)
        bpy.ops.object.select_all(action="DESELECT")
        spawnObj.select_set(True)

        return {"FINISHED"}


# --------------UI--------------------------
class AP_Asset_SaveStack_Menu(bpy.types.Menu):
    bl_label = "AP Asset Save Stack"
    bl_idname = "OBJECT_MT_ap_asset_save_stack"

    @classmethod
    def poll(self, context):
        if context.active_object is None:
            return False
        if context.active_object.type != "MESH":
            return False
        return True

    def draw(self, context):
        obj = context.active_object
        layout = self.layout

        # safe stack
        box = layout.box()
        row = box.row(align=True)
        row.label(text="", icon="TEMP")
        row.operator("ap_asset.safe_state_add", text="Add", icon="ADD")
        row.prop(data=obj.Asset_Manager, property="Stack_Size", slider=True)
        for index, saveItem in enumerate(reversed(obj.Save_Stack)):
            row = box.row(align=True)
            revIndex = len(obj.Save_Stack) - index - 1
            if saveItem.Backup is None:
                continue

            row.prop(data=saveItem, property="Backup_Name", icon_only=True)
            selectOp = row.operator(
                "ap_asset.safe_state_select", icon="RECOVER_LAST", text=""
            )
            selectOp.index = revIndex
            spawnOp = row.operator("ap_asset.safe_state_spawn", icon="EXPORT", text="")
            spawnOp.index = revIndex
            removeOP = row.operator(
                operator="ap_asset.safe_state_remove", icon="CANCEL", text=""
            )
            removeOP.index = revIndex


APAssetClasses = (
    AssetProperties_Manager,
    AssetProperties_SaveStack,
    APWorkflow_OT_Safe_State_Add,
    APWorkflow_OT_Safe_State_Remove,
    APWorkflow_OT_Safe_State_Select,
    APWorkflow_OT_Safe_State_Spawn,
    AP_Asset_SaveStack_Menu,
)
