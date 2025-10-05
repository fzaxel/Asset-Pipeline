import bpy
from . import AP_Library as AP
import mathutils

# -------------------constants---------------


# ----------------functions--------------------
def registerPropGroups():
    bpy.types.Collection.CollectionLink_Objects = bpy.props.CollectionProperty(
        type=Property_CollectionLink_Object
    )

    bpy.types.Collection.CollectionLink_Collections = bpy.props.CollectionProperty(
        type=Property_CollectionLink_Collection
    )

    bpy.types.Collection.SelectedItems = bpy.props.CollectionProperty(
        type=Property_CollectionLinkSelectedItems
    )

    bpy.types.Collection.ModifierList_Objects = bpy.props.CollectionProperty(
        type=Property_CollectionLink_ModList_Objects
    )

    bpy.types.Collection.ModifierList_Collections = bpy.props.CollectionProperty(
        type=Property_CollectionLink_ModList_Collections
    )

    bpy.types.Collection.CollectionLink_Manager = bpy.props.PointerProperty(
        type=Property_CollectionLink_Manager
    )


def unregisterPropGroups():
    del bpy.types.Collection.CollectionLink_Objects
    del bpy.types.Collection.CollectionLink_Collections
    del bpy.types.Collection.SelectedItems
    del bpy.types.Collection.ModifierList_Objects
    del bpy.types.Collection.ModifierList_Collections
    del bpy.types.Collection.CollectionLink_Manager


def get_panel_update_helper_prop(self):
    coll = bpy.context.collection
    update_empty_spots_object(coll)
    update_empty_spots_collection(coll)
    update_selected_items_list(coll)
    update_modifier_list_objects(coll)
    update_modifier_list_collections(coll)
    update_collection_color(coll)

    # bug prevention. modify custom prop by hand before reading the first time
    if coll.CollectionLink_Manager.EnableLinking == False:
        coll.CollectionLink_Manager.Update = ""
        coll.CollectionLink_Manager.EnableLinking = True
    return self["Update"]


def set_panel_update_helper_prop(self, value):
    value = self.id_data.name
    self["Update"] = value


def check_donor_object_reference_property(
    coll: bpy.types.Collection, dObjItem: bpy.types.PropertyGroup
):
    if dObjItem.Donor_Object_Reference is None:
        return False
    if coll.objects.find(dObjItem.Donor_Object_Reference.name) == -1:
        return False
    if dObjItem.Donor_Object.type != dObjItem.Donor_Object_Reference.type:
        return False
    return True


def get_collection_object_modifiers_indices(
    coll: bpy.types.Collection, dColl: bpy.types.Collection, dObj: bpy.types.Object
):
    indexStart = 0
    indexEnd = 0

    # count collection items
    for dItem in coll.CollectionLink_Collections:
        dItemColl = dItem.Donor_Collection
        if dItemColl is None:
            continue
        elif dItemColl == dColl:
            for clObj in dItemColl.objects:  # all_objects
                if clObj == dObj:
                    indexEnd = indexStart + len(dObj.modifiers)
                    return indexStart, indexEnd
                else:
                    indexStart += len(clObj.modifiers)
        else:
            for clObj in dItemColl.objects:  # all_objects

                indexStart += len(clObj.modifiers)

    indexEnd = indexStart + len(dObj.modifiers)
    return indexStart, indexEnd


def get_collection_object_index(
    coll: bpy.types.Collection, dColl: bpy.types.Collection, dObj: bpy.types.Object
):
    indexStart = 0
    for collItem in coll.CollectionLink_Collections:
        if collItem.Donor_Collection == dColl:
            break
        if collItem.Donor_Collection is not None:
            indexStart += len(collItem.Donor_Collection.objects)  # all_objects
    for obj in collItem.Donor_Collection.objects:  # all_objects
        if obj == dObj:
            break
        indexStart += 1
    return indexStart


def update_collection_color(coll):
    # use custom prop to save over sessions
    if coll.Pipeline.Type != AP.Pipeline.TYPE_NONE:
        return
    if len(coll.CollectionLink_Objects) > 1 or len(coll.CollectionLink_Collections) > 1:
        if coll.CollectionLink_Manager.ColorTag != "COLOR_06":
            coll.CollectionLink_Manager.ColorTag = "COLOR_06"
    else:
        if coll.CollectionLink_Manager.ColorTag != "NONE":
            coll.CollectionLink_Manager.ColorTag = "NONE"
    coll.color_tag = coll.CollectionLink_Manager.ColorTag


