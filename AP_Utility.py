import bpy
from . import AP_Library as AP
import math
import mathutils
import os


def registerPropGroups():
    bpy.types.Scene.AP_Utility = bpy.props.PointerProperty(type=Utility_Properties)


def unregisterPropGroups():
    del bpy.types.Scene.AP_Utility


def get_update_helper_prop(self):
    if self.Update_Initializer == False:
        set_update_helper_prop(self, "")
        self.Update_Initializer = True
    return self["Update"]


def set_update_helper_prop(self, value):
    value = self.id_data.name
    self["Update"] = value


class Utility_Properties(bpy.types.PropertyGroup):
    batchImportPath: bpy.props.StringProperty(
        name="Assets Directory", subtype="DIR_PATH"
    )
    assetType: bpy.props.EnumProperty(
        items=[("fbx", "fbx", ""), ("obj", "obj", "")], name="Object Type"
    )
    textureType: bpy.props.EnumProperty(
        items=[
            ("png", "png", ""),
            ("tga", "tga", ""),
            ("jpg", "jpg", ""),
            ("exr", "exr", ""),
        ],
        name="Texture Type",
    )
    prefixMatch: bpy.props.StringProperty(name="Prefix")
    searchFolderChildren: bpy.props.BoolProperty(name="Sub Directories", default=False)
    UnifiedSizeFactor: bpy.props.FloatProperty(name="Unified Size factor", default=1)


class APWorkflow_AutoSmoothOn(bpy.types.Operator):
    """Tooltip"""

    bl_idname = "ap_utility.turn_on_auto_smooth"
    bl_label = "Use Auto Smooth"

    @classmethod
    def poll(cls, context):
        return len(context.selected_objects) != 0 or context.active_object is not None

    def execute(self, context):
        obj = context.active_object
        if obj is not None:
            obj.select_set(True)
        selectedObj = context.selected_objects
        for selObj in selectedObj:
            if selObj.type != "MESH":
                continue
            selObj.data.use_auto_smooth = True
            selObj.data.auto_smooth_angle = 3.141593
        return {"FINISHED"}


class APWorkflow_deselectObjectsByVertexColor(bpy.types.Operator):
    """Tooltip"""

    bl_idname = "object.deselct_object_by_vertex_color"
    bl_label = "Deselect by Vertex Colors"

    @classmethod
    def poll(cls, context):
        return len(context.selected_objects) != 0

    def execute(self, context):
        selectedObjects = context.selected_objects
        for obj in selectedObjects:
            if obj.type != "MESH":
                obj.select_set(False)
                continue
            if obj.data.vertex_colors.active_index == -1:
                obj.select_set(False)
        return {"FINISHED"}


bbOriginEnum = [
    ("-1", "Floor", "desc"),
    ("0", "Left Front Bottom", "desc"),
    ("1", "Left Front Ceiling", "desc"),
    ("2", "Left Back Ceiling", "desc"),
    ("3", "Left Back Bottom", "desc"),
    ("4", "Right Front Bottom", "desc"),
    ("5", "Right Front Ceiling", "desc"),
    ("6", "Right Back Ceiling", "desc"),
    ("7", "Right Back Bottom", "desc"),
]


