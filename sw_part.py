"""SolidWorks 零件建模——草图、特征、参考几何体。"""

import math
from typing import Optional, Tuple, List

import win32com.client
import pythoncom

from sw_utils import nothing, select_by_id, select_plane, clear_selection, select_by_ray, get_eb_ifmgr, get_eb_ifeature, call_or_attr, com_retry
from sw_constants import (
    swEndCondBlind, swEndCondThroughAll, swEndCondMidPlane,
    swEndCondOffsetFromSurface, swEndCondUpToSurface,
    swStartSketchPlane, swStartOffset,
    swRefPlaneConstraint_Distance, swRefPlaneConstraint_Coincident,
    swRefPlaneConstraint_Perpendicular, swRefPlaneConstraint_Parallel,
    swRefPlaneConstraint_Angle, swRefPlaneConstraint_MidPlane,
    swRefPlaneConstraint_OptionFlip,
    swSolidBody, SEL_TYPE,
)


class Sketch:
    """活动草图的上下文管理器——进入/退出草图，支持 with 语句。"""

    def __init__(self, model, plane_name: str = "Front Plane"):
        self.model = model
        self.plane_name = plane_name
        self.mgr = model.SketchManager

    def __enter__(self):
        select_plane(self.model, self.plane_name)
        self.mgr.InsertSketch(True)
        clear_selection(self.model)
        return self

    def __exit__(self, *args):
        clear_selection(self.model)
        self.mgr.InsertSketch(True)

    # --- 绘图方法 ---

    def line(self, x1, y1, z1, x2, y2, z2):
        """从 (x1,y1,z1) 到 (x2,y2,z2) 画直线。"""
        return self.mgr.CreateLine(x1, y1, z1, x2, y2, z2)

    def circle(self, cx, cy, cz, px, py, pz):
        """以 (cx,cy,cz) 为圆心，(px,py,pz) 为圆周点画圆。"""
        return self.mgr.CreateCircle(cx, cy, cz, px, py, pz)

    def circle_by_radius(self, cx, cy, cz, radius):
        """以 (cx,cy,cz) 为圆心，按半径画圆。"""
        return self.mgr.CreateCircleByRadius(cx, cy, cz, radius)

    def arc(self, cx, cy, cz, x1, y1, z1, x2, y2, z2, direction=1):
        """画弧线。direction: +1=CCW, -1=CW。"""
        return self.mgr.CreateArc(cx, cy, cz, x1, y1, z1, x2, y2, z2, direction)

    def arc_3point(self, x1, y1, z1, x2, y2, z2, x3, y3, z3):
        """三点画弧线。"""
        return self.mgr.Create3PointArc(x1, y1, z1, x2, y2, z2, x3, y3, z3)

    def rectangle(self, x1, y1, z1, x2, y2, z2):
        """以 (x1,y1,z1) 和 (x2,y2,z2) 为对角点画矩形。"""
        try:
            return self.mgr.CreateRectangle(x1, y1, z1, x2, y2, z2)
        except Exception:
            # late-binding 回退：用四条线段
            self.line(x1, y1, z1, x2, y1, z1)
            self.line(x2, y1, z1, x2, y2, z1)
            self.line(x2, y2, z1, x1, y2, z1)
            self.line(x1, y2, z1, x1, y1, z1)
            return None

    def center_line(self, x1, y1, z1, x2, y2, z2):
        """画中心线（构造线）。"""
        return self.mgr.CreateCenterLine(x1, y1, z1, x2, y2, z2)

    def polygon(self, x, y, z, radius, sides: int, inscribed: bool = True):
        """画正多边形。inscribed=True 为内接，False 为外切。"""
        pts = []
        angle_step = 2 * math.pi / sides
        start_angle = -math.pi / 2 if sides == 4 else 0.0
        for i in range(sides):
            a = start_angle + i * angle_step
            px = x + radius * math.cos(a)
            py = y + radius * math.sin(a)
            pts.append((px, py, z))
        for i in range(sides - 1):
            self.line(pts[i][0], pts[i][1], pts[i][2],
                      pts[i + 1][0], pts[i + 1][1], pts[i + 1][2])
        self.line(pts[-1][0], pts[-1][1], pts[-1][2],
                  pts[0][0], pts[0][1], pts[0][2])

    def spline(self, points: List[Tuple[float, float, float]]):
        """通过点列表创建样条曲线。"""
        n = len(points)
        if n < 2:
            raise ValueError("样条曲线至少需要2个点")
        segments = []
        for i in range(n - 1):
            seg = self.mgr.CreateSpline(
                points[i][0], points[i][1], points[i][2],
                points[i + 1][0], points[i + 1][1], points[i + 1][2],
            )
            segments.append(seg)
        return segments

    def add_dimension(self, name1: str, name2: str, x: float, y: float, z: float):
        """在两个实体间添加驱动尺寸。"""
        clear_selection(self.model)
        select_by_id(self.model, name1, "EXTSKETCHPOINT", x=0, y=0, z=0, append=False, mark=0)
        select_by_id(self.model, name2, "EXTSKETCHPOINT", x=0, y=0, z=0, append=True, mark=1)
        return self.mgr.AddDimension2(x, y, z)

    def linear_sketch_pattern(self, count_x: int, count_y: int,
                               spacing_x: float, spacing_y: float,
                               angle_x: float = 0, angle_y: float = 0):
        """线性草图阵列。"""
        self.mgr.CreateLinearSketchStepAndRepeat(count_x, count_y, spacing_x, spacing_y,
                                                   angle_x, angle_y, "", True, True)

    def circular_sketch_pattern(self, cx, cy, cz, angle, count: int,
                                 radius: float = 0, delete_original: bool = False):
        """圆形草图阵列。"""
        self.mgr.CreateCircularSketchStepAndRepeat(
            cx, cy, cz, angle, count, radius, delete_original, "", True, True
        )