def update_modifier_list_objects(coll: bpy.types.Collection):
    # copy previous modlist state
    modifierSettings = []
    for modListItem in coll.ModifierList_Objects:
        modifierSettings.append(
            (modListItem.Modifier_Name, modListItem.Modifier_Setting)
        )
    # reconstruct modifier list and copy settings from backup
    # add object items
    coll.ModifierList_Objects.clear()
    for dObjItem in coll.CollectionLink_Objects:
        dObj = dObjItem.Donor_Object
        if dObj is None:
            continue
        for dMod in dObj.modifiers:
            mlItem = coll.ModifierList_Objects.add()
            mlItem.Modifier_Name = dObj.type + dObj.name + "-" + dMod.name
            mlItem.Type = dObj.type
            for msItem in modifierSettings:
                if mlItem.Modifier_Name == msItem[0]:
                    mlItem.Modifier_Setting = msItem[1]
                    # print(msItem[1])


def update_selected_items_list(coll: bpy.types.Collection):
    # copy previous state
    selItemList = []
    for baItem in coll.SelectedItems:
        selItemList.append(
            (
                baItem.Donor_Object,
                baItem.Donor_Object_Reference,
                baItem.IsSelected,
                baItem.Donor_Collection,
            )
        )
    coll.SelectedItems.clear()
    # reconstruct item list and copy settings
    for dItem in coll.CollectionLink_Collections:
        dColl = dItem.Donor_Collection
        if dColl is None:
            continue
        for dObj in dColl.objects:  # all_objects
            selItem = coll.SelectedItems.add()
            selItem.Donor_Object = dObj
            selItem.Donor_Collection = dColl
            for baItem in selItemList:
                if baItem[0] == dObj and baItem[3] == dColl:
                    selItem.Donor_Object_Reference = baItem[1]
                    selItem.IsSelected = baItem[2]
                    break


def update_modifier_list_collections(coll: bpy.types.Collection):
    # copy previous modlist state
    modifierSettings = []
    for modListItem in coll.ModifierList_Collections:
        modifierSettings.append(
            (modListItem.Modifier_Name, modListItem.Modifier_Setting)
        )
    # reconstruct modifier list and copy settings from backup
    coll.ModifierList_Collections.clear()
    # add collection items
    for dCollItem in coll.CollectionLink_Collections:
        dColl = dCollItem.Donor_Collection
        if dColl is None:
            continue
        for dCollObj in dColl.objects:  # all_objects
            for dCollObjMod in dCollObj.modifiers:
                mlItem = coll.ModifierList_Collections.add()
                mlItem.Modifier_Name = (
                    "CollL_" + dCollObj.name + "-" + dColl.name + "-" + dCollObjMod.name
                )
                mlItem.Type = dCollObj.type
                for msItem in modifierSettings:
                    if mlItem.Modifier_Name == msItem[0]:
                        mlItem.Modifier_Setting = msItem[1]


def filter_by_type_poll(self, object):
    coll = bpy.context.collection
    filter = coll.CollectionLink_Manager.Filter_Type

    filteredList = [
        AP.Linking.FILTER_ARMATURE,
        AP.Linking.FILTER_CURVE,
        AP.Linking.FILTER_EMPTY,
        AP.Linking.FILTER_LATTICE,
        AP.Linking.FILTER_LIGHT,
        AP.Linking.FILTER_MESH,
        AP.Linking.FILTER_TEXT,
    ]
    coll = bpy.context.collection
    # check if in scene
    if len(object.users_scene) == 0:
        return False
    # check self selection
    for item in coll.CollectionLink_Objects:
        if item.Donor_Object == object:
            return False
    # check if in collection
    if coll.objects.find(object.name) != -1:
        return False

    # check type selection
    if filter == AP.Linking.FILTER_NONE:
        return True

    elif filter == AP.Linking.FILTER_OTHER:
        for filter in filteredList:
            if filter == object.Type:
                return False
        return True
    return object.type == filter