class APWorkflow_OT_Bounding_Box_Origin(bpy.types.Operator):
    bl_idname = "object.origintoboundingbox"
    bl_label = "Origin to Bounding Box"

    setting: bpy.props.EnumProperty(
        items=bbOriginEnum, name="Bounding Box Origin Setting", default="0"
    )

    @classmethod
    def poll(self, context):
        return context.active_object

    def execute(self, context: bpy.types.Context):
        prevCursorLoc = context.scene.cursor.location.copy()  # get values not pointer
        context.active_object.select_set(True)
        selObjs = context.selected_objects

        def bounding_box_verts(index):
            for obj in selObjs:
                bb = obj.bound_box
                point = mathutils.Vector(bb[index])
                point = obj.matrix_world @ point
                context.scene.cursor.location = point
                bpy.ops.object.origin_set(
                    {"selected_editable_objects": [obj]},
                    type="ORIGIN_CURSOR",
                )

        if self.setting == "-1":
            for obj in selObjs:
                bb = obj.bound_box
                bb0V = mathutils.Vector(bb[0])
                bb7V = mathutils.Vector(bb[7])
                midPoint = bb0V + 0.5 * (bb7V - bb0V)
                midPoint = obj.matrix_world @ midPoint
                context.scene.cursor.location = midPoint
                bpy.ops.object.origin_set(
                    {"selected_editable_objects": [obj]},
                    type="ORIGIN_CURSOR",
                )

        elif self.setting == "0":
            bounding_box_verts(0)
        elif self.setting == "1":
            bounding_box_verts(1)
        elif self.setting == "2":
            bounding_box_verts(2)
        elif self.setting == "3":
            bounding_box_verts(3)
        elif self.setting == "4":
            bounding_box_verts(4)
        elif self.setting == "5":
            bounding_box_verts(5)
        elif self.setting == "6":
            bounding_box_verts(6)
        elif self.setting == "7":
            bounding_box_verts(7)

        context.scene.cursor.location = prevCursorLoc
        return {"FINISHED"}


class APWorkflow_OT_CursorOffsetToWorldCenter(bpy.types.Operator):
    bl_idname = "object.cursoroffsettoworldcenter"
    bl_label = "CursorOffsetToWorldCenter"

    @classmethod
    def poll(self, context):
        return len(context.selected_objects) != 0 or context.active_object is not None

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        if obj is not None:
            obj.select_set(True)
        selObjs = context.selected_objects
        cursorLoc = context.scene.cursor.location
        for selObj in selObjs:
            selObj.location -= cursorLoc
        return {"FINISHED"}


class APWorkflow_OT_CursorOffsetFromActive(bpy.types.Operator):
    bl_idname = "object.cursoroffsetfromactive"
    bl_label = "CursorOffsetFromActive"

    @classmethod
    def poll(self, context):
        return context.active_object or context.active_object is not None

    def execute(self, context: bpy.types.Context):
        obj = context.active_object
        if obj is not None:
            obj.select_set(True)
        selObj = context.selected_objects
        cursorLoc = context.scene.cursor.location
        activeLocation = context.active_object.location
        offset = activeLocation - cursorLoc
        for obj in selObj:
            obj.location -= offset
        return {"FINISHED"}


class APWorkflow_OT_ModifierMultiEdit(bpy.types.Operator):
    bl_idname = "object.modifiermultiedit"
    bl_label = "Modifier Multi Edit"

    @classmethod
    def poll(self, context):
        if len(context.selected_objects) < 2:
            return False
        elif context.active_object is None:
            return False
        elif context.active_object.modifiers.active is None:
            return False
        return True

    def execute(self, context):
        activeObj = context.active_object
        selObjects = [
            obj
            for obj in context.selected_objects
            if obj != activeObj and obj.type == activeObj.type
        ]
        activeMod = activeObj.modifiers.active
        # modifiy by name
        for obj in selObjects:
            for mod in obj.modifiers:
                if mod.name == activeMod.name:
                    AP.Linking.copyAttributes(mod, activeMod)
        return {"FINISHED"}


class APWorkflow_OT_Set_Boolean_Mod_Visibility(bpy.types.Operator):
    bl_idname = "object.set_boolean_mod_visibility"
    bl_label = "Set Boolean Mod visibility"

    isVisible: bpy.props.BoolProperty(default=True)

    @classmethod
    def poll(self, context):
        return context.selected_objects

    def execute(self, context):
        for obj in context.selected_objects:
            if obj.type != "MESH":
                continue
            for mod in obj.modifiers:
                if mod.type == "BOOLEAN":
                    if self.isVisible:
                        mod.show_viewport = True
                    else:
                        mod.show_viewport = False
        return {"FINISHED"}


class APWorkflow_OT_Set_Boolean_Solver(bpy.types.Operator):
    bl_idname = "object.set_boolean_solver"
    bl_label = "Set Boolean Solver"

    isExact: bpy.props.BoolProperty(default=True)

    @classmethod
    def poll(self, context):
        return context.selected_objects

    def execute(self, context):
        for obj in context.selected_objects:
            if obj.type != "MESH":
                continue
            for mod in obj.modifiers:
                if mod.type == "BOOLEAN":
                    if self.isExact:
                        mod.solver = "EXACT"
                    else:
                        mod.solver = "FAST"
        return {"FINISHED"}