# === 特征创建 ===


def extrude(model, depth: float = 0.01, direction: int = 0,
            single_ended: bool = True, flip: bool = False,
            end_cond: int = swEndCondBlind, merge: bool = True,
            name: str = "") -> bool:
    """拉伸凸台/基体。direction: 0=正向(+Z), 1=反向。name: 可选特征名。"""
    fc_before = model.GetFeatureCount
    model.FeatureManager.FeatureExtrusion2(
        single_ended, flip, direction,
        end_cond, 0,
        depth, 0,
        False, False,
        False, False, 0, 0,
        False, False, False, False,
        merge, False, True,
        swStartSketchPlane, 0, False,
    )
    ok = model.GetFeatureCount > fc_before
    if ok and name:
        _name_last_feature(model, name)
    return ok


def extrude_midplane(model, depth: float = 0.01, merge: bool = True,
                     name: str = "") -> bool:
    """中间平面拉伸——向两侧等距拉伸。name: 可选特征名。"""
    fc_before = model.GetFeatureCount
    model.FeatureManager.FeatureExtrusion2(
        True, False, False,
        swEndCondMidPlane, 0,
        depth, 0,
        False, False, False, False, 0, 0,
        False, False, False, False,
        merge, False, True,
        swStartSketchPlane, 0, False,
    )
    ok = model.GetFeatureCount > fc_before
    if ok and name:
        _name_last_feature(model, name)
    return ok


def extrude_through_all(model, direction: int = 0, merge: bool = True) -> bool:
    """贯穿所有拉伸。"""
    fc_before = model.GetFeatureCount
    model.FeatureManager.FeatureExtrusion2(
        True, False, direction,
        swEndCondThroughAll, 0,
        0, 0,
        False, False, False, False, 0, 0,
        False, False, False, False,
        merge, False, True,
        swStartSketchPlane, 0, False,
    )
    return model.GetFeatureCount > fc_before


def extrude_two_direction(model, depth1: float, depth2: float,
                          end_cond1: int = swEndCondBlind,
                          end_cond2: int = swEndCondBlind,
                          merge: bool = True) -> bool:
    """双向拉伸。"""
    fc_before = model.GetFeatureCount
    model.FeatureManager.FeatureExtrusion2(
        False, False, False,  # single_ended=False
        end_cond1, end_cond2,
        depth1, depth2,
        False, False, False, False, 0, 0,
        False, False, False, False,
        merge, False, True,
        swStartSketchPlane, 0, False,
    )
    return model.GetFeatureCount > fc_before


def extrude_with_draft(model, depth: float, draft_angle_deg: float,
                       direction: int = 0, inward: bool = True,
                       merge: bool = True) -> bool:
    """带拔模角的拉伸。"""
    draft_rad = draft_angle_deg * math.pi / 180.0
    fc_before = model.GetFeatureCount
    model.FeatureManager.FeatureExtrusion2(
        True, False, direction,
        swEndCondBlind, 0,
        depth, 0,
        True, False,  # 启用拔模 D1
        inward, False, draft_rad, 0,
        False, False, False, False,
        merge, False, True,
        swStartSketchPlane, 0, False,
    )
    return model.GetFeatureCount > fc_before


