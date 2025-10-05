import bpy
import math
import mathutils
from . import AP_Library as AP


# ---------functions----------------
def register_properties():
    bpy.types.Object.APlink_obj = bpy.props.CollectionProperty(type=PP_Objects)
    bpy.types.Object.APlink_coll = bpy.props.CollectionProperty(type=PP_Collections)
    bpy.types.Object.APlink_manager = bpy.props.PointerProperty(type=PP_Manager)
    bpy.types.Object.APlink_obj_modlist = bpy.props.CollectionProperty(
        type=PP_Objects_ModifierList
    )
    bpy.types.Object.APlink_coll_modlist = bpy.props.CollectionProperty(
        type=PP_Collections_ModifierList
    )
    bpy.types.Object.APlink_coll_objs = bpy.props.CollectionProperty(
        type=PP_Collections_Objects
    )


def unregister_properties():
    del bpy.types.Object.APlink_manager
    del bpy.types.Object.APlink_obj
    del bpy.types.Object.APlink_obj_modlist
    del bpy.types.Object.APlink_coll
    del bpy.types.Object.APlink_coll_objs
    del bpy.types.Object.APlink_coll_modlist


def object_is_valid(obj: bpy.types.Object):
    if obj.type != "MESH" or obj.library is not None:
        return False
    return True


# call operator in panel draw function with custom getter function; custom setter now necessary for value update
def get_panel_update_helper_prop(self):
    obj = bpy.context.active_object
    update_modiferList_objects(obj)
    update_modiferList_collection(obj)
    update_slots_collections(obj.APlink_coll)
    update_slots_objects(obj.APlink_obj)
    update_selelected_collection_objects(obj)
    AP.Linking.update_color(obj)

    # bug prevention. modify custom prop by hand before reading the first time
    if obj.APlink_manager.enable_linking is False:
        obj.APlink_manager.update = ""
        obj.APlink_manager.enable_linking = True
    return self["update"]


def set_panel_update_helper_prop(self, value):
    value = bpy.context.active_object.name
    # value = "Global Settings"
    self["update"] = value


def filter_by_object_type_poll(self, object):
    obj = bpy.context.active_object
    if len(object.users_scene) == 0 or obj == object:
        return False
    if object == obj:
        return False
    for dObjItem in obj.APlink_obj:
        if object == dObjItem.donor_obj:
            return False
    return object.type == obj.type


def filter_by_collection_poll(self, object):
    obj = bpy.context.active_object
    for item in obj.APlink_coll:
        if item.donor_coll == object:
            return False
        elif len(object.objects) == 0:
            return False
        for cObj in object.objects:
            if cObj.type == "MESH":
                return True
    return False


def update_slots_objects(dObjItems=bpy.types.CollectionProperty):
    # add if no empty
    for item in dObjItems:
        if item.donor_obj is None:
            break
    else:
        dObjItems.add()

    # remove multiple empty slots
    emptySpots = []
    for index, item in enumerate(dObjItems):
        if item.donor_obj is None:
            emptySpots.append(index)
    if len(emptySpots) < 2:
        return
    for index in reversed(emptySpots):
        if index == emptySpots[0]:
            continue
        dObjItems.remove(index)


def update_slots_collections(dCollItems=bpy.types.CollectionProperty):
    # add if no empty
    for item in dCollItems:
        if item.donor_coll is None:
            break
    else:
        dCollItems.add()

    # remove multiple empty slots
    emptySpots = []
    for index, item in enumerate(dCollItems):
        if item.donor_coll is None:
            emptySpots.append(index)
    if len(emptySpots) < 2:
        return
    for index in reversed(emptySpots):
        if index == emptySpots[0]:
            continue
        dCollItems.remove(index)


