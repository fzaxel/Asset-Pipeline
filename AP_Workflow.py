import bpy
from . import AP_Library as AP
import os

# ---------functions----------------
def registerPropGroups():
    bpy.types.Collection.Pipeline = bpy.props.PointerProperty(
        type=PipelineProperties_Manager
    )


def unregisterPropGroups():
    del bpy.types.Collection.Pipeline


def get_update_helper_prop(self):
    # SECTION code to execute via menu draw

    # bug prevention
    if self.Update_Initializer == False:
        set_update_helper_prop(self, "")
        self.Update_Initializer = True

    return self["Update"]


def set_update_helper_prop(self, value):
    value = self.id_data.name
    self["Update"] = value


# -----------------custom properties-------------------
class PipelineProperties_Manager(bpy.types.PropertyGroup):
    # Main
    Collection: bpy.props.PointerProperty(type=bpy.types.Collection)
    Type: bpy.props.IntProperty(name="Pipeline Type", default=0)
    Update: bpy.props.StringProperty(
        name="Update Helper",
        default="",
        get=get_update_helper_prop,
        set=set_update_helper_prop,
    )
    Update_Initializer: bpy.props.BoolProperty(
        name="Update Prop Initializer", default=False
    )
    Material: bpy.props.PointerProperty(
        type=bpy.types.Material,
        name="Material",
    )
    Ignore_Material_Prefix: bpy.props.BoolProperty(
        name="Ignore with Matching Name Base", default=True
    )
    Remove_Material_Slots: bpy.props.BoolProperty(
        name="Remove Material Slots", default=True
    )
    Shared_UV_Maps: bpy.props.EnumProperty(
        items=AP.Pipeline.set_enum_uvmaps, name="Shared UV Maps"
    )


# ---------------Operators------------------
class APWorkflow_OT_Promote_to_Flow_Stage(bpy.types.Operator):
    bl_idname = "ap_pipeline.promote_to_stage_flow"
    bl_label = "Promote to Stage Flow"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(self, context: bpy.types.Context):
        if context.collection is None:
            return False
        if context.collection.Pipeline.Type != AP.Pipeline.TYPE_NONE:
            return False
        return True

    def execute(self, context):
        coll = context.collection
        coll.Pipeline.Type = AP.Pipeline.TYPE_FLOW
        coll.color_tag = "COLOR_01"
        return {"FINISHED"}


class APWorkflow_OT_Promote_to_StageAsset(bpy.types.Operator):
    bl_idname = "ap_pipeline.promote_to_asset_stage"
    bl_label = "Promote to Asset Stage"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(self, context: bpy.types.Context):
        coll = context.collection
        if coll is None:
            return False
        if coll.Pipeline.Type != AP.Pipeline.TYPE_NONE:
            return False
        return True

    def execute(self, context):
        coll = context.collection
        coll.Pipeline.Type = AP.Pipeline.TYPE_ASSET
        coll.color_tag = "COLOR_02"
        return {"FINISHED"}


class APWorkflow_OT_set_Material(bpy.types.Operator):
    bl_idname = "ap_pipeline.set_material"
    bl_label = "Set Asset Material"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(self, context: bpy.types.Context):
        coll = context.collection
        if coll is None:
            return False
        if coll.Pipeline.Type != AP.Pipeline.TYPE_ASSET:
            return False
        if coll.Pipeline.Material is None:
            return False
        if len(coll.all_objects) < 1:
            return False
        return True

    def execute(self, context):
        coll = context.collection
        pf = coll.Pipeline.Ignore_Material_Prefix
        mat = coll.Pipeline.Material
        matNameLen = len(mat.name) + 1
        removeSlots = coll.Pipeline.Remove_Material_Slots
        duplicateSet = set()

        for obj in coll.all_objects:
            duplicateSet.clear()
            if obj.type != "MESH":
                continue
            try:
                obj.data.materials
            except:
                continue
            mStackSize = len(obj.data.materials)
            if mStackSize == 0:
                obj.data.materials.append(mat)
                obj.data.update()
                continue
            if removeSlots == True:
                for index, oMat in enumerate(reversed(obj.data.materials)):
                    try:
                        oMat.name
                    except:
                        i = mStackSize - index - 1
                        obj.data.materials.pop(index=i)
                        continue
                    if duplicateSet.__contains__(oMat):
                        i = mStackSize - index - 1
                        obj.data.materials.pop(index=i)
                        continue
                    duplicateSet.update({oMat})

                    if pf is True:
                        if (
                            oMat.name != mat.name
                            and oMat.name[:matNameLen] != mat.name + "_"
                        ):
                            i = mStackSize - index - 1
                            obj.data.materials.pop(index=i)
                    else:
                        if oMat.name != mat.name:
                            i = mStackSize - index - 1
                            obj.data.materials.pop(index=i)
            else:
                for index, oMat in enumerate(obj.data.materials):
                    try:
                        oMat.name
                    except:
                        obj.data.materials[index] = mat
                        continue
                    if pf is True:
                        if (
                            oMat.name != mat.name
                            and oMat.name[:matNameLen] != mat.name + "_"
                        ):
                            obj.data.materials[index] = mat
                    else:
                        if oMat.name != mat.name:
                            obj.data.materials[index] = mat
            obj.data.update()

        return {"FINISHED"}