def cut_extrude(model, depth: float = 0.01, direction: int = 0,
                through_all: bool = False, name: str = "") -> bool:
    """拉伸切除。Sd=True & Dir=True 必须同时满足。name: 可选特征名。"""
    end_cond = swEndCondThroughAll if through_all else swEndCondBlind
    feat = model.FeatureManager.FeatureCut4(
        True, False, True,
        end_cond, 0,
        depth, 0,
        0, 0,  0, 0,  0, 0,
        0, 0,  0, 0,
        0,
        0, 1,
        0, 1, 0,
        0, 0.0, 0,
        0,
    )
    ok = feat is not None
    if ok and name:
        _name_last_feature(model, name)
    return ok


def cut_extrude_through_all_both(model) -> bool:
    """贯穿所有双向切除。"""
    feat = model.FeatureManager.FeatureCut4(
        True, False, True,       # Sd, Flip, Dir
        9, 0,                    # T1=ThroughAllBoth
        0, 0,
        0, 0,  0, 0,  0, 0,
        0, 0,  0, 0,
        0,
        0, 1,
        0, 1, 0,
        0, 0.0, 0,
        0,
    )
    return feat is not None


def revolve(model, angle_deg: float = 360, direction: int = 0) -> bool:
    """旋转凸台/基体。角度单位为度。"""
    angle_rad = angle_deg * math.pi / 180.0
    feat = model.FeatureManager.FeatureRevolve2(
        True,  # single direction
        True,  # solid
        False,  # not thin
        False,  # not cut
        direction, angle_rad,
        False, 0,  # no reverse
        False, False,  # no fillets
        0, 0,
    )
    return feat is not None


def revolve_cut(model, angle_deg: float = 360, direction: int = 0) -> bool:
    """旋转切除。"""
    angle_rad = angle_deg * math.pi / 180.0
    feat = model.FeatureManager.FeatureRevolve2(
        True, True, False, True,  # IsCut=True
        direction, angle_rad,
        False, 0,
        False, False,
        0, 0,
    )
    return feat is not None


def fillet(model, radius: float, edges=None,
           propagate: bool = True, name: str = "") -> bool:
    """为指定边创建等半径圆角。radius 单位为米。

    edges: 边列表，每个元素可以是:
      - str: 边名 "EDGE(n)" 或 ""+默认坐标
      - (x, y, z): 坐标选择最近的边
      - (name, x, y, z): 指定名称+坐标
    先选中边 (Mark=1)，FeatureFillet 自动拾取。
    """
    if edges:
        clear_selection(model)
        first = True
        for item in edges:
            append = not first
            first = False
            if isinstance(item, str):
                select_by_id(model, item, "EDGE", mark=1, append=append)
            elif len(item) == 3:
                x, y, z = item
                select_by_id(model, "", "EDGE", x, y, z, mark=1, append=append)
            elif len(item) == 4:
                ename, x, y, z = item
                select_by_id(model, ename, "EDGE", x, y, z, mark=1, append=append)
    options = 2  # UniformRadius
    if propagate:
        options |= 1
    options |= 64 | 128  # AttachEdges + KeepFeatures
    feat = model.FeatureManager.FeatureFillet(options, radius, 0, 0, 0, 0, 0)
    ok = feat is not None
    if ok and name:
        _name_last_feature(model, name)
    return ok


def chamfer(model, distance: float, edge_names=None, angle: float = 0.0):
    """为指定边创建倒角。

    InsertFeatureChamfer 官方签名（8参数）:
      InsertFeatureChamfer(Options, ChamferType, Width, Angle, OtherDist,
                           VertexChamDist1, VertexChamDist2, VertexChamDist3)

    Options: swFeatureChamferOption_e 位掩码:
      1=FlipDirection, 2=KeepFeature, 4=TangentPropagation, 8=PropagateToParts

    ChamferType: swChamferType_e:
      1=AngleDistance, 2=DistanceDistance, 3=Vertex, 16=EqualDistance(与2/3 OR用)

    angle=0 → 等距倒角 (swChamferEqualDistance=16, OtherDist=distance)
    angle>0 → 角度倒角 (swChamferAngleDistance=1, Width=distance, Angle=angle弧度)
    """
    if edge_names:
        clear_selection(model)
        for item in edge_names:
            if isinstance(item, str):
                select_by_id(model, item, "EDGE", append=True, mark=1)
            elif len(item) == 3:
                select_by_id(model, "", "EDGE", item[0], item[1], item[2], append=True, mark=1)
            elif len(item) == 4:
                select_by_id(model, item[0], "EDGE", item[1], item[2], item[3], append=True, mark=1)

    i_fm = get_eb_ifmgr(model)
    if i_fm is not None:
        try:
            options = 4  # TangentPropagation
            if angle == 0:
                # 等距倒角: ChamferType = swChamferEqualDistance(16)
                feat = i_fm.InsertFeatureChamfer(
                    options, 16,   # Options, ChamferType=16
                    0, 0,          # Width, Angle (未用)
                    distance,       # OtherDist 等距值
                    0, 0, 0,       # VertexChamDist1-3
                )
            else:
                # 角度倒角: ChamferType = AngleDistance(1)
                feat = i_fm.InsertFeatureChamfer(
                    options, 1,    # Options, ChamferType=1
                    distance,      # Width
                    angle,         # Angle (弧度)
                    0, 0, 0, 0,    # OtherDist, VertexChamDist1-3
                )
            return feat is not None
        except Exception:
            pass

    # fallback: FeatureChamfer2（dispatch 通常不可用）
    try:
        feat = model.FeatureManager.FeatureChamfer2(
            1, distance, distance, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
        )
        return feat is not None
    except Exception:
        return False