def filter_by_collection_poll(self, object):
    # check self selection
    coll = bpy.context.collection
    for item in coll.CollectionLink_Collections:
        if item.Donor_Collection == object:
            return False
    if len(object.objects) == 0:
        return False

    return True


def update_empty_spots_object(coll: bpy.types.Collection):
    # add item if no empty spot
    for clItem in coll.CollectionLink_Objects:
        if clItem.Donor_Object is None:
            break
    else:
        coll.CollectionLink_Objects.add()

    # remove multiple empty spots
    emptySpots = []
    for index, clItem in enumerate(coll.CollectionLink_Objects):
        if clItem.Donor_Object is None:
            emptySpots.append(index)
    for index in reversed(emptySpots):
        if index == emptySpots[0]:
            continue
        coll.CollectionLink_Objects.remove(index)
    # TODO move empty spot to last index


def update_empty_spots_collection(coll: bpy.types.Collection):
    # add item if no empty spot
    for clItem in coll.CollectionLink_Collections:
        if clItem.Donor_Collection is None:
            break
    else:
        coll.CollectionLink_Collections.add()

    # remove multiple empty spots
    emptySpots = []
    for index, clItem in enumerate(coll.CollectionLink_Collections):
        if clItem.Donor_Collection is None:
            emptySpots.append(index)
    for index in reversed(emptySpots):
        if index == emptySpots[0]:
            continue
        coll.CollectionLink_Collections.remove(index)
    # TODO move empty spot to last index


# -----------------custom properties-------------------
class Property_CollectionLink_Object(bpy.types.PropertyGroup):
    Donor_Object: bpy.props.PointerProperty(
        type=bpy.types.Object, poll=filter_by_type_poll
    )
    Donor_Object_Reference: bpy.props.PointerProperty(type=bpy.types.Object)
    IsSelected: bpy.props.BoolProperty(name="Is Object Selected", default=True)


class Property_CollectionLink_Collection(bpy.types.PropertyGroup):
    Donor_Collection: bpy.props.PointerProperty(
        type=bpy.types.Collection,
        poll=filter_by_collection_poll,
    )
    IsSelected: bpy.props.BoolProperty(name="Is Collection Selected", default=True)
    # Select_By_Type: bpy.props.BoolVectorProperty(
    #     "Select Type", default=(True, True, True), size=3
    # )


# ------------
class Property_CollectionLinkSelectedItems(bpy.types.PropertyGroup):
    IsSelected: bpy.props.BoolProperty(name="Selected", default=True)
    Donor_Object_Reference: bpy.props.PointerProperty(type=bpy.types.Object)
    Donor_Object: bpy.props.PointerProperty(type=bpy.types.Object)
    Donor_Collection: bpy.props.PointerProperty(type=bpy.types.Collection)


class Property_CollectionLink_ModList_Objects(bpy.types.PropertyGroup):
    Modifier_Name: bpy.props.StringProperty(name="Modifier Name")
    Modifier_Setting: bpy.props.EnumProperty(
        items=AP.Linking.set_enum_modSettings_list, name="Modifier Setting"
    )
    Type: bpy.props.StringProperty(name="Object Type")


class Property_CollectionLink_ModList_Collections(bpy.types.PropertyGroup):
    Modifier_Name: bpy.props.StringProperty(name="Modifier Name")
    Modifier_Setting: bpy.props.EnumProperty(
        items=AP.Linking.set_enum_modSettings_list, name="Modifier Setting"
    )
    Type: bpy.props.StringProperty(name="Object Type")


# ANCHOR manager properties
class Property_CollectionLink_Manager(bpy.types.PropertyGroup):
    Update: bpy.props.StringProperty(
        name="Panel Update Helper Property",
        default="",
        get=get_panel_update_helper_prop,
        set=set_panel_update_helper_prop,
    )
    EnableLinking: bpy.props.BoolProperty(name="Enable Link", default=False)
    Filter_Type: bpy.props.EnumProperty(
        items=AP.Linking.selection_by_type,
        name="Filter Type",
        default=AP.Linking.FILTER_NONE,
    )
    ColorTag: bpy.props.StringProperty(
        name="Collection Color",
        default="NONE",
    )
    Use_Safe_Stack: bpy.props.BoolProperty(name="Use Safe Stack", default=False)
    Use_World_Position: bpy.props.BoolProperty(name="World Position", default=True)