class APWorkflow_OT_set_UV_Map(bpy.types.Operator):
    bl_idname = "ap_pipeline.set_uv_map"
    bl_label = "Set UV Map"
    bl_options = {"REGISTER", "UNDO"}

    uvName: bpy.props.StringProperty(name="UV Map Name")

    @classmethod
    def poll(self, context: bpy.types.Context):
        coll = context.collection
        if coll is None:
            return False
        if coll.Pipeline.Type != AP.Pipeline.TYPE_ASSET:
            return False
        return True

    def draw(self, context):
        coll = context.collection
        layout = self.layout
        layout.prop(data=self, property="uvName")

    def execute(self, context):
        if self.uvName == "" or self.uvName is None:
            return {"CANCELLED"}
        coll = context.collection
        for obj in coll.all_objects:
            if obj.type != "MESH":
                continue
            for uvMap in obj.data.uv_layers:
                if uvMap.name == self.uvName:
                    break
            else:
                obj.data.uv_layers.new(name=self.uvName)
        return {"FINISHED"}

    def invoke(self, context, event):
        wm = context.window_manager
        return wm.invoke_props_dialog(self)
        # return wm.invoke_popup(self)


class APWorkflow_OT_delete_non_shared_UVs(bpy.types.Operator):
    bl_idname = "ap_pipeline.delete_non_shared_uvs"
    bl_label = "Delete non shared UV Maps"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(self, context: bpy.types.Context):
        coll = context.collection
        if coll is None:
            return False
        if coll.Pipeline.Type != AP.Pipeline.TYPE_ASSET:
            return False
        return True

    def execute(self, context):
        coll = context.collection
        sharedUvs = [uv[0] for uv in AP.Pipeline.sharedUVMaps]
        for obj in coll.all_objects:
            if obj.type != "MESH":
                continue
            for uvMap in reversed(obj.data.uv_layers):
                if not sharedUvs.__contains__(uvMap.name):
                    obj.data.uv_layers.remove(uvMap)

        return {"FINISHED"}


class APWorkflow_OT_select_shared_UVs(bpy.types.Operator):
    bl_idname = "ap_pipeline.select_shared_uvs"
    bl_label = "Select shared UV Maps"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(self, context: bpy.types.Context):
        coll = context.collection
        if coll is None:
            return False
        if coll.Pipeline.Type != AP.Pipeline.TYPE_ASSET:
            return False
        return True

    def execute(self, context):
        coll = context.collection
        sharedUV = coll.Pipeline.Shared_UV_Maps
        if sharedUV == AP.Pipeline.UV_NONE:
            return {"CANCELLED"}
        for obj in coll.all_objects:
            if obj.type != "MESH":
                continue
            obj.data.uv_layers[sharedUV].active = True

        return {"FINISHED"}


class APWorkflow_OT_Demote(bpy.types.Operator):
    bl_idname = "ap_pipeline.demote"
    bl_label = "Demote"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(self, context: bpy.types.Context):
        if context.collection is None:
            return False
        if context.collection.Pipeline.Type == AP.Pipeline.TYPE_NONE:
            return False
        return True

    def execute(self, context):
        coll = context.collection
        coll.Pipeline.Type = AP.Pipeline.TYPE_NONE
        coll.color_tag = "NONE"
        return {"FINISHED"}


class APWorkflow_OT_Execute_ObjectLinks(bpy.types.Operator):
    bl_idname = "ap_pipeline.execute_object_links"
    bl_label = "Execute Object Links"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(self, context: bpy.types.Context):
        return context.collection

    def execute(self, context):
        coll = context.collection
        stageColls = []
        AP.derive_collection_children(coll, stageColls)
        for stage in stageColls:
            for obj in stage.objects:
                if len(obj.ObjectLink_Objects) == 0:
                    continue
                try:
                    bpy.ops.ap_meshlink.activate_all_objectlinks({"active_object": obj})
                except:
                    pass

        return {"FINISHED"}


class APWorkflow_OT_Execute_CollectionLinks(bpy.types.Operator):
    bl_idname = "ap_pipeline.execute_collection_links"
    bl_label = "Execute Collection Links"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(self, context: bpy.types.Context):
        return context.collection

    def execute(self, context):
        coll = context.collection
        stageColls = []
        AP.derive_collection_children(coll, stageColls)
        for stage in stageColls:
            try:
                bpy.ops.ap_collectionlink.link_all({"collection": stage})
            except:
                pass

        return {"FINISHED"}