def update_modiferList_objects(obj: bpy.types.Object):
    # TODO find solution for donor object rename
    # copy previous modlist state
    modifierSettings = []
    for modListItem in obj.APlink_obj_modlist:
        modifierSettings.append((modListItem.mod_name, modListItem.mod_settings))

    # fill ModifierList again and set matching entries
    obj.APlink_obj_modlist.clear()
    for objLinkItem in obj.APlink_obj:
        dObj = objLinkItem.donor_obj
        if dObj is not None:
            for dMod in dObj.modifiers:
                modListItem = obj.APlink_obj_modlist.add()
                modListItem.mod_name = dMod.name + "-" + dObj.name
                modListItem.type = dObj.type
                modListItem.modifier_type = dMod.type
                for item in modifierSettings:
                    if item[0] == modListItem.mod_name:
                        modListItem.mod_settings = item[1]


def update_modiferList_collection(obj: bpy.types.Object):
    modifierSettings = []
    for modCollItem in obj.APlink_coll_modlist:
        modifierSettings.append((modCollItem.mod_name, modCollItem.mod_settings))

    obj.APlink_coll_modlist.clear()
    for collItem in obj.APlink_coll:
        dColl = collItem.donor_coll
        if dColl is None:
            continue

        def assign_modList_item():
            for dMod in dObj.modifiers:
                modListItem = obj.APlink_coll_modlist.add()
                modListItem.mod_name = dMod.name + "-" + dObj.name + "-" + dColl.name
                modListItem.type = dObj.type
                for item in modifierSettings:
                    if item[0] == modListItem.mod_name:
                        modListItem.mod_settings = item[1]

        if collItem.include_coll_children is False:
            for dObj in dColl.objects:
                assign_modList_item()
        else:
            for dObj in dColl.all_objects:
                assign_modList_item()


def update_selelected_collection_objects(obj: bpy.types.Object):
    # copy previous state
    selItemList = []
    for baItem in obj.APlink_coll_objs:
        selItemList.append(
            (
                baItem.donor_obj,
                baItem.is_selected,
                baItem.donor_coll,
            )
        )
    obj.APlink_coll_objs.clear()
    # reconstruct item list and copy settings
    for collItem in obj.APlink_coll:
        dColl = collItem.donor_coll
        if dColl is None:
            continue

        def assign_sel_obj():
            item = obj.APlink_coll_objs.add()
            item.donor_obj = dObj
            item.donor_coll = dColl
            if dObj == obj:
                item.is_selected = False
                return
            for baItem in selItemList:
                if baItem[0] == dObj and baItem[2] == dColl:
                    item.is_selected = baItem[1]
                    return

        if collItem.include_coll_children is False:
            for dObj in dColl.objects:
                assign_sel_obj()
        else:
            for dObj in dColl.all_objects:
                assign_sel_obj()


################ ANCHOR Properties
class PP_Manager(bpy.types.PropertyGroup):
    # property for custom getter/ setter -> operator call from panel draw function
    update: bpy.props.StringProperty(
        name="update Helper",
        default="",
        get=get_panel_update_helper_prop,
        set=set_panel_update_helper_prop,
    )
    enable_linking: bpy.props.BoolProperty(name="Enable Link", default=False)
    filter_type: bpy.props.EnumProperty(
        items=AP.Linking.selection_by_type,
        name="Filter type",
        default=AP.Linking.FILTER_NONE,
    )
    override_mods: bpy.props.EnumProperty(
        items=AP.Linking.set_enum_modSettings_list, name="Modifier Setting"
    )
    override_use_coll_children: bpy.props.BoolProperty(default=False)
    clear_all_mods: bpy.props.BoolProperty(name="Clear all Modifiers", default=True)
    use_world_space: bpy.props.BoolProperty(name="Use World Space", default=True)
    saved_color: bpy.props.FloatVectorProperty(
        name="Saved Object Color", size=4, default=(1.0, 1.0, 1.0, 1.0)
    )
    flag_color: bpy.props.BoolProperty(name="is tinted", default=False)
    use_safe_stack: bpy.props.BoolProperty(name="Use Safe Stack", default=False)