# ----------------operators-------------------------


class APWorkflow_OT_CollectionLink_ObjectLink(bpy.types.Operator):
    bl_idname = "ap_collectionlink.object_link"
    bl_label = "Initialize Object Link"

    Use_Safe_Stack: bpy.props.BoolProperty(name="Use Safe Stack", default=False)

    @classmethod
    def poll(self, context: bpy.types.Context):
        if context.collection is None:
            return False
        if len(context.collection.CollectionLink_Objects) < 2:
            return False
        return True

    def execute(self, context):
        coll: bpy.types.Collection = context.collection
        for item in coll.CollectionLink_Objects:
            if item.IsSelected is False:
                continue
            dObj = item.Donor_Object
            obj = item.Donor_Object_Reference
            if dObj is None:
                continue
            if check_donor_object_reference_property(coll, item):
                obj = item.Donor_Object_Reference
            else:
                objDataName = dObj.name + AP.Linking.COLL_LINK_DATANAME
                objName = dObj.name + AP.Linking.COLL_LINK_OBJECTNAME
                try:
                    dObj.data.name
                    objData = dObj.data.copy()
                    objData.name = objDataName
                    item.Donor_Object_Reference = obj = bpy.data.objects.new(
                        objName, objData
                    )
                except:
                    item.Donor_Object_Reference = obj = bpy.data.objects.new(
                        objName, None
                    )

                coll.objects.link(obj)
            ModifierList_Objects = coll.ModifierList_Objects
            donorList = coll.CollectionLink_Objects
            indexStart, indexEnd = AP.Linking.derive_object_modifiers_indices(
                donorList, dObj
            )
            if coll.CollectionLink_Manager.Use_World_Position is True:
                wMat = dObj.matrix_world
            else:
                wMat = mathutils.Matrix()

            if dObj.type == "MESH":
                AP.Linking.perform_mesh_link(
                    context,
                    obj,
                    dObj,
                    obj,
                    ModifierList_Objects,
                    indexStart,
                    indexEnd,
                    transformMatrix=wMat,
                )
            else:
                AP.Linking.perform_standard_link(
                    obj,
                    dObj,
                    obj,
                    ModifierList_Objects,
                    indexStart,
                    indexEnd,
                    transformMatrix=wMat,
                )

        return {"FINISHED"}


class APWorkflow_OT_CollectionLink_CollectionLink(bpy.types.Operator):
    bl_idname = "ap_collectionlink.collection_link"
    bl_label = "Initialize Collection Link"

    @classmethod
    def poll(self, context: bpy.types.Context):
        if context.collection is None:
            return False
        if len(context.collection.CollectionLink_Collections) < 2:
            return False
        return True

    def execute(self, context):
        coll: bpy.types.Collection = context.collection
        modifierList_coll = coll.ModifierList_Collections
        unselectedColls = []
        # handle ui selection
        for dCollItem in coll.CollectionLink_Collections:
            if dCollItem.IsSelected == False:
                unselectedColls.append(dCollItem.Donor_Collection)
        for selItem in coll.SelectedItems:
            isCollSelected = True
            if selItem.IsSelected is False:
                continue
            for unselColl in unselectedColls:
                if selItem.Donor_Collection == unselColl:
                    isCollSelected = False
                    break
            if isCollSelected is False:
                continue

            dObj = selItem.Donor_Object
            if check_donor_object_reference_property(coll, selItem):
                obj = selItem.Donor_Object_Reference

            else:
                objDataName = dObj.name + AP.Linking.COLL_LINK_DATANAME + "_Coll"
                objName = dObj.name + AP.Linking.COLL_LINK_OBJECTNAME + "_Coll"
                try:
                    dObj.data.name
                    objData = dObj.data.copy()
                    objDataName = objDataName
                    selItem.Donor_Object_Reference = obj = bpy.data.objects.new(
                        objName, objData
                    )
                except:
                    selItem.Donor_Object_Reference = obj = bpy.data.objects.new(
                        objName, None
                    )
                coll.objects.link(obj)

            dColl = selItem.Donor_Collection
            indexStart, indexEnd = get_collection_object_modifiers_indices(
                coll, dColl, dObj
            )
            if coll.CollectionLink_Manager.Use_World_Position is True:
                wMat = dObj.matrix_world
            else:
                wMat = mathutils.Matrix()
            if dObj.type == "MESH":

                AP.Linking.perform_mesh_link(
                    context,
                    obj,
                    dObj,
                    obj,
                    modifierList_coll,
                    indexStart,
                    indexEnd,
                    transformMatrix=wMat,
                )
            else:
                AP.Linking.perform_standard_link(
                    obj,
                    dObj,
                    obj,
                    modifierList_coll,
                    indexStart,
                    indexEnd,
                    transformMatrix=wMat,
                )
        return {"FINISHED"}