class APWorkflow_OT_Apply_Non_Bool_Mods(bpy.types.Operator):
    bl_idname = "object.applynonboolmods"
    bl_label = "Apply Non Bool Mods"

    @classmethod
    def poll(self, context):
        return context.selected_objects

    def execute(self, context):
        # # wtf is this not working???????????????
        # selObjs = context.selected_objects
        # for obj in reversed(selObjs):
        #     if obj.type != "MESH":
        #         continue
        #     print("Object = ", obj.name)
        #     # obj.modifiers.update()
        #     # obj.data.update()
        #     counter = 0
        #     while len(obj.modifiers) > 0 and counter < 20:
        #         print(obj.modifiers[0].name)
        #         if obj.modifiers[0].type == "BOOLEAN":
        #             print("break at ", obj.modifiers[0])
        #             break
        #         bpy.ops.object.modifier_apply(
        #             {"active_object": obj, "selected_objects": [obj]},
        #             modifier=obj.modifiers[0].name,
        #         )
        #         # obj.modifiers.update()
        #         # obj.data.update()
        #         # counter += 1
        #     # if counter == 20:
        #     # print(counter)
        # print(counter)  # wtf. blender crash when no code after for loop??????
        selObjs = context.selected_objects
        for obj in selObjs:
            if obj.type != "MESH":
                continue
            context.view_layer.objects.active = obj
            for mod in obj.modifiers:  # interesting, this works......
                if mod.type == "BOOLEAN":
                    break
                else:
                    bpy.ops.object.modifier_apply(
                        modifier=mod.name
                    )  # override is not correctly working
        return {"FINISHED"}


class APWorkflow_OT_BatchImportFBX(bpy.types.Operator):
    bl_idname = "object.batchimportobjects"
    bl_label = "batch Import Objects"

    @classmethod
    def poll(self, context):
        return os.path.isdir(context.scene.AP_Utility.batchImportPath)

    def execute(self, context):
        path = context.scene.AP_Utility.batchImportPath
        assetType = context.scene.AP_Utility.assetType
        prefix = context.scene.AP_Utility.prefixMatch

        if context.scene.AP_Utility.searchFolderChildren == True:
            assetList = AP.Utility.multilevel_paths_Iterator(path, assetType)
        else:
            assetList = AP.Utility.paths_Iterator(path, assetType)

        if assetType == "fbx":
            for fbx in assetList:
                if bpy.path.basename(fbx).startswith(prefix):
                    bpy.ops.import_scene.fbx(filepath=fbx, use_image_search=False)

        if assetType == "obj":
            for obj in assetList:
                if bpy.path.basename(obj).startswith(prefix):
                    bpy.ops.import_scene.obj(filepath=fbx, use_image_search=False)

        return {"FINISHED"}


class APWorkflow_OT_BatchImportTextures(bpy.types.Operator):
    bl_idname = "object.batchimporttextures"
    bl_label = "batchImportTextures"

    @classmethod
    def poll(self, context):
        return os.path.isdir(context.scene.AP_Utility.batchImportPath)

    def execute(self, context):
        path = context.scene.AP_Utility.batchImportPath
        textureType = context.scene.AP_Utility.textureType
        prefix = context.scene.AP_Utility.prefixMatch
        if context.scene.AP_Utility.searchFolderChildren == True:
            images = AP.Utility.multilevel_paths_Iterator(path, textureType)
        else:
            images = AP.Utility.paths_Iterator(path, textureType)
        for img in images:
            imageName: str = bpy.path.basename(img)
            if not imageName.startswith(prefix):
                continue
            if len(imageName) > len(textureType):
                imageName = imageName[: -len(textureType) - 1]
            AP.Utility.loadImage(img, imageName)
            print(imageName)
        return {"FINISHED"}