def shell(model, thickness: float, face_names: Optional[List[str]] = None,
          name: str = ""):
    """抽壳。thickness 单位为米。需先选开放面(mark=1)。

    官方文档确认：InsertFeatureShell 在 IModelDoc2 上调用，不在 FeatureManager 上。
    """
    if face_names:
        clear_selection(model)
        for n in face_names:
            select_by_id(model, n, "FACE", append=True, mark=1)
    feat = model.InsertFeatureShell(thickness, True)
    ok = feat is not None
    if ok and name:
        _name_last_feature(model, name)
    return ok


def simple_hole(model, diameter: float, depth: float, face_name: str, x: float, y: float, z: float):
    """在指定面上创建简单直孔。"""
    select_by_id(model, face_name, "FACE", x, y, z)
    feat = model.FeatureManager.HoleWizard5(
        0,  # swWzdSimpleHole
        False, False, False, False,
        diameter, depth, 0, 0, 0, 0, 0, 0,
        True, False, False,
        0, 0, False,
    )
    return feat is not None


def mirror_feature(model, feature_names: List[str], plane_name: str):
    """镜像特征。"""
    clear_selection(model)
    for name in feature_names:
        select_by_id(model, name, "FEATURE", append=True)
    feat = model.FeatureManager.FeatureMirror(
        False, False, False, False, False, False, False, False, False, False, False, False,
    )
    return feat is not None


def linear_pattern(model, feature_name: str, direction_plane: str,
                   count: int, spacing: float, direction: int = 0):
    """线性阵列。spacing 单位为米。"""
    clear_selection(model)
    select_by_id(model, feature_name, "FEATURE")
    select_by_id(model, direction_plane, "PLANE", append=True, mark=0)
    feat = model.FeatureManager.FeatureLinearPattern2(
        count, spacing, 0, direction, False, False, 0, 0,
        False, False, False, False, False, False, False, False, False, False, False, False, False,
    )
    return feat is not None


def circular_pattern(model, feature_name: str, axis_name: str,
                     count: int, angle_deg: float):
    """圆周阵列。angle_deg 为总角度。"""
    angle_rad = angle_deg * math.pi / 180.0
    clear_selection(model)
    select_by_id(model, feature_name, "FEATURE")
    select_by_id(model, axis_name, "AXIS", append=True, mark=0)
    feat = model.FeatureManager.FeatureCircularPattern2(
        count, angle_rad, False, 0, 0,
        True, False, 1, False,
        False, False, False, False, False, False, False, False, False, False, False, False,
    )
    return feat is not None


# === 参考几何体 ===


def create_ref_plane_distance(model, ref_plane_name: str, distance: float, flip: bool = False):
    """创建平行于指定平面的偏移参考面。distance 单位为米。"""
    select_plane(model, ref_plane_name)
    constraint = swRefPlaneConstraint_Distance
    if flip:
        constraint += swRefPlaneConstraint_OptionFlip
    plane = model.FeatureManager.InsertRefPlane(constraint, distance, 0, 0, 0, 0)
    clear_selection(model)
    return plane


def create_ref_plane_angle(model, face_name: str, edge_name: str, angle_deg: float):
    """创建与指定面成角度的参考面。"""
    angle_rad = angle_deg * math.pi / 180.0
    select_by_id(model, face_name, "FACE")
    select_by_id(model, edge_name, "EDGE", append=True)
    plane = model.FeatureManager.InsertRefPlane(
        swRefPlaneConstraint_Angle, angle_rad, swRefPlaneConstraint_Coincident, 0, 0, 0
    )
    clear_selection(model)
    return plane


def create_ref_plane_mid(model, plane1: str, plane2: str):
    """在两个平行平面之间创建中间参考面。"""
    select_plane(model, plane1)
    select_plane(model, plane2, append=True)
    plane = model.FeatureManager.InsertRefPlane(
        swRefPlaneConstraint_MidPlane, 0, swRefPlaneConstraint_Coincident, 0, 0, 0
    )
    clear_selection(model)
    return plane


