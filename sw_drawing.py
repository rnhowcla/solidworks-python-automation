"""SolidWorks 工程图——视图、BOM、标注。"""

from typing import List, Optional

from sw_utils import nothing, byref_int, select_by_id, clear_selection
from sw_constants import (
    swDocDRAWING, swOpenDocOptions_Silent,
    swDrawingSheet, swDrawingSectionView, swDrawingDetailView,
    swDrawingProjectedView, swDrawingStandardView, swDrawingNamedView,
    swStandardViewFront, swStandardViewTop, swStandardViewRight,
    swStandardViewLeft, swStandardViewBottom, swStandardViewIsometric,
)


STD_VIEW_NAMES = {
    "front": "Front",
    "back": "Back",
    "left": "Left",
    "right": "Right",
    "top": "Top",
    "bottom": "Bottom",
}


def new_drawing(sw_app, template_path: str):
    """从模板新建工程图。"""
    return sw_app.NewDocument(template_path, swDocDRAWING, 0, 0)


def insert_predefined_views(draw_model, model_path: str) -> bool:
    """将模型插入预定义视图。需工程图模板含预定义视图框。"""
    return draw_model.InsertModelInPredefinedView(model_path)


def create_standard_view(draw_model, view_name: str = "Front"):
    """创建标准视图（Front/Top/Right/Left/Bottom/Back/Isometric）。"""
    try:
        model_name = draw_model.GetTitle
        if callable(model_name):
            model_name = model_name()
    except Exception:
        model_name = ""
    try:
        return draw_model.CreateDrawViewFromModelView3(model_name, view_name, 0, 0, 0)
    except Exception:
        try:
            # 尝试不同参数
            return draw_model.CreateDrawViewFromModelView3(model_name, view_name, 0.1, 0.1, 0)
        except Exception:
            return None


def create_projected_view(draw_model, parent_view, x: float, y: float):
    """从父视图创建投影视图。"""
    clear_selection(draw_model)
    select_by_id(draw_model, parent_view.Name, "DRAWINGVIEW")
    view = draw_model.CreateUnfoldedViewAt3(x, y, 0, False)
    return view


def create_section_view(draw_model, parent_view, x1, y1, z1, x2, y2, z2, vx, vy, vz):
    """创建剖面视图。(x1,y1,z1)->(x2,y2,z2) 为剖切线，(vx,vy,vz) 为视图位置。"""
    clear_selection(draw_model)
    select_by_id(draw_model, parent_view.Name, "DRAWINGVIEW")
    view = draw_model.CreateSectionViewAt5(
        x1, y1, z1, x2, y2, z2, vx, vy, vz,
        "",  # 默认标注
        False, 0, 0, False, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    )
    return view


def get_all_views(draw_model) -> list:
    """获取工程图中所有视图。"""
    views = []
    try:
        sheets = draw_model.GetViews
    except Exception:
        try:
            sheets = draw_model.GetViews()
        except Exception:
            return views
    if sheets:
        for sheet_views in sheets:
            for view in sheet_views:
                views.append(view)
    return views


def get_sheet_count(draw_model) -> int:
    """获取图纸页数。"""
    try:
        return draw_model.GetSheetCount
    except Exception:
        try:
            return draw_model.GetSheetCount()
        except Exception:
            return 0


def get_current_sheet(draw_model):
    """获取当前图纸。"""
    try:
        return draw_model.GetCurrentSheet
    except Exception:
        try:
            return draw_model.GetCurrentSheet()
        except Exception:
            return None


def activate_sheet(draw_model, sheet_name: str):
    """激活指定图纸。"""
    return draw_model.ActivateSheet(sheet_name)


def insert_bom(draw_model, table_anchor_name: str = "", x: float = 0, y: float = 0) -> bool:
    """插入 BOM 表。"""
    sel_by_id = select_by_id(draw_model, table_anchor_name, "SHEET", x, y, 0)
    try:
        bom = draw_model.InsertBomTable3(
            True,  # 使用模板
            x, y,
            1,  # 从顶层开始
            1,  # 仅顶层
            0,  # 零件配置分组
            1,  # 缩进编号
            0, 0, 0,  # 不显示编号
            False, False, False,
        )
        return bom is not None
    except Exception:
        return False


def set_view_display_mode(view, mode: int):
    """设置视图显示模式（线框/隐藏线/着色等）。"""
    view.DisplayMode = mode


def auto_dimension(view):
    """对视图中的实体自动标注尺寸。"""
    try:
        view.AutoDimension(True, True, True, True, True, 0, 0, 0)
    except Exception:
        pass


def rebuild_all(draw_model):
    """重建工程图中所有视图。"""
    try:
        draw_model.EditRebuild3
    except Exception:
        try:
            draw_model.EditRebuild3()
        except Exception:
            pass


def export_to_pdf(draw_model, pdf_path: str) -> bool:
    """将工程图导出为 PDF。"""
    errors = byref_int(-1)
    warnings = byref_int(-1)
    return draw_model.Extension.SaveAs(pdf_path, 0, 1, nothing(), errors, warnings)


def export_to_dwg(draw_model, dwg_path: str) -> bool:
    """将工程图导出为 DWG。"""
    errors = byref_int(-1)
    warnings = byref_int(-1)
    return draw_model.Extension.SaveAs(dwg_path, 0, 1, nothing(), errors, warnings)