class APWorkflow_OT_PBRMatSetup(bpy.types.Operator):
    """Tooltip"""

    bl_idname = "material.auto_pbr_mat_setup"
    bl_label = "Setup PBR Shader"

    @classmethod
    def poll(cls, context):
        if context.active_object is None:
            return False
        return context.active_object.active_material is not None

    def execute(self, context):
        activeMat = bpy.context.active_object.active_material

        if activeMat.node_tree.nodes.find("Principled BSDF") != -1:
            principledNode = activeMat.node_tree.nodes["Principled BSDF"]
        else:
            principledNode = activeMat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        # print(activeMat.node_tree.nodes.find("Principled BSDF"))
        # create texture nodes
        albedoName = AP.Utility.PREFIX_T_ + activeMat.name + AP.Utility.SUFFIX_AA
        nodeAlbedo = AP.Utility.createShaderNode(
            activeMat, albedoName, "ShaderNodeTexImage", -558, 375
        )
        maskName = AP.Utility.PREFIX_T_ + activeMat.name + AP.Utility.SUFFIX_MRAOS
        nodeMask = AP.Utility.createShaderNode(
            activeMat, maskName, "ShaderNodeTexImage", -558, 136
        )
        normalName = AP.Utility.PREFIX_T_ + activeMat.name + AP.Utility.SUFFIX_N
        nodeNormal = AP.Utility.createShaderNode(
            activeMat, normalName, "ShaderNodeTexImage", -558, -410
        )
        emissiveName = AP.Utility.PREFIX_T_ + activeMat.name + AP.Utility.SUFFIX_E
        nodeEmissive = AP.Utility.createShaderNode(
            activeMat, emissiveName, "ShaderNodeTexImage", -558, -129
        )

        # additional nodes
        nodeMixAO = AP.Utility.createShaderNode(
            activeMat, AP.Utility.SHADER_AMBIENT_MIX, "ShaderNodeMixRGB", -203, 254
        )
        nodeMixAO.inputs[0].default_value = 1
        nodeMixAO.blend_type = "MULTIPLY"

        nodeSeparateMask = AP.Utility.createShaderNode(
            activeMat,
            AP.Utility.SHADER_SEPARATE_MASK,
            "ShaderNodeSeparateRGB",
            -217,
            12,
        )

        nodeNormalMapping = AP.Utility.createShaderNode(
            activeMat,
            AP.Utility.SHADER_NORMAL_MAPPING,
            "ShaderNodeNormalMap",
            -237,
            -395,
        )

        # create links
        linkAAtoMix = activeMat.node_tree.links.new(
            nodeAlbedo.outputs[0], nodeMixAO.inputs[1]
        )
        linkMasktoSeparate = activeMat.node_tree.links.new(
            nodeMask.outputs[0], nodeSeparateMask.inputs[0]
        )
        linkNormaltoNormalMap = activeMat.node_tree.links.new(
            nodeNormal.outputs[0], nodeNormalMapping.inputs[1]
        )
        linkSeparateBtoMixAo = activeMat.node_tree.links.new(
            nodeSeparateMask.outputs[2], nodeMixAO.inputs[2]
        )
        linkMixAOtoMain = activeMat.node_tree.links.new(
            nodeMixAO.outputs[0], principledNode.inputs[0]
        )
        linkSepRtoMain = activeMat.node_tree.links.new(
            nodeSeparateMask.outputs[0], principledNode.inputs[6]
        )
        linkSepGtoMain = activeMat.node_tree.links.new(
            nodeSeparateMask.outputs[1], principledNode.inputs[9]
        )
        linkNormalMappingtoMain = activeMat.node_tree.links.new(
            nodeNormalMapping.outputs[0], principledNode.inputs[22]
        )
        linkEmissivetoMain = activeMat.node_tree.links.new(
            nodeEmissive.outputs[0], principledNode.inputs[19]
        )
        return {"FINISHED"}