def create_ref_axis(model, entity_name: str = "", entity_type: str = "",
                    x: float = 0, y: float = 0, z: float = 0):
    """通过实体创建参考轴。先用 early binding 尝试 InsertAxis2。"""
    if entity_name or entity_type != "":
        select_by_id(model, entity_name, entity_type, x, y, z)
    i_fm = get_eb_ifmgr(model)
    if i_fm is not None:
        try:
            axis = i_fm.InsertAxis2(True)
            if axis:
                clear_selection(model)
                return axis
        except Exception:
            pass
    try:
        axis = model.FeatureManager.InsertAxis2(True)
        clear_selection(model)
        return axis
    except Exception:
        clear_selection(model)
        return None


# === 质量属性 ===


def get_mass_properties(model) -> dict:
    """获取模型的质量属性。"""
    try:
        mass_props = model.Extension.CreateMassProperty()
    except Exception:
        try:
            mass_props = model.Extension.CreateMassProperty
        except Exception:
            return {}
    try:
        return {
            "mass": mass_props.Mass,
            "volume": mass_props.Volume,
            "surface_area": mass_props.SurfaceArea,
            "center_of_mass": (mass_props.CenterOfMassX,
                               mass_props.CenterOfMassY,
                               mass_props.CenterOfMassZ),
            "ixx": mass_props.Ixx,
            "iyy": mass_props.Iyy,
            "izz": mass_props.Izz,
        }
    except Exception:
        return {}


def get_body_count(model, body_type=swSolidBody) -> int:
    """获取实体数量。"""
    bodies = model.GetBodies2(body_type, False)
    if bodies:
        return len(bodies)
    return 0


# === 配置（委托给 sw_config 模块避免重复）


def get_configuration_names(model):
    """获取所有配置名称。委托到 sw_config。"""
    try:
        from sw_config import get_configuration_names as _fn
        return _fn(model)
    except Exception:
        return []


def activate_configuration(model, name: str):
    """激活指定配置。委托到 sw_config。"""
    try:
        from sw_config import activate_configuration as _fn
        _fn(model, name)
    except Exception:
        pass


# === 快捷积木 ===


def make_block(model, width: float, height: float, depth: float,
               plane: str = "Front Plane", merge: bool = True) -> bool:
    """快捷创建矩形块（长×宽×高）。"""
    with Sketch(model, plane) as sk:
        hw, hh = width / 2, height / 2
        sk.rectangle(-hw, -hh, 0, hw, hh, 0)
    return extrude(model, depth, merge=merge)


def make_cylinder(model, radius: float, height: float,
                  plane: str = "Front Plane", merge: bool = True) -> bool:
    """快捷创建圆柱体。"""
    with Sketch(model, plane) as sk:
        sk.circle_by_radius(0, 0, 0, radius)
    return extrude(model, height, merge=merge)


def make_hole(model, diameter: float, depth: float,
              face_name: str = "", x: float = 0, y: float = 0, z: float = 0) -> bool:
    """快捷创建简单直孔。"""
    simple_hole(model, diameter, depth, face_name, x, y, z)
    return True