class PP_Objects(bpy.types.PropertyGroup):
    donor_obj: bpy.props.PointerProperty(
        type=bpy.types.Object,
        poll=filter_by_object_type_poll,
    )
    is_selected: bpy.props.BoolProperty(name="Selected", default=True)

    mod_list: bpy.props.StringProperty(name="Modifier List")

    clear_all_mods: bpy.props.BoolProperty(name="Clear all Modifiers", default=True)

    use_world_space: bpy.props.BoolProperty(name="Use World Space", default=True)
    custom_offset: bpy.props.FloatVectorProperty(name="Custom Offset")
    custom_scale: bpy.props.FloatVectorProperty(name="Custom Scale", default=(1, 1, 1))
    custom_rotation: bpy.props.FloatVectorProperty(name="Custom Rotation")


class PP_Objects_ModifierList(bpy.types.PropertyGroup):
    mod_settings: bpy.props.EnumProperty(
        items=AP.Linking.set_enum_modSettings_list, name="Modifier Setting"
    )
    mod_name: bpy.props.StringProperty(name="Modifier Name")
    type: bpy.props.StringProperty(name="Object type")
    modifier_type: bpy.props.StringProperty(name="Object type")


class PP_Collections(bpy.types.PropertyGroup):
    donor_coll: bpy.props.PointerProperty(
        type=bpy.types.Collection, poll=filter_by_collection_poll
    )
    include_coll_children: bpy.props.BoolProperty(
        name="Include Collection Children", default=False
    )
    clear_all_mods: bpy.props.BoolProperty(name="Clear all Modifiers", default=True)
    apply_all_mods: bpy.props.BoolProperty(name="Apply all Modifiers", default=True)
    is_selected: bpy.props.BoolProperty(name="Is Selected", default=True)

    objs_list: bpy.props.StringProperty(name="Collection Objects List")


class PP_Collections_Objects(bpy.types.PropertyGroup):
    is_selected: bpy.props.BoolProperty(name="Selected", default=True)
    donor_obj: bpy.props.PointerProperty(type=bpy.types.Object)
    donor_coll: bpy.props.PointerProperty(type=bpy.types.Collection)

    use_world_space: bpy.props.BoolProperty(name="Use World Space", default=False)
    custom_offset: bpy.props.FloatVectorProperty(name="Custom Offset")
    custom_scale: bpy.props.FloatVectorProperty(name="Custom Scale", default=(1, 1, 1))
    custom_rotation: bpy.props.FloatVectorProperty(name="Custom Rotation")


class PP_Collections_ModifierList(bpy.types.PropertyGroup):
    mod_settings: bpy.props.EnumProperty(
        items=AP.Linking.set_enum_modSettings_list, name="Modifier Setting"
    )
    mod_name: bpy.props.StringProperty(name="Modifier Name")
    type: bpy.props.StringProperty(name="Object type")


####################### ANCHOR Operators
class OT_ActivateLink(bpy.types.Operator):
    bl_idname = "ap_meshlink.activate_object_link"
    bl_label = "Activate Object Link"

    donor_obj_index: bpy.props.IntProperty(name="Donor Object Index", default=-1)

    @classmethod
    def poll(self, context: bpy.types.Context):
        return context.active_object is not None

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        # initial checks
        if self.donor_obj_index == -1:
            self.report({"ERROR"}, "Invalid Donor Object Index")
            return {"CANCELLED"}
        dObj = obj.APlink_obj[self.donor_obj_index].donor_obj
        if dObj is None:
            self.report({"ERROR"}, "No Donor Object found")
            return {"CANCELLED"}

        if obj.APlink_manager.use_safe_stack == True:
            bpy.ops.ap_asset.safe_state_add()

        if obj.APlink_obj[self.donor_obj_index].clear_all_mods is True:
            for mod in reversed(obj.modifiers):
                obj.modifiers.remove(mod)

        tran_mat = AP.Linking.derive_transformMatrix_object(obj, self.donor_obj_index)
        modList = obj.APlink_obj_modlist
        mIndexS, mIndexE = AP.Linking.derive_object_modifiers_indices(modList, dObj)
        if obj.APlink_obj[self.donor_obj_index].use_world_space == False:
            AP.Linking.perform_mesh_link(
                context,
                obj,
                dObj,
                obj,
                modList,
                mIndexS,
                mIndexE,
                transformMatrix=tran_mat,
            )
        else:
            wMat = dObj.matrix_world
            tran_mat = wMat @ tran_mat
            AP.Linking.perform_mesh_link(
                context,
                obj,
                dObj,
                obj,
                modList,
                mIndexS,
                mIndexE,
                transformMatrix=tran_mat,
            )

        return {"FINISHED"}