class APWorkflow_OT_autoLoadPBRTextures(bpy.types.Operator):
    """Tooltip"""

    bl_idname = "material.auto_load_pbr_textures"
    bl_label = "Auto load PBR textures"

    @classmethod
    def poll(cls, context):
        if context.active_object is None:
            return False
        elif context.active_object.type != "MESH":
            return False
        elif len(context.active_object.data.materials) == 0:
            return False
        elif context.active_object.active_material is None:
            return False
        elif context.active_object.active_material.use_nodes == False:
            return False
        node = context.active_object.active_material.node_tree.nodes.active
        if node is None:
            return False
        elif node.type != "TEX_IMAGE":
            return False
        elif node.image is None:
            return False
        elif node.image.filepath == "":
            return False
        else:
            return True

    def execute(self, context):
        mat = context.active_object.active_material
        matName = context.active_object.active_material.name
        activeNode = context.active_object.active_material.node_tree.nodes.active
        if activeNode.image is None:
            print("There was no image path to find")
            return
        texture = activeNode.image
        filepath = texture.filepath_raw
        filepath = bpy.path.abspath(filepath)
        # make sure to remove actual item from path name idiot
        baseName = bpy.path.basename(filepath)
        filepath = filepath[: -len(baseName)]
        print(filepath)
        pathIterator = AP.Utility.paths_IteratorMatch(filepath, matName)
        isForeignNode = True
        for fp in pathIterator:
            loadedImage = bpy.data.images.load(filepath + fp, check_existing=True)
            # remove prefix + name
            suffix = fp[2 + len(matName) :]
            suffix = suffix[: -len(AP.Utility.IMG_DATA_TYPE_PNG)]

            print(suffix)

            if suffix == AP.Utility.SUFFIX_AA:
                print(suffix)
                loadedImage.colorspace_settings.name = "sRGB"
                if (
                    mat.node_tree.nodes.find(AP.Utility.PREFIX_T_ + matName + suffix)
                    != 0
                ):
                    mat.node_tree.nodes[
                        AP.Utility.PREFIX_T_ + matName + suffix
                    ].image = loadedImage
                    if (
                        activeNode
                        == mat.node_tree.nodes[AP.Utility.PREFIX_T_ + matName + suffix]
                    ):
                        isForeignNode = False

            if suffix == AP.Utility.SUFFIX_MRAOS:
                loadedImage.colorspace_settings.name = "Non-Color"
                print(AP.Utility.PREFIX_T_ + matName + suffix)
                print(mat.node_tree.nodes.find(AP.Utility.PREFIX_T_ + matName + suffix))
                if (
                    mat.node_tree.nodes.find(AP.Utility.PREFIX_T_ + matName + suffix)
                    != 0
                ):
                    print("node found")
                    mat.node_tree.nodes[
                        AP.Utility.PREFIX_T_ + matName + suffix
                    ].image = loadedImage
                    if (
                        activeNode
                        == mat.node_tree.nodes[AP.Utility.PREFIX_T_ + matName + suffix]
                    ):
                        isForeignNode = False

            if suffix == AP.Utility.SUFFIX_E:
                loadedImage.colorspace_settings.name = "sRGB"
                if (
                    mat.node_tree.nodes.find(AP.Utility.PREFIX_T_ + matName + suffix)
                    != 0
                ):
                    mat.node_tree.nodes[
                        AP.Utility.PREFIX_T_ + matName + suffix
                    ].image = loadedImage
                    if (
                        activeNode
                        == mat.node_tree.nodes[AP.Utility.PREFIX_T_ + matName + suffix]
                    ):
                        isForeignNode = False

            if suffix == AP.Utility.SUFFIX_N:
                loadedImage.colorspace_settings.name = "Non-Color"
                if (
                    mat.node_tree.nodes.find(AP.Utility.PREFIX_T_ + matName + suffix)
                    != 0
                ):
                    mat.node_tree.nodes[
                        AP.Utility.PREFIX_T_ + matName + suffix
                    ].image = loadedImage
                    if (
                        activeNode
                        == mat.node_tree.nodes[AP.Utility.PREFIX_T_ + matName + suffix]
                    ):
                        isForeignNode = False
        if isForeignNode is True:
            mat.node_tree.nodes.remove(activeNode)
        return {"FINISHED"}