def tap_hole(model, size_str: str, depth: float, face_name: str,
             x: float = 0, y: float = 0, z: float = 0,
             *, standard: int = 13, fastener_type: int = 358,
             blind: bool = True, thread_depth: float = 0,
             thread_class: str = "6H", drill_angle_deg: float = 118):
    """创建螺纹孔（异形孔向导）。

    使用 CreateDefinition(25) + InitializeHole + CreateFeature 方式。
    SW 2022 中 HoleWizard5 的 type=4 参数签名不稳定（内部数据库ID不可枚举），
    改用 CreateDefinition 从零创建（已验证 GB 标准 M3/M5/M8 等均成功）。

    Args:
        size_str: 螺纹规格字符串，如 "M6" "M8x1.25"
        depth: 孔深度（米）
        face_name: 目标面名
        x/y/z: 定位坐标
        standard: 标准索引，13=GB, 8=ISO, 1=ANSI Metric
        fastener_type: 紧固件类型内部ID，GB=358（安装特定，从已有特征读取）
        blind: True=盲孔, False=贯穿
        thread_depth: 螺纹深度（米），0时自动为 depth*0.8
        thread_class: 螺纹精度，默认 "6H"
        drill_angle_deg: 钻尖角度，默认118度
    """
    select_by_id(model, face_name, "FACE", x, y, z)

    # 文档级开启装饰螺纹线显示
    try:
        model.SetUserPreferenceToggle(235, True)   # swDisplayCosmeticThreads
        model.SetUserPreferenceToggle(236, True)   # swDisplayShadedCosmeticThreads
    except Exception:
        pass

    from sw_utils import get_eb_module, get_eb_ifmgr
    tlb = get_eb_module()
    i_fm = get_eb_ifmgr(model)
    if i_fm is None:
        return False

    wiz_key = "{7A472C09-437C-4C4B-B34C-A144D0E2546C}"
    if wiz_key not in tlb.CLSIDToClassMap:
        return False
    wiz_cls = tlb.CLSIDToClassMap[wiz_key]

    try:
        data = i_fm.CreateDefinition(25)
        wiz = wiz_cls(data._oleobj_)
        end_type = 0 if blind else 1
        wiz.InitializeHole(4, standard, fastener_type, size_str, end_type)

        wiz.Depth = depth
        if thread_depth > 0:
            wiz.ThreadDepth = thread_depth
        wiz.ThreadClass = thread_class
        wiz.AutoSelect = True
        wiz.CosmeticThreadType = 1  # 必须在CreateFeature前设,否则返回None

        fc_before = model.GetFeatureCount
        feat = i_fm.CreateFeature(wiz)
        if feat is None and model.GetFeatureCount <= fc_before:
            return False

        # ModifyDefinition 确保持久化到特征
        # CreateFeature有时返回None但特征已创建，所以从模型中查找
        if feat is None:
            sf = model.FirstFeature
            while sf:
                if '螺纹孔' in (sf.Name or '') or '孔' in (sf.Name or ''):
                    feat = sf
                    break
                sf = sf.GetNextFeature
        if feat is None:
            return False

        fd = feat.GetDefinition
        wiz2 = wiz_cls(fd._oleobj_)
        wiz2.CosmeticThreadType = 1
        feat.ModifyDefinition(wiz2, model, None)
        return True
    except Exception:
        return False


def make_screw_hole(model, diameter: float, face_name: str,
                    x: float = 0, y: float = 0, z: float = 0):
    """（已废弃）请用 tap_hole()。"""
    print("WARNING: make_screw_hole is deprecated, use tap_hole() instead")
    approx_str = f"M{int(diameter*1000)}"
    return tap_hole(model, approx_str, diameter * 3, face_name, x, y, z)


# === 高级特征 ===


def loft(model, profile_names: List[str],
         guide_curve_names: Optional[List[str]] = None,
         centerline_name: Optional[str] = None,
         start_end_constraints: bool = False) -> bool:
    """放样凸台。需提前在不同平面上创建好截面草图。
    profile_names 按顺序排列。guide_curve_names 为引导线列表。
    """
    clear_selection(model)
    for i, name in enumerate(profile_names):
        select_by_id(model, name, "SKETCH", append=(i > 0), mark=1)

    if guide_curve_names:
        for i, name in enumerate(guide_curve_names):
            select_by_id(model, name, "SKETCH", append=True, mark=2)

    if centerline_name:
        select_by_id(model, centerline_name, "SKETCH", append=True, mark=4)

    feat = model.FeatureManager.InsertProtrusionBlend2(
        False,  # thin
        True,   # solid
        False,  # not surface
        start_end_constraints,
        start_end_constraints,
        False,  # 不合并
        False,  # 不闭合
        False, False, False, False, False,
        False, False, False,
    )
    return feat is not None


def loft_cut(model, profile_names: List[str],
             guide_curve_names: Optional[List[str]] = None) -> bool:
    """放样切除。"""
    clear_selection(model)
    for i, name in enumerate(profile_names):
        select_by_id(model, name, "SKETCH", append=(i > 0), mark=1)

    if guide_curve_names:
        for i, name in enumerate(guide_curve_names):
            select_by_id(model, name, "SKETCH", append=True, mark=2)

    feat = model.FeatureManager.InsertCutBlend(
        False, True, False, False, False,
        False, False, False, False, False, False, False, False,
    )
    return feat is not None


def sweep(model, profile_name: str, path_name: str,
          guide_curve_names: Optional[List[str]] = None,
          alignment: int = 0) -> bool:
    """扫描凸台。profile 为截面草图，path 为路径草图。
    alignment: 0=随路径, 1=保持法向不变。
    """
    clear_selection(model)
    select_by_id(model, profile_name, "SKETCH", append=False, mark=1)
    select_by_id(model, path_name, "SKETCH", append=True, mark=4)

    if guide_curve_names:
        for i, name in enumerate(guide_curve_names):
            select_by_id(model, name, "SKETCH", append=True, mark=2)

    feat = model.FeatureManager.InsertProtrusionSwept3(
        False,  # 薄壁
        False,  # 实体
        alignment,
        False,
        False,  # 不扭转
        False,  # 不随路径扭转
        False,  # 不保持法向不变
        False,
        False,
        False,
        False,
        False,
    )
    return feat is not None


