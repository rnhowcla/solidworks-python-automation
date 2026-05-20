"""SolidWorks 核心工具——连接、COM 管理、选择辅助、early binding 工具层。"""

import win32com.client
import pythoncom
from contextlib import contextmanager
from functools import lru_cache
from typing import Any, Callable, Optional, Tuple

from sw_constants import swDocPART, swDocASSEMBLY, swDocDRAWING, swOpenDocOptions_Silent

# 中英文基准面名称映射
_PLANE_ALIASES = {
    "Front Plane": ["Front Plane", "前视基准面"],
    "Top Plane": ["Top Plane", "上视基准面"],
    "Right Plane": ["Right Plane", "右视基准面"],
}

# early-binding 缓存
_EB_TLB = None
_EB_I_FMGR = None
_EB_I_FEAT = None


def get_eb_module():
    """返回 early-binding 模块（缓存），用于访问 late-binding 不可用的 API。"""
    global _EB_TLB
    if _EB_TLB is None:
        _EB_TLB = win32com.client.gencache.EnsureModule(
            '{83A33D31-27C5-11CE-BFD4-00400513BB57}', 0, 30, 0
        )
    return _EB_TLB


def get_eb_ifmgr(model):
    """返回 early-bound IFeatureManager 对象。"""
    tlb = get_eb_module()
    key = '{6B39655E-381B-4BD0-89F5-640D48593F15}'
    if key not in tlb.CLSIDToClassMap:
        return None
    return tlb.CLSIDToClassMap[key](model.FeatureManager._oleobj_)


def get_eb_ifeature(feature):
    """返回 early-bound IFeature 对象（用于 GetDefinition 等）。"""
    tlb = get_eb_module()
    key = '{83A33D38-27C5-11CE-BFD4-00400513BB57}'
    if key not in tlb.CLSIDToClassMap:
        return None
    return tlb.CLSIDToClassMap[key](feature._oleobj_)


def call_or_attr(obj, name: str, *args):
    """统一处理 late-binding 下 method 可能是属性也可能是方法的模式。

    用法: call_or_attr(model, "GetConfigurationNames") 或 call_or_attr(model, "GetTitle")
    """
    try:
        val = getattr(obj, name)
    except AttributeError:
        return None
    if args:
        return val(*args)
    if callable(val):
        return val()
    return val


def connect(visible: bool = True, new_instance: bool = True, early_bind: bool = True):
    """连接 SolidWorks。默认启动新实例并设为可见。

    early_bind=True 使用 gencache.EnsureDispatch（推荐），可获得：
    - vtable 直接调用（比 IDispatch 快）
    - constants 枚举常量
    - 更多方法无需 _oleobj_ 绕过
    """
    pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
    dispatch_fn = win32com.client.gencache.EnsureDispatch if early_bind else win32com.client.Dispatch
    try:
        if new_instance:
            sw_app = dispatch_fn("SldWorks.Application")
        else:
            sw_app = win32com.client.GetActiveObject("SldWorks.Application")
    except Exception:
        sw_app = win32com.client.Dispatch("SldWorks.Application")
    sw_app.Visible = visible
    return sw_app


def disconnect(sw_app=None):
    """释放 COM 线程。脚本退出前调用。传入 sw_app 会自动关闭所有文档。"""
    if sw_app is not None:
        try:
            sw_app.CloseAllDocuments(True)
        except Exception:
            pass
        sw_app = None
        import gc; gc.collect()
    pythoncom.CoUninitialize()


def nothing():
    """返回 COM Nothing 变体，用于 SelectByID2 的 Callout 参数。"""
    return win32com.client.VARIANT(pythoncom.VT_DISPATCH, None)


def missing():
    """返回 COM Missing 值，用于可选参数。"""
    return pythoncom.Missing


def byref_int(value: int = 0):
    """创建 ByRef int VARIANT，用于 Errors/Warnings 输出参数。"""
    return win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, value)


def open_doc(sw_app, path: str, doc_type: int = swDocPART, silent: bool = True):
    """静默打开文档，返回 (model, errors, warnings)。"""
    options = swOpenDocOptions_Silent if silent else 0
    errors = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, -1)
    warnings = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, -1)
    model = sw_app.OpenDoc6(path, doc_type, options, "", errors, warnings)
    return model, errors.value, warnings.value


@contextmanager
def open_doc_ctx(sw_app, path: str, doc_type: int = swDocPART, silent: bool = True):
    """上下文管理器——自动关闭文档并置 None。"""
    model = None
    try:
        model, errors, warnings = open_doc(sw_app, path, doc_type, silent)
        yield model
    finally:
        if model is not None:
            try:
                sw_app.CloseDoc(_get_title(model))
            except Exception:
                pass
            model = None


def new_doc(sw_app, template_path: str, doc_type: int = swDocPART):
    """从模板新建文档，返回 model。"""
    model = sw_app.NewDocument(template_path, doc_type, 0, 0)
    return model


def select_by_id(model, name: str, sel_type: str, x: float = 0, y: float = 0, z: float = 0,
                 append: bool = False, mark: int = 0) -> bool:
    """使用 SelectByID2 安全选择实体。"""
    return model.Extension.SelectByID2(name, sel_type, x, y, z, append, mark, nothing(), 0)


