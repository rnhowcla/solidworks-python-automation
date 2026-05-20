"""SolidWorks 装配体——组件插入、配合、爆炸视图。"""

import win32com.client
import pythoncom
from typing import List, Optional

from sw_utils import nothing, byref_int, select_by_id, clear_selection
from sw_constants import (
    swDocPART, swDocASSEMBLY, swOpenDocOptions_Silent,
    swMateCOINCIDENT, swMateCONCENTRIC, swMatePERPENDICULAR,
    swMatePARALLEL, swMateTANGENT, swMateDISTANCE, swMateANGLE,
    swMateAlignALIGNED, swMateAlignANTI_ALIGNED, swMateAlignCLOSEST,
    swComponentFullyResolved, swComponentLightweight, swComponentSuppressed,
    SEL_TYPE,
)


def add_component(sw_app, assy_model, part_path: str,
                  x: float = 0, y: float = 0, z: float = 0,
                  config: str = "") -> Optional[object]:
    """向装配体插入组件。需先将零件静默载入内存。"""
    sw_app.DocumentVisible(False, swDocPART)
    sw_app.OpenDoc6(part_path, swDocPART, swOpenDocOptions_Silent, "", byref_int(-1), byref_int(-1))
    sw_app.DocumentVisible(True, swDocPART)
    comp = assy_model.AddComponent4(part_path, config, x, y, z)
    return comp


def add_components_batch(assy_model, paths: List[str],
                         positions: List[tuple]) -> List[Optional[object]]:
    """批量插入组件（无需预载）。paths 和 positions 需等长。"""
    comps = []
    for path, pos in zip(paths, positions):
        comp = assy_model.AddComponent4(path, "", pos[0], pos[1], pos[2])
        comps.append(comp)
    return comps


def get_components(assy_model) -> list:
    """获取装配体中所有组件。"""
    return list(assy_model.GetComponents(False))


def get_component_by_name(assy_model, name: str):
    """按名称获取组件（如 "Part1-1@AssemblyName"）。"""
    comps = get_components(assy_model)
    for comp in comps:
        if comp.Name2 == name:
            return comp
    return None


def supress_component(comp, suppress: bool = True):
    """压缩或解除压缩组件。"""
    if suppress:
        comp.SetSuppression2(swComponentSuppressed)
    else:
        comp.SetSuppression2(swComponentFullyResolved)
    return True


def set_component_lightweight(comp, lightweight: bool = True):
    """设置组件为轻化状态。"""
    if lightweight:
        comp.SetSuppression2(swComponentLightweight)
    else:
        comp.SetSuppression2(swComponentFullyResolved)
    return True


# === 配合 ===


def _select_entity(assy_model, name: str, sel_type: str, mark: int,
                   x: float = 0, y: float = 0, z: float = 0):
    """选择单个配合实体。"""
    if name:
        return select_by_id(assy_model, name, sel_type, x, y, z, append=(mark > 0), mark=mark)
    else:
        return select_by_id(assy_model, "", sel_type, x, y, z, append=(mark > 0), mark=mark)


def add_mate(assy_model, name1: str, sel_type1: str, name2: str, sel_type2: str,
             mate_type: int = swMateCOINCIDENT,
             alignment: int = swMateAlignCLOSEST,
             distance: float = 0, angle: float = 0,
             x1=0, y1=0, z1=0, x2=0, y2=0, z2=0) -> bool:
    """使用旧版 AddMate5 添加配合（兼容 SW2024 及以下）。"""
    clear_selection(assy_model)
    _select_entity(assy_model, name1, sel_type1, 0, x1, y1, z1)
    _select_entity(assy_model, name2, sel_type2, 1, x2, y2, z2)
    try:
        mate = assy_model.AddMate5(
            mate_type, alignment,
            distance > 0, distance,
            angle > 0, angle,
            0, 0, 0, 0, 0,
            False, False, False, 0, 0,
        )
        return mate is not None
    except Exception:
        return False