class APWorkflow_OT_CollectionLink_LinkAll(bpy.types.Operator):
    bl_idname = "ap_collectionlink.link_all"
    bl_label = "Execute all Links"

    @classmethod
    def poll(self, context: bpy.types.Context):
        coll = context.collection
        if coll is None:
            return False
        if (
            len(coll.CollectionLink_Objects) < 2
            and len(coll.CollectionLink_Collections) < 2
        ):
            return False
        return True

    def execute(self, context):
        try:
            bpy.ops.ap_collectionlink.collection_link()
        except:
            pass
        try:
            bpy.ops.ap_collectionlink.object_link()
        except:
            pass
        return {"FINISHED"}


class APWorkflow_OT_CollectionLink_Object_Layout(bpy.types.Operator):
    bl_idname = "ap_collectionlink.object_layout"
    bl_label = "Layout Collection Objects"

    indexStart: bpy.props.IntProperty(name="indexStart", default=-1)
    indexEnd: bpy.props.IntProperty(name="indexEnd", default=-1)
    nameTrim: bpy.props.IntProperty(name="indexEnd", default=-1)

    @classmethod
    def poll(self, context: bpy.types.Context):
        return context.collection is not None

    def draw(self, context):
        layout = self.layout
        coll = context.collection

        col = layout.column(align=True)
        col.use_property_split = True
        for x in range(self.indexStart, self.indexEnd):
            col.prop(
                data=coll.ModifierList_Objects[x],
                property="Modifier_Setting",
                text=coll.ModifierList_Objects[x].Modifier_Name[self.nameTrim :],
            )

    def execute(self, context):
        return {"FINISHED"}

    def invoke(self, context, event):
        wm = context.window_manager
        return wm.invoke_popup(self)


class APWorkflow_OT_CollectionLink_Collection_Layout(bpy.types.Operator):
    bl_idname = "ap_collectionlink.collection_layout"
    bl_label = "Layout Collection Collections"

    collIndex: bpy.props.IntProperty(name="Collection Index", default=-1)

    @classmethod
    def poll(self, context: bpy.types.Context):
        return context.collection is not None

    def draw(self, context):
        layout = self.layout
        coll = context.collection
        dColl = coll.CollectionLink_Collections[self.collIndex].Donor_Collection

        for dObj in dColl.objects:  # all_objects
            box = layout.box()
            selObjIndex = get_collection_object_index(coll, dColl, dObj)
            box.prop(
                data=coll.SelectedItems[selObjIndex],
                property="IsSelected",
                text=coll.SelectedItems[selObjIndex].Donor_Object.name,
            )

            if (
                len(dObj.modifiers) == 0
                or coll.SelectedItems[selObjIndex].IsSelected is False
            ):
                continue
            layout.use_property_split = True
            (
                indexModStart,
                indexModEnd,
            ) = get_collection_object_modifiers_indices(coll, dColl, dObj)
            col = box.column(align=True)
            nameTrim = len("CollL") + len(dObj.name) + len(dColl.name) + 3
            for x in range(indexModStart, indexModEnd):
                col.prop(
                    data=coll.ModifierList_Collections[x],
                    property="Modifier_Setting",
                    text=coll.ModifierList_Collections[x].Modifier_Name[nameTrim:],
                )
            layout.separator(factor=2)
            layout.use_property_split = False

    def execute(self, context):
        return {"FINISHED"}

    def invoke(self, context, event):
        wm = context.window_manager
        return wm.invoke_popup(self)