class APWorkflow_OT_BatchCreatePBRShaderOperator(bpy.types.Operator):
    bl_idname = "material.batchcreatepbrshader"
    bl_label = "Batch Asssign PBR Shader"

    @classmethod
    def poll(self, context):
        return context.selected_objects

    def execute(self, context: bpy.types.Context):
        selObj = [obj for obj in context.selected_objects if obj.type == "MESH"]
        for obj in selObj:
            context.view_layer.objects.active = obj
            for index, matSlot in enumerate(obj.material_slots):
                mat = matSlot.material
                if bpy.data.images.get(
                    AP.Utility.PREFIX_T_ + mat.name + AP.Utility.SUFFIX_AA
                ):
                    fittingImage = bpy.data.images[
                        AP.Utility.PREFIX_T_ + mat.name + AP.Utility.SUFFIX_AA
                    ]
                elif bpy.data.images.get(
                    AP.Utility.PREFIX_T_ + mat.name + AP.Utility.SUFFIX_E
                ):
                    fittingImage = bpy.data.images[
                        AP.Utility.PREFIX_T_ + mat.name + AP.Utility.SUFFIX_E
                    ]
                elif bpy.data.images.get(
                    AP.Utility.PREFIX_T_ + mat.name + AP.Utility.SUFFIX_MRAOS
                ):
                    fittingImage = bpy.data.images[
                        AP.Utility.PREFIX_T_ + mat.name + AP.Utility.SUFFIX_MRAOS
                    ]
                elif bpy.data.images.get(
                    AP.Utility.PREFIX_T_ + mat.name + AP.Utility.SUFFIX_N
                ):
                    fittingImage = bpy.data.images[
                        AP.Utility.PREFIX_T_ + mat.name + AP.Utility.SUFFIX_N
                    ]
                else:
                    continue
                obj.active_material_index = index
                bpy.ops.material.auto_pbr_mat_setup()
                tempImageNode = AP.Utility.createShaderNode(
                    mat, "TmpImageNode", "ShaderNodeTexImage"
                )
                mat.node_tree.nodes.active = tempImageNode
                tempImageNode.image = fittingImage
                bpy.ops.material.auto_load_pbr_textures()

        return {"FINISHED"}


class APWorkflow_OT_UnifyDimension(bpy.types.Operator):
    bl_idname = "object.unifydimension"
    bl_label = "UnifyDimension"

    @classmethod
    def poll(self, context):
        return context.active_object

    def execute(self, context):
        selObjs = context.selected_objects
        if not selObjs.__contains__(context.active_object):
            selObjs.append(context.active_object)
        for object in selObjs:
            size = max(object.dimensions[0], object.dimensions[1], object.dimensions[2])
            scale = 1 / size
            object.scale *= scale * context.scene.AP_Utility.UnifiedSizeFactor
        return {"FINISHED"}


class APWorkflow_OT_ReloadTextures(bpy.types.Operator):
    bl_idname = "images.reloadtextures"
    bl_label = "ReloadTextures"

    def execute(self, context):
        for img in bpy.data.images:
            img.reload()
        return {"FINISHED"}


class APWorkflow_ScrewStepsByAngle(bpy.types.Operator):
    bl_idname = "object.screwstepsbyangle"
    bl_label = "ScrewStepsByAngle"

    @classmethod
    def poll(self, context):
        return context.selected_objects

    def execute(self, context):
        for obj in context.selected_objects:
            steps = math.degrees(obj.modifiers["Screw"].angle) / 10
            steps = math.ceil(steps)
            steps = int(steps)
            obj.modifiers["Screw"].steps = steps * 2
        return {"FINISHED"}


class APWorkflow_SetCurveLengthOperator(bpy.types.Operator):
    bl_idname = "object.setcurvelength"
    bl_label = "SetCurveLength"

    @classmethod
    def poll(self, context):
        if context.active_object:
            return context.active_object.type == "CURVE"
        else:
            return False

    # needs curve tool addon
    def execute(self, context):
        C = bpy.context
        curve = C.active_object
        bpy.ops.object.editmode_toggle()
        bpy.ops.curve.spline_type_set(type="BEZIER")
        bpy.ops.object.editmode_toggle()
        bpy.ops.curvetools.operatorcurvelength()
        bpy.ops.object.editmode_toggle()
        bpy.ops.curve.spline_type_set(type="POLY")
        bpy.ops.object.editmode_toggle()
        bpy.ops.object.convert(target="MESH")
        bpy.ops.object.convert(target="CURVE")

        return {"FINISHED"}


