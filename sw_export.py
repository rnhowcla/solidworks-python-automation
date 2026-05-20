"""SolidWorks 批量导出——STEP/IGES/STL/Parasolid/PDF/DXF/DWG。"""

import os
from typing import Optional, Callable, List

from sw_utils import (
    open_doc, nothing, byref_int,
    _get_title,
)
from sw_constants import swSaveAsCurrentVersion, swDocPART, swDocASSEMBLY, swDocDRAWING


# 格式扩展名映射
FORMAT_EXTENSIONS = {
    "STEP": ".step",
    "STEP214": ".step",
    "STEP242": ".step",
    "IGES": ".igs",
    "STL": ".stl",
    "PARASOLID": ".x_t",
    "PARASOLID_BIN": ".x_b",
    "ACIS": ".sat",
    "VRML": ".wrl",
    "DXF": ".dxf",
    "DWG": ".dwg",
    "PDF": ".pdf",
    "JPG": ".jpg",
    "PNG": ".png",
}

swSaveAsOptions_Silent = 1


def _extract_path(output_dir: str, input_path: str, ext: str) -> str:
    """从输入路径在输出目录生成对应输出路径。"""
    base = os.path.splitext(os.path.basename(input_path))[0]
    return os.path.join(output_dir, base + ext)


def export_single(sw_app, input_path: str, output_path: str,
                  export_format: str = "STEP") -> bool:
    """导出单个文档为指定格式。返回成功/失败。"""
    doc_type_map = {
        ".sldprt": swDocPART,
        ".sldasm": swDocASSEMBLY,
        ".slddrw": swDocDRAWING,
    }
    ext = os.path.splitext(input_path)[1].lower()
    doc_type = doc_type_map.get(ext, swDocPART)

    model = None
    try:
        model, errors, warnings = open_doc(sw_app, input_path, doc_type, silent=True)
        if model is None:
            return False

        errors = byref_int(-1)
        warnings = byref_int(-1)
        result = model.Extension.SaveAs(
            output_path,
            swSaveAsCurrentVersion,
            swSaveAsOptions_Silent,
            nothing(),
            errors,
            warnings,
        )

        if result:
            sw_app.CloseDoc(_get_title(model))
            return True
        return False

    except Exception:
        return False
    finally:
        if model is not None:
            try:
                sw_app.CloseDoc(_get_title(model))
            except Exception:
                pass


def export_batch(sw_app, input_paths: List[str], output_dir: str,
                 export_format: str = "STEP",
                 on_progress: Optional[Callable[[int, int, str], None]] = None) -> dict:
    """批量导出。返回 {path: result_bool}。

    on_progress(current, total, current_path) 进度回调。
    """
    ext = FORMAT_EXTENSIONS.get(export_format, ".step")
    os.makedirs(output_dir, exist_ok=True)

    results = {}
    total = len(input_paths)
    for i, path in enumerate(input_paths):
        output_path = _extract_path(output_dir, path, ext)
        ok = export_single(sw_app, path, output_path, export_format)
        results[path] = ok
        if on_progress:
            on_progress(i + 1, total, path)

    return results


def export_step(sw_app, input_path: str, output_path: str, version: str = "STEP242") -> bool:
    """导出 STEP（AP214 或 AP242）。"""
    return export_single(sw_app, input_path, output_path, version)


def export_iges(sw_app, input_path: str, output_path: str) -> bool:
    return export_single(sw_app, input_path, output_path, "IGES")


def export_stl(sw_app, input_path: str, output_path: str) -> bool:
    return export_single(sw_app, input_path, output_path, "STL")


def export_parasolid(sw_app, input_path: str, output_path: str) -> bool:
    return export_single(sw_app, input_path, output_path, "PARASOLID")


def export_pdf_from_drawing(sw_app, drawing_path: str, output_path: str = None) -> bool:
    """从工程图导出 PDF。若未指定 output_path，则同目录同名。"""
    if output_path is None:
        output_path = _extract_path(os.path.dirname(drawing_path), drawing_path, ".pdf")
    return export_single(sw_app, drawing_path, output_path, "PDF")


def export_dwg_from_drawing(sw_app, drawing_path: str, output_path: str = None) -> bool:
    """从工程图导出 DWG。"""
    if output_path is None:
        output_path = _extract_path(os.path.dirname(drawing_path), drawing_path, ".dwg")
    return export_single(sw_app, drawing_path, output_path, "DWG")


def export_dxf_from_drawing(sw_app, drawing_path: str, output_path: str = None) -> bool:
    """从工程图导出 DXF。"""
    if output_path is None:
        output_path = _extract_path(os.path.dirname(drawing_path), drawing_path, ".dxf")
    return export_single(sw_app, drawing_path, output_path, "DXF")


def export_image(sw_app, input_path: str, output_path: str,
                 image_format: str = "PNG") -> bool:
    """导出模型为图片（PNG/JPG）。需 SW 可见。"""
    return export_single(sw_app, input_path, output_path, image_format)


def save_copy(sw_app, input_path: str, output_path: str):
    """使用 ICopyDocument 复制文档（保留引用）。适合装配体。"""
    ext = os.path.splitext(input_path)[1].lower()
    if ext == ".sldasm":
        result = sw_app.ICopyDocument(
            input_path,  # source
            output_path,  # destination
            0,  # child_count
            [],  # from_children
            [],  # to_children
            1,  # swMoveCopyOptionsOverwriteExistingDocs
        )
        return result == 0
    else:
        return export_single(sw_app, input_path, output_path)


def export_pipe(sw_app, input_paths: List[str], output_dir: str,
                export_format: str = "STEP",
                on_progress: Optional[Callable[[int, int, str], None]] = None) -> dict:
    """批量导出的一种便捷别名（返回结果字典，值可能是输出路径或 None）。"""
    return export_batch(sw_app, input_paths, output_dir, export_format, on_progress)