def sweep_cut(model, profile_name: str, path_name: str,
              alignment: int = 0) -> bool:
    """扫描切除。"""
    clear_selection(model)
    select_by_id(model, profile_name, "SKETCH", append=False, mark=1)
    select_by_id(model, path_name, "SKETCH", append=True, mark=4)

    feat = model.FeatureManager.InsertCutSwept3(
        False, False, alignment,
        False, False, False, False, False,
        False, False, False, False,
    )
    return feat is not None


def draft(model, neutral_plane_name: str, face_names: List[str],
          angle_deg: float, direction: int = 0) -> bool:
    """拔模。neutral_plane_name 为中性面，face_names 为拔模面列表。
    direction: 0=向内, 1=向外。
    """
    angle_rad = angle_deg * math.pi / 180.0
    clear_selection(model)
    for name in face_names:
        select_by_id(model, name, "FACE", append=True)

    feat = model.FeatureManager.InsertProtrusionDraft(
        0,  # swDraftType_NeutralPlane
        angle_rad, direction,
        False, False, False,
    )
    return feat is not None


def rib(model, sketch_name: str, thickness: float,
        direction: int = 0,
        flip_side: bool = False) -> bool:
    """加强筋。thickness 单位为米。direction: 0=单侧, 1=双侧, 2=双轴对称。"""
    clear_selection(model)
    select_by_id(model, sketch_name, "SKETCH")

    feat = model.FeatureManager.InsertRib(
        False,  # 不拔模
        False,
        0, 0,
        thickness,
        direction,
        flip_side,
        False,   # 不合并
        False,
    )
    return feat is not None


def scale(model, factor: float, coordinate_system: Optional[str] = None) -> bool:
    """缩放实体/曲面。factor=1.0 不变，>1 放大，<1 缩小。"""
    clear_selection(model)
    if coordinate_system:
        select_by_id(model, coordinate_system, "COORDSYS")
    else:
        select_by_id(model, "", "COORDSYS")
    feat = model.FeatureManager.FeatureScale(
        0,   # swScaleType_Uniform
        False,
        factor,
        factor,
        factor,
    )
    return feat is not None


# === 实体操作 ===


def move_copy_body(model, body_names: List[str],
                   dx: float = 0, dy: float = 0, dz: float = 0,
                   copy: bool = False, count: int = 1) -> bool:
    """移动/复制实体。body_names 为实体名称列表（如 "Solid1"）。"""
    clear_selection(model)
    for name in body_names:
        select_by_id(model, name, "SOLIDBODY", append=True)

    feat = model.FeatureManager.FeatureMoveBody(
        0,  # swMoveBodyType_Translate
        copy, count,
        dx, dy, dz,
        0, 0, 0, 0, 0,
    )
    return feat is not None


def combine_bodies_add(model, body_name1: str, body_name2: str) -> bool:
    """实体合并（布尔加）。"""
    clear_selection(model)
    select_by_id(model, body_name1, "SOLIDBODY", append=False, mark=0)
    select_by_id(model, body_name2, "SOLIDBODY", append=True, mark=1)
    feat = model.FeatureManager.FeatureCombine(
        0,  # swCombineType_Add
        False,  # 不保留原实体
    )
    return feat is not None


def combine_bodies_subtract(model, main_body: str, subtract_body: str) -> bool:
    """实体减除（布尔减）。"""
    clear_selection(model)
    select_by_id(model, main_body, "SOLIDBODY", append=False)
    select_by_id(model, subtract_body, "SOLIDBODY", append=True)
    feat = model.FeatureManager.FeatureCombine(
        1,  # swCombineType_Subtract
        False,
    )
    return feat is not None


def combine_bodies_intersect(model, body_names: List[str]) -> bool:
    """实体相交（布尔交）。"""
    clear_selection(model)
    for name in body_names:
        select_by_id(model, name, "SOLIDBODY", append=True)
    feat = model.FeatureManager.FeatureCombine(
        2,  # swCombineType_Intersect
        False,
    )
    return feat is not None


def delete_body(model, body_names: List[str]) -> bool:
    """删除实体。"""
    clear_selection(model)
    for name in body_names:
        select_by_id(model, name, "SOLIDBODY", append=True)
    feat = model.FeatureManager.FeatureDeleteBody()
    return feat is not None


def save_bodies(model, body_names: List[str], output_paths: List[str]) -> bool:
    """将指定实体保存为独立零件文件。需 body_names 和 output_paths 等长。"""
    clear_selection(model)
    for name in body_names:
        select_by_id(model, name, "SOLIDBODY", append=True)
    try:
        feat = model.FeatureManager.FeatureSaveBody(
            output_paths,
            body_names,
            "",
            False,  # 不保存装配体
            False,
        )
        return feat is not None
    except Exception:
        return False