class OT_ActivateMultiLink(bpy.types.Operator):
    bl_idname = "ap_meshlink.activate_multi_object_link"
    bl_label = "Activate Multi Object Link"

    use_safe_stack: bpy.props.BoolProperty(name="Use Safe Stack", default=False)

    @classmethod
    def poll(self, context: bpy.types.Context):
        if context.active_object is None:
            return False
        if len(context.active_object.APlink_obj) < 2:
            return False
        return True

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        scene = context.scene
        copyObjs = []
        modList = obj.APlink_obj_modlist

        if obj.APlink_manager.clear_all_mods is True:
            for mod in reversed(obj.modifiers):
                obj.modifiers.remove(mod)

        # do linking for each donor object
        for index, meshLinkItem in enumerate(obj.APlink_obj):
            dObj = meshLinkItem.donor_obj
            if dObj is None:
                continue
            if meshLinkItem.is_selected == False:
                continue
            cObjData = bpy.data.meshes.new(dObj.name + "CopyData")
            cObj = bpy.data.objects.new(dObj.name + "Copy", cObjData)
            copyObjs.append(cObj)
            scene.collection.objects.link(cObj)
            tran_mat = AP.Linking.derive_transformMatrix_object(obj, index)
            mIndexS, mIndexE = AP.Linking.derive_object_modifiers_indices(modList, dObj)
            if meshLinkItem.use_world_space == False:
                AP.Linking.perform_mesh_link(
                    context,
                    obj,
                    dObj,
                    cObj,
                    modList,
                    mIndexS,
                    mIndexE,
                    applyAll=obj.APlink_manager.apply_all_mods,
                    transformMatrix=tran_mat,
                )
            else:
                wMat = dObj.matrix_world
                tran_mat = wMat @ tran_mat
                AP.Linking.perform_mesh_link(
                    context,
                    obj,
                    dObj,
                    cObj,
                    modList,
                    mIndexS,
                    mIndexE,
                    applyAll=obj.APlink_manager.apply_all_mods,
                    transformMatrix=tran_mat,
                )
        # check if linking has actually been performed
        if len(copyObjs) == 0:
            return {"CANCELLED"}

        if self.use_safe_stack == True:
            bpy.ops.ap_asset.safe_state_add()
        # check and set context for object join-> assume operator always called from menu and active object. all objs are editable
        jointObj = copyObjs[0]
        copyObjsData = [obj.data for obj in copyObjs]
        if len(copyObjs) > 1:
            bpy.ops.object.join(
                {"active_object": jointObj, "selected_editable_objects": copyObjs}
            )
        del copyObjs
        objData = obj.data
        objDataName = obj.data.name
        obj.data.user_remap(jointObj.data)
        bpy.data.meshes.remove(objData)
        for index, data in enumerate(copyObjsData):
            if index == 0:
                continue
            bpy.data.meshes.remove(data)
        obj.data.name = objDataName
        obj.data.update()
        bpy.data.objects.remove(jointObj)

        if obj.APlink_manager.apply_all_mods is False:
            for meshLinkItem in obj.APlink_obj:
                dObj = meshLinkItem.donor_obj
                if dObj is not None:
                    mIndexS, mIndexE = AP.Linking.derive_object_modifiers_indices(
                        modList, dObj
                    )
                    AP.Linking.transfer_carry_modifiers(
                        modList, obj, dObj, mIndexS, mIndexE
                    )

        return {"FINISHED"}


