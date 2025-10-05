# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTIBILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.

import bpy

from . import AP_Utility
from . import AP_Library as AP
from . import AP_Asset_Link
from . import AP_Workflow_Vault
from . import AP_Workflow
from . import AP_Asset
from . import AP_Utility

bl_info = {
    "name": "AssetsPipeline",
    "author": "Alex Schuster",
    "description": "",
    "blender": (3, 0, 0),
    "version": (0, 0, 1),
    "location": "Property -> Object",
    "warning": "",
    "category": "Custom",
}


# ANCHOR asset menus here
class AP_Asset_Main_Panel(bpy.types.Panel):
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AP Asset"
    bl_context = "objectmode"


class AP_Asset_Linking_Panel(AP_Asset_Main_Panel, bpy.types.Panel):
    bl_label = "AP Asset Linking"
    bl_idname = "OBJECT_PT_alexAPAssetLinking"

    @classmethod
    def poll(self, context):
        if context.active_object is None:
            return False
        return True

    def draw_header(self, context):
        layout = self.layout
        obj = context.active_object
        if obj is None:
            return
        icon = "OUTLINER_OB_MESH"
        if len(obj.APlink_obj) > 1 or len(obj.APlink_coll) > 1:
            icon = "SEQUENCE_COLOR_06"
        layout.prop(
            data=obj.APlink_manager,
            property="update",
            icon_only=True,
            emboss=False,
            icon=icon,
        )

    def draw(self, context):
        layout = self.layout
        obj = context.active_object
        if obj.type != "MESH":
            return
        box = layout.box()
        box.menu_contents("OBJECT_MT_ap_asset_linking_menu")


class AP_Asset_SaveStack_Panel(AP_Asset_Main_Panel, bpy.types.Panel):
    bl_label = "AP Save Stack"
    bl_idname = "AP_PT_alexAPsavestack"

    def draw_header(self, context):
        layout = self.layout
        obj = context.active_object
        if obj is None:
            return
        layout.prop(
            data=obj.Asset_Manager,
            property="Update",
            icon_only=True,
            emboss=False,
            icon="OUTLINER_OB_MESH",
        )

    def draw(self, context):
        layout = self.layout
        obj = context.active_object
        if obj is None:
            return
        if obj.type != "MESH":
            return
        box = layout.box()
        box.menu_contents("OBJECT_MT_ap_asset_save_stack")


# ANCHOR utility menus here
class AP_Utility_Main_Panel(bpy.types.Panel):
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AP Utility"
    bl_context = "objectmode"


class AP_Worktools_Panel(AP_Utility_Main_Panel, bpy.types.Panel):
    bl_label = "AP Worktools"
    bl_idname = "OBJECT_PT_alexAPWorktools"

    def draw(self, context):
        layout = self.layout
        layout.menu_contents("OBJECT_MT_alexAPWorktoolsMenu")


class AP_Utility_Panel(AP_Utility_Main_Panel, bpy.types.Panel):
    bl_label = "AP Utility"
    bl_idname = "OBJECT_PT_alexAPUtility"

    def draw(self, context):
        layout = self.layout
        layout.menu_contents("OBJECT_MT_ap_utility_menu")


# ANCHOR collecton menus here
class AP_Workflow_Main_Panel(bpy.types.Panel):
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AP Workflow"
    bl_context = "objectmode"


class AP_Workflow_Panel(AP_Workflow_Main_Panel, bpy.types.Panel):
    bl_label = "AP Workflow Panel"
    bl_idname = "OBJECT_PT_alexAPWorkflowPanel"

    @classmethod
    def poll(self, context):
        return context.collection

    def draw_header(self, context):
        layout = self.layout
        coll = context.collection

        layout.prop(
            data=coll.Pipeline,
            
            property="Update",
            icon="OUTLINER_COLLECTION",
            emboss=False,
            icon_only=True,
        )

    def draw(self, context):
        layout = self.layout
        coll = context.collection

        if (
            len(coll.CollectionLink_Objects) < 2
            and len(coll.CollectionLink_Collections) < 2
        ):
            box = layout.box()
            box.menu_contents("OBJECT_MT_ap_pipeline_menu")


class AP_Workflow_Linking_Panel(AP_Workflow_Main_Panel, bpy.types.Panel):
    bl_label = "AP Workflow Linking Panel"
    bl_idname = "OBJECT_PT_alexAPWorkflowLinkingPanel"

    @classmethod
    def poll(self, context):
        return context.collection

    def draw_header(self, context):
        layout = self.layout
        coll = context.collection

        layout.prop(
            data=coll.CollectionLink_Manager,
            property="Update",
            icon="LINKED",
            emboss=False,
            icon_only=True,
        )

    def draw(self, context):
        layout = self.layout
        coll = context.collection
        if coll.Pipeline.Type == AP.Pipeline.TYPE_NONE:
            layout.separator(factor=2)
            box = layout.box()
            box.menu_contents("OBJECT_MT_ap_collection_linking_menu")


initClasses = (
    AP_Asset_Linking_Panel,
    AP_Asset_SaveStack_Panel,
    AP_Worktools_Panel,
    AP_Utility_Panel,
    AP_Workflow_Panel,
    AP_Workflow_Linking_Panel,
)

classes = (
    AP_Asset.APAssetClasses
    + AP_Workflow_Vault.APCollectionLinkClasses
    + AP_Asset_Link.APMeshLinkClasses
    + AP_Workflow.APPipelineClasses
    + AP_Utility.APUtilityClasses
    + initClasses
)


def register():
    from bpy.utils import register_class

    for cls in classes:
        register_class(cls)
    AP_Asset_Link.register_properties()
    AP_Workflow_Vault.registerPropGroups()
    AP_Workflow.registerPropGroups()
    AP_Asset.registerPropGroups()
    AP_Utility.registerPropGroups()


def unregister():
    from bpy.utils import unregister_class

    for cls in reversed(classes):
        unregister_class(cls)

    AP_Asset_Link.unregister_properties()
    AP_Workflow_Vault.unregisterPropGroups()
    AP_Workflow.unregisterPropGroups()
    AP_Asset.unregisterPropGroups()
    AP_Utility.unregisterPropGroups()