def add_mate_coincident(assy_model, name1: str, sel_type1: str,
                        name2: str, sel_type2: str) -> bool:
    return add_mate(assy_model, name1, sel_type1, name2, sel_type2, swMateCOINCIDENT)


def add_mate_concentric(assy_model, name1: str, sel_type1: str,
                        name2: str, sel_type2: str) -> bool:
    return add_mate(assy_model, name1, sel_type1, name2, sel_type2, swMateCONCENTRIC)


def add_mate_parallel(assy_model, name1: str, sel_type1: str,
                      name2: str, sel_type2: str) -> bool:
    return add_mate(assy_model, name1, sel_type1, name2, sel_type2, swMatePARALLEL)


def add_mate_perpendicular(assy_model, name1: str, sel_type1: str,
                           name2: str, sel_type2: str) -> bool:
    return add_mate(assy_model, name1, sel_type1, name2, sel_type2, swMatePERPENDICULAR)


def add_mate_tangent(assy_model, name1: str, sel_type1: str,
                     name2: str, sel_type2: str) -> bool:
    return add_mate(assy_model, name1, sel_type1, name2, sel_type2, swMateTANGENT)


def add_mate_distance(assy_model, name1: str, sel_type1: str,
                      name2: str, sel_type2: str, distance: float) -> bool:
    return add_mate(assy_model, name1, sel_type1, name2, sel_type2, swMateDISTANCE,
                    distance=distance)


def add_mate_angle(assy_model, name1: str, sel_type1: str,
                   name2: str, sel_type2: str, angle_deg: float) -> bool:
    return add_mate(assy_model, name1, sel_type1, name2, sel_type2, swMateANGLE,
                    angle=angle_deg * 3.141592653589793 / 180.0)


def try_create_mate_2025(assy_model, name1: str, type1: str, name2: str, type2: str,
                         mate_type: int = swMateCOINCIDENT,
                         alignment: int = swMateAlignCLOSEST) -> bool:
    """使用 SW2025 新 API CreateMate 添加配合。可能不稳定。"""
    clear_selection(assy_model)
    ok1 = select_by_id(assy_model, name1, type1, 0, 0, 0, False, 0)
    ok2 = select_by_id(assy_model, name2, type2, 0, 0, 0, True, 1)
    if not ok1 or not ok2:
        return False
    try:
        sel_mgr = assy_model.SelectionManager
        ent1 = sel_mgr.GetSelectedObject6(1, -1)
        ent2 = sel_mgr.GetSelectedObject6(2, -1)
        mate_data = assy_model.CreateMateData(mate_type)
        mate_data.EntitiesToMate = [ent1, ent2]
        mate_data.Alignment = alignment
        mate = assy_model.CreateMate(mate_data)
        return mate is not None
    except Exception:
        return False


# === 爆炸视图 ===


def create_explode_step(assy_model, comp_name: str, dx: float, dy: float, dz: float):
    """为指定组件创建爆炸步骤。"""
    clear_selection(assy_model)
    select_by_id(assy_model, comp_name, "COMPONENT")
    try:
        assy_model.Extension.CreateExplodeStep(
            dx, dy, dz,
            True,  # 平移
            True,  # 随子组件
        )
    except Exception:
        pass


# === 干涉检查 ===


def check_interference(assy_model, comp1_name: str, comp2_name: str) -> list:
    """检查两个组件间的干涉。返回干涉列表。"""
    clear_selection(assy_model)
    select_by_id(assy_model, comp1_name, "COMPONENT")
    select_by_id(assy_model, comp2_name, "COMPONENT", append=True)
    try:
        result = assy_model.ToolsCheckInterference3(
            0, False,  # swsCheckInterference_All = 0, 非止口检查
            True,      # Treat coincidence as interference
        )
        if result is None:
            return []
        interferences = result.GetInterferences()
        return list(interferences) if interferences else []
    except Exception:
        return []