class OT_ActivateCollectionLink(bpy.types.Operator):
    bl_idname = "ap_meshlink.activate_collection_link"
    bl_label = "Activate Collection MeshLink"

    mesh_link_index: bpy.props.IntProperty(
        name="Collection Mesh Link Index", default=-1
    )
    use_safe_stack: bpy.props.BoolProperty(name="Use Safe Stack", default=False)

    @classmethod
    def poll(self, context: bpy.types.Context):
        return context.active_object

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        coll = obj.APlink_coll[self.mesh_link_index].donor_coll
        scene = context.scene
        donorObjs = []
        copyObjs = []
        # initial checks
        if self.mesh_link_index < 0:
            self.report({"ERROR"}, "Invalid Index")
            return {"CANCELLED"}

        if obj.APlink_coll[self.mesh_link_index].include_coll_children is False:
            for dObj in coll.objects:
                if not object_is_valid(dObj):
                    continue
                selIndex = AP.Linking.derive_selected_collection_object_index(
                    obj.APlink_coll, dObj, coll
                )
                if obj.APlink_coll_objs[selIndex].is_selected == False:
                    continue
                donorObjs.append(dObj)
        else:
            for dObj in coll.all_objects:
                if not object_is_valid(dObj):
                    continue
                selIndex = AP.Linking.derive_selected_collection_object_index(
                    obj.APlink_coll, dObj, coll
                )
                if obj.APlink_coll_objs[selIndex].is_selected == False:
                    continue
                donorObjs.append(dObj)

        if (
            obj.APlink_coll[self.mesh_link_index].clear_all_mods is True
            or obj.APlink_manager.clear_all_mods is True
        ):
            for mod in reversed(obj.modifiers):
                obj.modifiers.remove(mod)

        # perform mesh links
        for dObj in donorObjs:
            cObjData = bpy.data.meshes.new(dObj.name + "CopyData")
            cObj = bpy.data.objects.new(dObj.name + "Copy", cObjData)
            copyObjs.append(cObj)
            scene.collection.objects.link(cObj)
            tran_mat = AP.Linking.derive_transformMatrix_collection(
                obj, self.mesh_link_index
            )
            wMat = dObj.matrix_world
            tran_mat = wMat @ tran_mat
            modifierList = obj.APlink_coll_modlist
            indexStart, indexEnd = AP.Linking.derive_modifier_coll_object_indices(
                obj, dObj, coll
            )
            applyall = (
                obj.APlink_coll[self.mesh_link_index].apply_all_mods
                or obj.APlink_manager.apply_all_mods
            )
            AP.Linking.perform_mesh_link(
                context,
                obj,
                dObj,
                cObj,
                modifierList,
                indexStart,
                indexEnd,
                applyAll=applyall,
                transformMatrix=tran_mat,
            )

        if len(copyObjs) == 0:
            return {"CANCELLED"}

        if self.use_safe_stack == True:
            bpy.ops.ap_asset.safe_state_add()

        # check and set context for object join-> assume operator always called from menu and active object. all objs are editable
        jointObj = copyObjs[0]
        copyObjsData = [obj.data for obj in copyObjs]
        if len(copyObjs) > 1:
            bpy.ops.object.join(
                {"active_object": jointObj, "selected_editable_objects": copyObjs}
            )
        del copyObjs
        objData = obj.data
        objDataName = obj.data.name
        obj.data.user_remap(jointObj.data)
        bpy.data.meshes.remove(objData)
        for index, data in enumerate(copyObjsData):
            if index == 0:
                continue
            bpy.data.meshes.remove(data)
        obj.data.name = objDataName
        obj.data.update()
        bpy.data.objects.remove(jointObj)

        return {"FINISHED"}