def get_solid_body_names(model) -> List[str]:
    """获取所有实体名称列表。"""
    bodies = model.GetBodies2(swSolidBody, False)
    if not bodies:
        return []
    return [body.Name for body in bodies]


# === 特征管理 ===


def get_feature_names(model) -> List[str]:
    """获取所有特征名称。"""
    names = []
    try:
        feat = model.FirstFeature
    except Exception:
        try:
            feat = model.FirstFeature()
        except Exception:
            return names
    while feat is not None:
        try:
            names.append(feat.Name)
            feat = feat.GetNextFeature
        except Exception:
            break
    return names


def get_feature_by_name(model, name: str):
    """按名称查找特征。"""
    try:
        return model.FeatureByName(name)
    except Exception:
        return None


def suppress_feature(model, name: str, suppress: bool = True) -> bool:
    """压缩或解除压缩特征。用 early binding 访问 SetSuppression2。"""
    feat = get_feature_by_name(model, name)
    if feat is None:
        return False
    # 先尝试 early binding
    i_feat = get_eb_ifeature(feat)
    if i_feat is not None:
        try:
            r = i_feat.SetSuppression2(
                0 if suppress else 3,  # 0=压缩, 3=取消压缩
                1,  # swFeatureSuppressAction_ThisConfiguration
            )
            return r == 0 or r is True
        except Exception:
            pass
    # fallback: late-binding
    try:
        feat.SetSuppression2(
            0 if suppress else 3,
            1,
        )
        return True
    except Exception:
        return False


def unsuppress_feature(model, name: str) -> bool:
    """解除压缩。"""
    return suppress_feature(model, name, suppress=False)


def delete_feature(model, name: str) -> bool:
    """删除特征。"""
    feat = get_feature_by_name(model, name)
    if feat is None:
        return False
    try:
        feat.Select2(False, 0)
        model.EditDelete()
        return True
    except Exception:
        return False


def rollback_to_feature(model, name: str):
    """回滚到指定特征之后。name="" 回滚到顶部。"""
    feat = get_feature_by_name(model, name) if name else None
    try:
        if feat:
            model.SetFeatureRollbackBar(feat)
        else:
            model.SetFeatureRollbackBar(None)
    except Exception:
        pass


def roll_to_end(model):
    """回滚到最末端。"""
    rollback_to_feature(model, "")


# === 3D 草图 ===


class Sketch3D:
    """3D 草图上下文管理器。"""

    def __init__(self, model):
        self.model = model
        self.mgr = model.SketchManager

    def __enter__(self):
        self.mgr.Insert3DSketch(True)
        return self

    def __exit__(self, *args):
        clear_selection(self.model)
        self.mgr.Insert3DSketch(True)

    def line(self, x1, y1, z1, x2, y2, z2):
        return self.mgr.CreateLine(x1, y1, z1, x2, y2, z2)

    def spline(self, points: List[Tuple[float, float, float]]):
        segments = []
        for i in range(len(points) - 1):
            seg = self.mgr.CreateSpline(
                points[i][0], points[i][1], points[i][2],
                points[i + 1][0], points[i + 1][1], points[i + 1][2],
            )
            segments.append(seg)
        return segments


# === 拔模分析辅助 ===


def create_center_of_mass_point(model, config_name: str = ""):
    """在质心位置创建参考点。"""
    props = get_mass_properties(model)
    cx, cy, cz = props["center_of_mass"]
    select_by_id(model, "", "FACE", cx, cy, cz)  # 需要先选一个面
    clear_selection(model)
    try:
        point = model.FeatureManager.InsertReferencePoint(
            cx, cy, cz, 0, 0, 0
        )
        return point
    except Exception:
        return None


def offset_surface(model, face_names: List[str], distance: float,
                   flip: bool = False) -> bool:
    """偏移曲面。distance 为偏移距离(m)，正值向外，负值向内。"""
    clear_selection(model)
    for name in face_names:
        select_by_id(model, name, "FACE", append=True)
    feat = model.FeatureManager.InsertOffsetSurface(
        distance, flip, False, False,
    )
    return feat is not None


# === 特征命名 ===


def _name_last_feature(model, name: str):
    """将最后一个特征命名为指定名称。避免自动名冲突，方便后续 SelectByID2。"""
    try:
        feat = model.FirstFeature
        last = None
        while feat:
            last = feat
            nxt = feat.GetNextFeature
            if nxt is None:
                break
            feat = nxt
        if last:
            last.Name = name
    except Exception:
        pass