class TestOperator(bpy.types.Operator):
    bl_idname = "ap_collectionlink.test"
    bl_label = "test"

    def execute(self, context):
        # coll = context.collection
        # dObj = coll.CollectionLink_Objects[0].Donor_Object
        # obj = context.active_object
        # AP.Linking.performStandardLink(obj, dObj)
        # AP.Linking.perform_standard_link(
        #     bpy.data.objects["Lattice"],
        #     bpy.data.objects["Lattice.001"],
        #     bpy.data.objects["Lattice"],
        # )

        # coll: bpy.types.Collection = context.collection
        # for collItem in coll.CollectionLink_Collections:
        #     dColl = collItem.Donor_Collection
        #     if dColl is not None:
        #         coIndexStart = get_collection_object_index(coll, dColl)
        #     print(coIndexStart)
        return {"FINISHED"}


# ----------------panels------------------
class APCollectionLinkingMenu(bpy.types.Menu):

    bl_label = "AP Collection Linking Menu"
    bl_idname = "OBJECT_MT_ap_collection_linking_menu"

    def draw(self, context):
        layout = self.layout
        coll = context.collection

        # do not trigger on scene collection
        if coll is None or coll == context.scene.collection:
            return
        # operator call field,
        row = layout.row(align=True)
        row.label(text="", icon="LINKED")
        row.operator("ap_collectionlink.link_all", text="Execute All")
        row.prop(
            data=coll.CollectionLink_Manager,
            property="Use_World_Position",
            icon="WORLD",
            icon_only=True,
        )

        # object fields
        box = layout.box()
        boxRow = box.row(align=True)
        boxRow.label(text="Object Links:", icon="OBJECT_DATA")
        boxRow.operator("ap_collectionlink.object_link", text="Execute all")
        box.prop(
            data=coll.CollectionLink_Manager,
            property="Filter_Type",
            icon="FILTER",
            text="Filter by",
        )
        layout.separator(factor=1)
        donorList = coll.CollectionLink_Objects
        col = box.column(align=True)
        for item in donorList:
            colRow = col.row(align=True)
            colRow.prop(
                data=item, property="IsSelected", icon_only=True, icon="HIDE_OFF"
            )
            colRow.prop(data=item, property="Donor_Object", icon_only=True)
            if item.IsSelected is False:
                continue
            dObj = item.Donor_Object
            if dObj is None:
                continue
            if len(dObj.modifiers) == 0:
                continue
            indexStart, indexEnd = AP.Linking.derive_object_modifiers_indices(
                donorList, dObj
            )
            objLayOp = colRow.operator(
                "ap_collectionlink.object_layout", icon="OPTIONS", text=""
            )
            objLayOp.indexStart = indexStart
            objLayOp.indexEnd = indexEnd
            objLayOp.nameTrim = len(dObj.name) + len(dObj.type) + 1

        # collections
        box = layout.box()
        boxRow = box.row(align=True)
        boxRow.label(text="Collection Links:", icon="OUTLINER_COLLECTION")
        boxRow.operator(
            "ap_collectionlink.collection_link",
            text="Execute all",
        )

        col = box.column(align=True)
        for collIndex, collItem in enumerate(coll.CollectionLink_Collections):
            rowCol = col.row(align=True)
            rowCol.prop(
                data=collItem, property="IsSelected", icon_only=True, icon="HIDE_OFF"
            )
            rowCol.prop(data=collItem, property="Donor_Collection", icon_only=True)
            dColl = collItem.Donor_Collection
            if dColl is None or collItem.IsSelected is False:
                continue
            collLayOP = rowCol.operator(
                "ap_collectionlink.collection_layout", icon="OPTIONS", text=""
            )
            collLayOP.collIndex = collIndex


APCollectionLinkClasses = (
    Property_CollectionLink_Object,
    Property_CollectionLink_Collection,
    Property_CollectionLinkSelectedItems,
    Property_CollectionLink_ModList_Objects,
    Property_CollectionLink_ModList_Collections,
    Property_CollectionLink_Manager,
    APWorkflow_OT_CollectionLink_ObjectLink,
    APWorkflow_OT_CollectionLink_CollectionLink,
    APWorkflow_OT_CollectionLink_LinkAll,
    APWorkflow_OT_CollectionLink_Object_Layout,
    APWorkflow_OT_CollectionLink_Collection_Layout,
    APCollectionLinkingMenu,
    TestOperator,
)