class APWorkflow_FitArrayToCurveOperator(bpy.types.Operator):
    bl_idname = "object.fitarraytocurve"
    bl_label = "FitArrayToCurve"

    @classmethod
    def poll(self, context):
        return len(context.selected_objects) == 3

    def execute(self, context):
        C = bpy.context
        asset = C.selected_objects[2]
        spline = C.selected_objects[1]
        assetCap = C.selected_objects[0]
        arrayMod = asset.modifiers["Array"]
        arrayMod.count = 0
        assetLen = asset.dimensions[0]
        assetCapLen = assetCap.dimensions[0]
        splineLen = C.scene.curvetools.CurveLength

        count = int(splineLen // assetLen)
        remainder = splineLen % (assetLen)
        if remainder < 2 * assetCapLen:
            count -= 1
        if count == 0:
            asset.scale[0] = splineLen / (assetLen + 2 * assetCapLen)
            arrayMod.count = 1
        else:
            arrayMod.count = count
            asset.scale[0] = splineLen / ((assetLen * count) + 2 * assetCapLen)
        return {"FINISHED"}


display_Enum = [
    ("TEXTURED", "Textured", "desc"),
    ("SOLID", "Solid", "desc"),
    ("WIRE", "Wire", "desc"),
    ("BOUNDS", "Bounds", "desc"),
]


class APWorkflow_OT_Set_Draw_Type(bpy.types.Operator):
    bl_idname = "object.set_draw_type"
    bl_label = "Set Draw Type"

    settings: bpy.props.EnumProperty(items=display_Enum, default="TEXTURED")

    @classmethod
    def poll(self, context):
        return context.active_object

    def execute(self, context):
        C = context
        C.active_object.select_set(True)
        selObjects = C.selected_objects
        for obj in selObjects:
            if obj.type != "MESH":
                continue
            obj.display_type = self.settings
        return {"FINISHED"}


class APWorkflow_OT_Select_by_Draw_Type(bpy.types.Operator):
    bl_idname = "object.select_by_draw_type"
    bl_label = "Select by Draw Type"

    settings: bpy.props.EnumProperty(items=display_Enum, default="TEXTURED")

    @classmethod
    def poll(self, context):
        return context.selectable_objects

    def execute(self, context):
        C = context
        bpy.ops.object.select_all(action="DESELECT")
        for obj in C.selectable_objects:
            if obj.type != "MESH":
                continue
            if obj.display_type == self.settings:
                obj.select_set(True)
        if C.active_object is not None:
            if C.active_object.display_type != self.settings:
                C.view_layer.objects.active = None
            else:
                C.view_layer.objects.active.select_set(True)
        return {"FINISHED"}


# utility menu
class AP_Utility_Menu(bpy.types.Menu):
    bl_label = "AP Utility Vault"
    bl_idname = "OBJECT_MT_ap_utility_menu"

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        box = layout.box()
        # batch import
        row = box.row(align=True)
        col = box.column(align=True)
        row = col.row(align=True)
        row.operator("object.batchimportobjects", text="Import", icon="OBJECT_DATAMODE")
        row.prop(data=scene.AP_Utility, property="assetType", text="")
        row = col.row(align=True)
        row.operator("object.batchimporttextures", text="Import", icon="FILE_IMAGE")
        row.prop(data=scene.AP_Utility, property="textureType", text="")

        row = col.row(align=True)
        row.prop(
            data=scene.AP_Utility,
            property="batchImportPath",
            # icon="FILE_FOLDER",
            icon_only=True,
        )
        row.prop(
            data=scene.AP_Utility,
            property="searchFolderChildren",
            icon="FOLDER_REDIRECT",
            icon_only=True,
        )
        row = col.row(align=True)
        row.prop(
            data=scene.AP_Utility,
            property="prefixMatch",
            icon="FILTER",
            text="Prefix",
        )
        col.separator(factor=2)
        row = col.row(align=True)
        row.label(text="Shader Setup:")
        row.operator(
            "material.batchcreatepbrshader", text="Batch", icon="NODE_MATERIAL"
        )
        # box.separator(factor=1)
        col = box.column(align=True)
        row = col.row(align=True)
        row.label(text="Shader Setup:")
        row = col.row(align=True)
        row.operator("material.auto_pbr_mat_setup", text="Auto", icon="NODE_MATERIAL")
        row.operator("material.auto_load_pbr_textures", text="Load", icon="TEXTURE")


# asset worktools
class AP_Object_Worktools_Menu(bpy.types.Menu):
    bl_label = "AP Worktools"
    bl_idname = "OBJECT_MT_ap_worktools_menu"

    def draw(self, context):
        layout = self.layout
        obj = context.active_object
        scene = context.scene
        selObjs = context.selected_objects
        if obj is not None:
            selObjs.append(obj)
        box = layout.box()
        # box.label(text="Utility:", icon="SNAP_VOLUME")

        row = box.row(align=True)
        row.label(icon="PIVOT_CURSOR", text="")
        row.operator("object.cursoroffsettoworldcenter", text="World Center")
        row.operator("object.cursoroffsetfromactive", text="From Active")

        row = box.row(align=True)
        row.operator("object.unifydimension", icon="EMPTY_AXIS")
        row.prop(data=scene.AP_Utility, property="UnifiedSizeFactor", text="")
        box.operator_menu_enum(
            "object.origintoboundingbox", property="setting", icon="PIVOT_BOUNDBOX"
        )
        row = box.row(align=True)
        row.label(text="", icon="MOD_WIREFRAME")
        row.operator_menu_enum("object.set_draw_type", property="settings")
        row.operator_menu_enum("object.select_by_draw_type", property="settings")

        col = box.column(align=True)
        col.label(text="Modifiers:")
        row = col.row(align=True)
        row.operator("object.modifiermultiedit", icon="MODIFIER")
        row = col.row(align=True)
        row.label(text="", icon="MOD_BOOLEAN")
        boolOp = row.operator(
            "object.set_boolean_mod_visibility", text="Show Bools", icon="HIDE_OFF"
        )
        boolOp.isVisible = True  # default value not working?
        boolOp = row.operator(
            "object.set_boolean_mod_visibility", text="Hide Bools", icon="HIDE_ON"
        )
        boolOp.isVisible = False
        row = col.row(align=True)
        row.label(text="", icon="MOD_BOOLEAN")
        solveOp = row.operator("object.set_boolean_solver", text="Fast")
        solveOp.isExact = False
        solveOp = row.operator("object.set_boolean_solver", text="Exact")
        solveOp.isExact = True
        row = col.row(align=True)
        row.label(text="", icon="MOD_BOOLEAN")
        row.operator("object.applynonboolmods")

        # auto smooth
        box.separator()

        isDepress = True
        for selObj in selObjs:
            if selObj.type != "MESH":
                continue
            if not (
                selObj.data.use_auto_smooth == True
                and selObj.data.auto_smooth_angle == 3.1415927410125732
            ):
                isDepress = False
                break
        box.operator("ap_utility.turn_on_auto_smooth", depress=isDepress)


APUtilityClasses = (
    Utility_Properties,
    APWorkflow_AutoSmoothOn,
    APWorkflow_deselectObjectsByVertexColor,
    APWorkflow_OT_Bounding_Box_Origin,
    APWorkflow_OT_CursorOffsetToWorldCenter,
    APWorkflow_OT_CursorOffsetFromActive,
    APWorkflow_OT_ModifierMultiEdit,
    APWorkflow_OT_Set_Boolean_Mod_Visibility,
    APWorkflow_OT_Set_Boolean_Solver,
    APWorkflow_OT_Apply_Non_Bool_Mods,
    APWorkflow_OT_BatchImportFBX,
    APWorkflow_OT_BatchImportTextures,
    APWorkflow_OT_PBRMatSetup,
    APWorkflow_OT_autoLoadPBRTextures,
    APWorkflow_OT_BatchCreatePBRShaderOperator,
    APWorkflow_OT_UnifyDimension,
    APWorkflow_OT_ReloadTextures,
    APWorkflow_ScrewStepsByAngle,
    APWorkflow_SetCurveLengthOperator,
    APWorkflow_FitArrayToCurveOperator,
    APWorkflow_OT_Set_Draw_Type,
    APWorkflow_OT_Select_by_Draw_Type,
    AP_Utility_Menu,
    AP_Object_Worktools_Menu,
)