class OT_ActivateMultiCollectionLink(bpy.types.Operator):
    bl_idname = "ap_meshlink.activate_multi_collection_link"
    bl_label = "Activate all Collection MeshLinks"

    use_safe_stack: bpy.props.BoolProperty(name="Use Safe Stack", default=False)

    @classmethod
    def poll(self, context: bpy.types.Context):
        if context.active_object is None:
            return False
        if len(context.active_object.APlink_coll) < 2:
            return False
        return True

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        collObjs = []
        for index, collItem in enumerate(obj.APlink_coll):
            if collItem.donor_coll is None or collItem.is_selected is False:
                continue
            bpy.ops.ap_meshlink.activate_collection_link(mesh_link_index=index)
            collObjData = obj.data.copy()
            collObj = bpy.data.objects.new("CollObj_" + str(index), collObjData)
            for mod in obj.modifiers:
                collMod = collObj.modifiers.new(mod.name, mod.type)
                AP.Linking.copyAttributes(collMod, mod)
            collObjs.append(collObj)
        if len(collObjs) < 2:
            if len(collObjs) == 0:
                return {"CANCELLED"}
            collObjData = collObjs[0].data
            bpy.data.objects.remove(collObjs[0])
            bpy.data.meshes.remove(collObjData)
            return {"CANCELLED"}

        if self.use_safe_stack == True:
            bpy.ops.ap_asset.safe_state_add()

        collObjs.append(obj)
        bpy.ops.object.join(
            {"active_object": obj, "selected_editable_objects": collObjs}
        )
        collObjs.pop()
        for collObj in collObjs:
            for dMod in collObj.modifiers:
                mod = obj.modifiers.get(dMod.name)
                if mod is None:
                    mod = obj.modifiers.new(dMod.name, dMod.type)
                    AP.Linking.copyAttributes(mod, dMod)
        for collObj in reversed(collObjs):
            collObjData = collObj.data
            bpy.data.objects.remove(collObj)
            bpy.data.meshes.remove(collObjData)
        return {"FINISHED"}


class OT_ActivateAllLinks(bpy.types.Operator):
    bl_idname = "ap_meshlink.activate_all_links"
    bl_label = "Activate all Object Links"

    use_safe_stack: bpy.props.BoolProperty(name="Use Safe Stack", default=False)

    @classmethod
    def poll(self, context: bpy.types.Context):
        return context.active_object

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        try:
            bpy.ops.ap_meshlink.activate_multi_object_link()
        except:
            try:
                bpy.ops.ap_meshlink.activate_multi_collection_link()
            except:
                return {"CANCELLED"}

            if self.use_safe_stack == True:
                bpy.ops.ap_asset.safe_state_add()
            return {"FINISHED"}

        if self.use_safe_stack == True:
            bpy.ops.ap_asset.safe_state_add()

        allObjData = obj.data.copy()
        allObj = bpy.data.objects.new(obj.name + "All", allObjData)
        for mod in obj.modifiers:
            dMod = allObj.modifiers.get(mod.name)
            if dMod is None:
                dMod = allObj.modifiers.new(mod.name, mod.type)
            AP.Linking.copyAttributes(dMod, mod)
        try:
            bpy.ops.ap_meshlink.activate_multi_collection_link()
        except:
            allObjData = allObj.data
            bpy.data.objects.remove(allObj)
            bpy.data.meshes.remove(allObjData)
            return {"FINISHED"}
        bpy.ops.object.join(
            {"active_object": obj, "selected_editable_objects": [obj, allObj]}
        )
        for allMod in allObj.modifiers:
            mod = obj.modifiers.get(allMod.name)
            if mod is None:
                mod = obj.modifiers.new(allMod.name, allMod.type)
            AP.Linking.copyAttributes(mod, allMod)
        allObjData = allObj.data
        bpy.data.objects.remove(allObj)
        bpy.data.meshes.remove(allObjData)
        return {"FINISHED"}


class OT_AdvancedOptions_Objects(bpy.types.Operator):
    bl_idname = "ap_meshlink.advanced_options_objects"
    bl_label = "Display advanced object link options"

    index: bpy.props.IntProperty("Index", default=-1)

    @classmethod
    def poll(self, context: bpy.types.Context):
        return context.active_object

    def draw(self, context):
        obj = context.active_object
        dObj = obj.APlink_obj[self.index].donor_obj
        layout = self.layout
        # layout.scale_y = 0.3
        LinkItem = context.active_object.APlink_obj[self.index]
        # custom transform
        box = layout.box()
        col = box.column(align=True)
        col.label(text="Custom Transforms")
        flowColumn = box.column_flow(columns=3, align=True)
        flowColumn.prop(
            LinkItem,
            "custom_offset",
            text="Offset",
        )
        flowColumn.prop(LinkItem, "custom_rotation", text="Rot")
        flowColumn.prop(LinkItem, "custom_scale", text="Scale")
        layout.separator(factor=2)

        # modifier list
        # layout.alignment = "LEFT"
        box = layout.box()
        col = box.column()
        col.label(text="Modifiers", icon="MODIFIER")
        col.use_property_split = True
        indexStart, indexEnd = AP.Linking.derive_object_modifiers_indices(
            obj.APlink_obj, dObj
        )
        if indexStart == indexEnd:
            return
        nameClamp = len(dObj.name) + 1
        for x in range(indexStart, indexEnd):
            col.prop(
                data=obj.APlink_obj_modlist[x],
                property="mod_settings",
                text=obj.APlink_obj_modlist[x].mod_name[:-nameClamp],
                # why not working???
                # icon="MOD_" + obj.APlink_obj_modlist[x].modifier_type,
                # icon_only=True,
            )

    # necessary for call
    def execute(self, context):
        return {"FINISHED"}

    def invoke(self, context, event):
        wm = context.window_manager
        # return wm.invoke_props_dialog(self)
        return wm.invoke_popup(self)