def select_by_ray(model, x1, y1, z1, x2, y2, z2, sel_type, append: bool = False, mark: int = 0):
    """使用射线的选择——比坐标选择更可靠。

    sel_type: "EDGE"=1, "FACE"=2, "FEATURE"=4 等，也可直接传数值。
    """
    _SEL_MAP = {"EDGE": 1, "FACE": 2, "VERTEX": 3, "FEATURE": 4,
                "SKETCH": 8, "PLANE": 12, "AXIS": 15, "SOLIDBODY": 25}
    if isinstance(sel_type, str):
        sel_type = _SEL_MAP.get(sel_type.upper(), 1)
    return model.Extension.SelectByRay(
        float(x1), float(y1), float(z1),
        float(x2), float(y2), float(z2),
        int(sel_type), 2.0, append, mark, 0,
    )


def select_plane(model, plane_name: str, append: bool = False, mark: int = 0):
    """选择基准面——自动尝试中英文名称。"""
    names = _PLANE_ALIASES.get(plane_name, [plane_name])
    for name in names:
        if select_by_id(model, name, "PLANE", 0, 0, 0, append, mark):
            return True
    return False


def clear_selection(model):
    """清除所有选择。"""
    model.ClearSelection2(True)


def get_math_utility(sw_app):
    """获取数学工具对象。"""
    return sw_app.GetMathUtility()


def get_active_model(sw_app):
    """获取当前活动文档，无则返回 None。"""
    try:
        return sw_app.ActiveDoc
    except Exception:
        return None


def get_model_type(model) -> int:
    """获取文档类型：1=Part, 2=Assembly, 3=Drawing。"""
    try:
        return model.GetType()
    except TypeError:
        return model.GetType


def is_part(model) -> bool:
    return get_model_type(model) == swDocPART


def is_assembly(model) -> bool:
    return get_model_type(model) == swDocASSEMBLY


def is_drawing(model) -> bool:
    return get_model_type(model) == swDocDRAWING


def _get_title(model) -> str:
    """获取文档标题（兼容 early/late binding）。"""
    try:
        title = model.GetTitle
        if callable(title):
            return title()
        return str(title) if title else ""
    except Exception:
        return ""


def rebuild(model) -> bool:
    """重建模型。返回 True=成功。EditRebuild3 返回值：True=成功, False=重建错误。"""
    try:
        result = model.EditRebuild3
        if callable(result):
            result = result()
        return bool(result)
    except Exception:
        return False


def zoom_to_fit(model):
    """缩放到合适视图。"""
    model.ViewZoomToFit()


def save(model, silent: bool = True) -> bool:
    """静默保存当前文档。"""
    errors = byref_int(-1)
    warnings = byref_int(-1)
    options = 1 if silent else 0  # swSaveAsOptions_Silent
    return model.Save3(options, errors, warnings)


def save_as(model, path: str, silent: bool = True) -> bool:
    """另存为。注意：装配体/有外部引用的零件请用 ICopyDocument。"""
    errors = byref_int(-1)
    warnings = byref_int(-1)
    options = 1 if silent else 0
    return model.Extension.SaveAs(path, 0, options, missing(), errors, warnings)


def export(model, path: str, file_type: str) -> bool:
    """导出为其他格式（STEP, IGES, PDF 等）。"""
    errors = byref_int(-1)
    warnings = byref_int(-1)
    return model.Extension.SaveAs(path, 0, 1, missing(), errors, warnings)


def run_macro(sw_app, macro_path: str, module_name: str = "", proc_name: str = "main"):
    """运行 SolidWorks 宏（.swp 文件）。"""
    return sw_app.RunMacro2(macro_path, module_name, proc_name, 0, 0)


def get_visible(sw_app) -> bool:
    return sw_app.Visible


def set_background_processing(sw_app, enable: bool):
    """控制是否允许 SolidWorks 后台处理（批量任务时建议关闭）。"""
    sw_app.SetUserPreferenceToggle(66, enable)  # 66 = swUserPreferenceToggle_e.swBackgroundProcessing


# === 性能模式 ===


@contextmanager
def performance_mode(model, sw_app=None):
    """批量特征创建性能模式——关闭 UI 更新，结束后单次重建。

    官方推荐：SetAddToDB + SetDisplayWhenAdded + EnableGraphicsUpdate + CommandInProgress
    典型提升 10x-50x。

    用法:
        with performance_mode(model, sw_app):
            for step in steps:
                sketch + extrude...
    """
    if sw_app:
        try:
            sw_app.CommandInProgress = True
        except Exception:
            pass
    model.SetAddToDB(True)
    model.SetDisplayWhenAdded(False)
    try:
        model.IActiveView.EnableGraphicsUpdate = False
    except Exception:
        pass
    try:
        yield
    finally:
        model.SetAddToDB(False)
        model.SetDisplayWhenAdded(True)
        try:
            model.IActiveView.EnableGraphicsUpdate = True
        except Exception:
            pass
        if sw_app:
            try:
                sw_app.CommandInProgress = False
            except Exception:
                pass
        rebuild(model)


# === RPC 重试 ===


def com_retry(func, *args, retries: int = 5, delay: float = 1.0, **kwargs):
    """带 RPC_E_SERVERCALL_RETRYLATER 重试的 COM 调用。

    SW 忙碌时返回 HRESULT -2147417846，需等待后重试。
    """
    RPC_RETRY = -2147417846
    last_error = None
    for i in range(retries):
        try:
            return func(*args, **kwargs)
        except pythoncom.com_error as e:
            last_error = e
            if e.args[0] == RPC_RETRY and i < retries - 1:
                import time; time.sleep(delay)
            else:
                raise
        except AttributeError:
            raise
        except Exception as e:
            last_error = e
            if i < retries - 1:
                import time; time.sleep(delay)
            else:
                raise
    raise last_error
