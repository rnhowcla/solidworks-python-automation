"""SolidWorks API 常量，供所有模块使用。"""

# === 文档类型 ===
swDocNONE = 0
swDocPART = 1
swDocASSEMBLY = 2
swDocDRAWING = 3

# === 打开文档选项 ===
swOpenDocOptions_Silent = 0x01
swOpenDocOptions_ReadOnly = 0x02
swOpenDocOptions_LoadLightweight = 0x80

# === 保存选项 ===
swSaveAsOptions_Silent = 0x01
swSaveAsOptions_SaveReferenced = 0x04
swSaveAsOptions_UpdateInactiveViews = 0x10
swSaveAsCurrentVersion = 0

# === 拉伸终止条件 ===
swEndCondBlind = 0
swEndCondThroughAll = 1
swEndCondThroughNext = 2
swEndCondUpToVertex = 3
swEndCondUpToSurface = 4
swEndCondOffsetFromSurface = 5
swEndCondMidPlane = 6
swEndCondUpToBody = 7
swEndCondThroughAllBoth = 9

# === 拉伸起始条件 ===
swStartSketchPlane = 0
swStartSurface = 1
swStartVertex = 2
swStartOffset = 3

# === 配合类型 ===
swMateCOINCIDENT = 0
swMateCONCENTRIC = 1
swMatePERPENDICULAR = 2
swMatePARALLEL = 3
swMateTANGENT = 4
swMateDISTANCE = 5
swMateANGLE = 6
swMateUNKNOWN = 7
swMateSYMMETRIC = 8
swMateWIDTH = 9
swMatePATH = 10
swMateLINEARCOUPLER = 11
swMateLOCK = 12
swMateSCREW = 13
swMateGEAR = 14
swMateSLOT = 15
swMateHINGE = 16
swMatePROFILE = 17
swMateCAMFOLLOWER = 18
swMateUNIVERSALJOINT = 19
swMateCYLINDRICAL = 20

# === 配合对齐 ===
swMateAlignALIGNED = 0
swMateAlignANTI_ALIGNED = 1
swMateAlignCLOSEST = 2

# === 视图显示模式 ===
swViewDisplayMode_Wireframe = 1
swViewDisplayMode_HiddenLinesRemoved = 2
swViewDisplayMode_HiddenLinesGrayed = 3
swViewDisplayMode_Shaded = 4
swViewDisplayMode_ShadedWithEdges = 5

# === 实体类型 ===
swSolidBody = 0
swSheetBody = 1
swWireBody = 2
swMinimumBody = 3
swGeneralBody = 4

# === 组件压缩状态 ===
swComponentFullyResolved = 0
swComponentLightweight = 1
swComponentSuppressed = 2

# === 参考平面约束 ===
swRefPlaneConstraint_Coincident = 4
swRefPlaneConstraint_Perpendicular = 2
swRefPlaneConstraint_Parallel = 1
swRefPlaneConstraint_Distance = 8
swRefPlaneConstraint_Angle = 16
swRefPlaneConstraint_MidPlane = 128
swRefPlaneConstraint_OptionFlip = 256

# === 选择类型字符串（用于 SelectByID2）===
SEL_TYPE = {
    "FACE": "FACE",
    "EDGE": "EDGE",
    "VERTEX": "VERTEX",
    "PLANE": "PLANE",
    "AXIS": "AXIS",
    "SKETCH": "SKETCH",
    "SKETCHSEGMENT": "SKETCHSEGMENT",
    "EXTSKETCHSEGMENT": "EXTSKETCHSEGMENT",
    "SKETCHPOINT": "SKETCHPOINT",
    "EXTSKETCHPOINT": "EXTSKETCHPOINT",
    "SOLIDBODY": "SOLIDBODY",
    "SURFACEBODY": "SURFACEBODY",
    "COMPONENT": "COMPONENT",
    "FEATURE": "FEATURE",
    "DIMENSION": "DIMENSION",
    "DISPLAYDIMENSION": "DISPLAYDIMENSION",
    "NOTE": "NOTE",
    "ANNOTATION": "ANNOTATION",
    "GTOL": "GTOL",
    "DATUMTAG": "DATUMTAG",
    "COORDSYS": "COORDSYS",
    "MATE": "MATE",
    "BOM": "BOM",
    "WELD": "WELD",
    "DRAWINGVIEW": "DRAWINGVIEW",
    "SHEET": "SHEET",
    "TABLE": "TABLE",
    "BALLOON": "BALLOON",
    "CENTERMARK": "CENTERMARK",
    "CENTERLINE": "CENTERLINE",
    "LOOP": "LOOP",
    "MIDPOINT": "MIDPOINT",
    "BLOCKINSTANCE": "BLOCKINSTANCE",
    "CONFIGURATION": "CONFIGURATION",
    "LAYER": "LAYER",
}

# === 工程图视图类型 ===
swDrawingSheet = 1
swDrawingSectionView = 2
swDrawingDetailView = 3
swDrawingProjectedView = 4
swDrawingAuxiliaryView = 5
swDrawingStandardView = 6
swDrawingNamedView = 7
swDrawingRelativeView = 8
swDrawingDetachedView = 9
swDrawingAlternatePositionView = 10

# === 标准视图方向 ===
swStandardViewFront = 1
swStandardViewBack = 2
swStandardViewLeft = 3
swStandardViewRight = 4
swStandardViewTop = 5
swStandardViewBottom = 6
swStandardViewIsometric = 7
swStandardViewTrimetric = 8
swStandardViewDimetric = 9

# === 异形孔向导类型 ===
swWzdCounterBore = 0    # 柱形沉头孔
swWzdCounterSink = 1    # 锥形沉头孔
swWzdHole = 2           # 简单直孔
swWzdPipeTap = 3        # 管螺纹孔
swWzdTap = 4            # 螺纹孔（直管螺纹）
swWzdLegacy = 5         # 旧式孔
swWzdHoleSlot = 6       # 槽孔

# === 倒角类型（swChamferType_e）===
swChamferAngleDistance = 1          # 角度×距离
swChamferDistanceDistance = 2       # 距离×距离
swChamferVertex = 3                 # 顶点倒角
swChamferEqualDistance = 16         # 等距（与上面 OR 用：2|16=18）

# === 倒角选项（swFeatureChamferOption_e）===
swFeatChamferFlipDirection = 1
swFeatChamferKeepFeature = 2
swFeatChamferTangentPropagation = 4
swFeatChamferPropagateToParts = 8

# === 选择标记（mark 参数）===
# 给 SelectByID2 的 mark 参数用的 bit flags
MARK_SELECT = 0          # 默认选择
MARK_EDGE = 1            # 边
MARK_FEATURE = 4         # BODYFEATURE（阵列等）
MARK_PROFILE = 8         # 轮廓选择
MARK_SKETCH = 2          # 草图
MARK_PATTERN_POINTS = 32 # 阵列点
MARK_REF_SKETCH = 64     # 参考草图
MARK_FACE = 128          # 面
MARK_BODY = 256          # 实体


# === Export 格式 ===
swExportSTEP = "STEP"
swExportIGES = "IGES"
swExportDXF = "DXF"
swExportDWG = "DWG"
swExportPDF = "PDF"
swExportParasolid = "PARASOLID"
swExportSTL = "STL"