class OT_AdvancedOptions_Collections(bpy.types.Operator):
    bl_idname = "ap_meshlink.advanced_options_collections"
    bl_label = "Display advanced object collection link options"

    donor_coll_index: bpy.props.IntProperty("Index", default=-1)

    def draw_header(self, context):
        layout = self.layout
        obj = context.active_object
        if obj is None:
            return
        layout.prop(
            data=obj.APlink_manager,
            property="update",
            icon_only=True,
            emboss=False,
            icon="OUTLINER_OB_MESH",
        )

    @classmethod
    def poll(self, context: bpy.types.Context):
        return context.active_object

    def draw(self, context):
        obj = context.active_object
        layout = self.layout
        dCollItem = obj.APlink_coll[self.donor_coll_index]
        dColl = dCollItem.donor_coll

        def draw_sel_items():
            if not object_is_valid(dObj):
                return

            selIndex = AP.Linking.derive_selected_collection_object_index(
                obj.APlink_coll, dObj, dColl
            )
            selObjItem = obj.APlink_coll_objs[selIndex]
            box = layout.box()
            box.prop(
                data=selObjItem,
                property="is_selected",
                text=selObjItem.donor_obj.name,
                # icon="OBJECT_DATA",
            )
            if selObjItem.is_selected == False:
                return

            # modifiers
            (
                indexModStart,
                indexModEnd,
            ) = AP.Linking.derive_modifier_coll_object_indices(obj, dObj, dColl)
            if indexModStart == indexModEnd:
                return
            col = box.column(align=True)
            col.use_property_split = True
            for x in range(indexModStart, indexModEnd):
                nameClamp = len(dColl.name) + len(dObj.name) + 2
                col.prop(
                    data=obj.APlink_coll_modlist[x],
                    property="mod_settings",
                    text=obj.APlink_coll_modlist[x].mod_name[:-nameClamp],
                )
            layout.use_property_split = False

        if dCollItem.include_coll_children is False:
            for dObj in dColl.objects:
                draw_sel_items()
        else:
            for dObj in dColl.all_objects:
                draw_sel_items()

    # necessary for call
    def execute(self, context):
        return {"FINISHED"}

    def invoke(self, context, event):
        wm = context.window_manager
        # return wm.invoke_props_dialog(self)
        return wm.invoke_popup(self)