class APWorkflow_OT_Show_Material_Issues(bpy.types.Operator):
    bl_idname = "ap_pipeline.show_asset_material_issues"
    bl_label = "Show Assets with invalid Materials"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(self, context: bpy.types.Context):
        return context.collection

    def draw(self, context):
        coll = context.collection
        layout = self.layout
        oMat = coll.Pipeline.Material
        matIssues = []
        for obj in coll.all_objects:
            for pMat in obj.data.materials:
                try:
                    pMat.name
                except:
                    matIssues.append(obj.name)
                    break
                if pMat.name[: len(oMat.name) + 1] != oMat.name + "_" and pMat != oMat:
                    matIssues.append(obj.name)
                    continue

        for matName in matIssues:
            row = layout.row()
            row.label(text=matName)

    def execute(self, context):
        return {"FINISHED"}

    def invoke(self, context, event):
        wm = context.window_manager
        # return wm.invoke_props_dialog(self)
        return wm.invoke_popup(self)


# --------------UI--------------------------
class AP_Pipeline_Menu(bpy.types.Menu):

    bl_label = "AP Pipeline Menu"
    bl_idname = "OBJECT_MT_ap_pipeline_menu"

    def draw(self, context):
        layout = self.layout
        coll = context.collection

        col = layout.column()
        row = col.row(align=True)

        if coll.Pipeline.Type == AP.Pipeline.TYPE_NONE:
            layout.label(text="Pipelining:", icon="NETWORK_DRIVE")
            layout.operator("ap_pipeline.promote_to_stage_flow")
            layout.operator("ap_pipeline.promote_to_asset_stage")
            # layout.operator("ap_pipeline.promote_to_bake_layer")

        # asset stage
        if coll.Pipeline.Type == AP.Pipeline.TYPE_ASSET:
            layout.label(text="Asset Stage:", icon="COLLECTION_COLOR_02")
            col = layout.column(align=True)
            row = col.row(align=True)
            row.prop(
                data=coll.Pipeline,
                property="Ignore_Material_Prefix",
                icon_only=True,
                icon="EVENT_SPACEKEY",
            )
            row.prop(
                data=coll.Pipeline,
                property="Remove_Material_Slots",
                icon_only=True,
                icon="REMOVE",
            )
            row.prop(data=coll.Pipeline, property="Material", text="")
            row.operator("ap_pipeline.set_material", text="", icon="MATERIAL")
            isIssue = False
            if coll.Pipeline.Material is not None:
                oMat = coll.Pipeline.Material
                for obj in coll.all_objects:
                    if isIssue:
                        break
                    try:
                        obj.data.material
                    except:
                        continue
                    for pMat in obj.data.materials:
                        try:
                            pMat.name
                        except:
                            isIssue = True
                            break
                        if (
                            pMat.name[: len(oMat.name) + 1] != oMat.name + "_"
                            and pMat != oMat
                        ):
                            isIssue = True
                            break
            if isIssue:
                row.operator(
                    "ap_pipeline.show_asset_material_issues", icon="ERROR", text=""
                )

            col = layout.column(align=True)
            row = col.row(align=True)
            row.operator("ap_pipeline.select_shared_uvs", icon="UV", text="")
            row.prop(data=coll.Pipeline, property="Shared_UV_Maps", text="")
            row.operator("ap_pipeline.set_uv_map", icon="ADD", text="")
            row.operator("ap_pipeline.delete_non_shared_uvs", icon="REMOVE", text="")

        # flowstage
        if coll.Pipeline.Type == AP.Pipeline.TYPE_FLOW:
            layout.label(text="Flow Stage:", icon="COLLECTION_COLOR_01")
            layout.operator("ap_pipeline.execute_object_links")
            layout.operator("ap_pipeline.execute_collection_links")

        # ANCHOR bakelayer
        if coll.Pipeline.Type == AP.Pipeline.TYPE_BAKELAYER:
            pass

        if coll.Pipeline.Type != AP.Pipeline.TYPE_NONE:
            layout.separator(factor=2)
            layout.operator("ap_pipeline.demote")


APPipelineClasses = (
    PipelineProperties_Manager,
    APWorkflow_OT_Promote_to_Flow_Stage,
    APWorkflow_OT_Promote_to_StageAsset,
    APWorkflow_OT_set_Material,
    APWorkflow_OT_set_UV_Map,
    APWorkflow_OT_delete_non_shared_UVs,
    APWorkflow_OT_select_shared_UVs,
    APWorkflow_OT_Demote,
    APWorkflow_OT_Execute_ObjectLinks,
    APWorkflow_OT_Execute_CollectionLinks,
    APWorkflow_OT_Show_Material_Issues,
    AP_Pipeline_Menu,
)