# ----------------Panels--------------------
class PA_APAssetLinkMenu(bpy.types.Menu):
    bl_label = "AP Asset Linking"
    bl_idname = "OBJECT_MT_ap_asset_linking_menu"

    def draw(self, context):
        layout = self.layout
        # layout.alignment = "RIGHT"
        obj = context.active_object

        if obj is None:
            return
        # global Mesh Link settings
        col = layout.column(align=True)
        row = col.row(align=True)
        row.label(text="", icon="LINK_BLEND")
        row.operator("ap_meshlink.activate_all_links", text="Execute all")

        row.prop(
            data=obj.APlink_manager,
            property="override_mods",
            icon="MODIFIER",
        )
        row.prop(
            data=obj.APlink_manager,
            property="clear_all_mods",
            icon="MODIFIER_OFF",
            text="",
        )

        row.prop(
            data=obj.APlink_manager,
            property="use_safe_stack",
            icon="TEMP",
            text="",
        )

        # objects
        meshBox = layout.box()
        meshBoxRow = meshBox.row(align=True)
        meshBoxRow.label(text="Mesh Links:", icon="OBJECT_DATAMODE")
        meshBoxRow.row(align=True).operator(
            "ap_meshlink.activate_multi_object_link",
            text="Execute all",
        )

        for selItemCount, LinkItem in enumerate(obj.APlink_obj):
            # global mesh link container settings

            box = meshBox.box()
            row = box.row(align=True)
            row.prop(
                data=LinkItem,
                property="is_selected",
                icon="HIDE_OFF",
                icon_only=True,
            )
            row.prop(data=LinkItem, property="donor_obj", icon_only=True)
            dObj = LinkItem.donor_obj
            if dObj is None or LinkItem.is_selected == False:
                continue

            activateOperator = row.operator(
                operator="ap_meshlink.activate_object_link", text="Execute Link"
            )
            activateOperator.donor_obj_index = selItemCount
            row = box.row(align=True)

            row.prop(
                data=LinkItem,
                property="use_world_space",
                icon="WORLD",
                text="World Space",
            )
            row.prop(
                data=LinkItem,
                property="clear_all_mods",
                icon="MODIFIER_OFF",
                text="Clear Modifier",
            )

            advancedOptions = row.operator(
                "ap_meshlink.advanced_options_objects",
                icon="OPTIONS",
                text="",
            )
            advancedOptions.index = selItemCount
        layout.separator(factor=2)

        # collections
        collBox = layout.box()
        collBoxRow = collBox.row(align=True)
        collBoxRow.row(align=True).label(
            text="Collection Links:", icon="OUTLINER_COLLECTION"
        )
        collBoxRow.row(align=True).operator(
            "ap_meshlink.activate_multi_collection_link",
            text="Execute all",
        )
        selItemCount = 0
        for collLinkCount, dCollItem in enumerate(obj.APlink_coll):
            # global mesh link container settings
            # layout.label(text="Object Coollection Link: " + str(collLinkCount))
            box = collBox.box()
            row = box.row(align=True)
            row.prop(
                data=dCollItem, property="is_selected", icon="HIDE_OFF", icon_only=True
            )
            row.prop(data=dCollItem, property="donor_coll", icon_only=True)
            if dCollItem.is_selected == False or dCollItem.donor_coll is None:
                continue
            if len(dCollItem.donor_coll.objects) == 0:
                row = box.row(align=True)
                row.label(text="- No usable objects in collection")
                continue
            collectionMeshLinkOp = row.operator(
                operator="ap_meshlink.activate_collection_link",
                text="Execute Link",
            )
            if dCollItem.is_selected == False:
                selItemCount += 1
                continue
            collectionMeshLinkOp.mesh_link_index = selItemCount
            selItemCount += 1
            row = box.row(align=True)
            row.prop(
                dCollItem, "include_coll_children", icon="CON_CHILDOF", text="Children"
            )
            row.prop(dCollItem, "clear_all_mods", icon="MODIFIER_OFF", text="Clear")
            row.prop(dCollItem, "override_mods", icon="MODIFIER")

            dColl = dCollItem.donor_coll
            if dColl is None:
                continue

            optionsOp = row.operator(
                operator="ap_meshlink.advanced_options_collections",
                icon="OPTIONS",
                text="",
            )
            optionsOp.donor_coll_index = collLinkCount


APMeshLinkClasses = (
    PP_Objects,
    PP_Collections,
    PP_Manager,
    PP_Objects_ModifierList,
    PP_Collections_ModifierList,
    PP_Collections_Objects,
    OT_ActivateLink,
    OT_ActivateMultiLink,
    OT_ActivateCollectionLink,
    OT_ActivateMultiCollectionLink,
    OT_ActivateAllLinks,
    OT_AdvancedOptions_Objects,
    OT_AdvancedOptions_Collections,
    PA_APAssetLinkMenu,
)
