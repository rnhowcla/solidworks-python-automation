"""SolidWorks 配置与设计表——配置创建/切换/删除、参数化变体。"""

from typing import List, Optional, Dict, Callable
import os

from sw_utils import nothing, select_by_id, clear_selection
from sw_constants import swDocPART, swDocASSEMBLY


def get_configuration_names(model) -> List[str]:
    """获取所有配置名称。"""
    try:
        names = model.GetConfigurationNames
    except Exception:
        try:
            names = model.GetConfigurationNames()
        except Exception:
            return []
    return list(names) if names else []


def get_active_configuration(model) -> str:
    """获取当前活跃配置名称。"""
    try:
        cfg = model.GetActiveConfiguration
        return cfg.Name if cfg else ""
    except Exception:
        try:
            cfg = model.GetActiveConfiguration()
            return cfg.Name if cfg else ""
        except Exception:
            return ""


def activate_configuration(model, name: str) -> bool:
    """切换活跃配置。"""
    try:
        result = model.ShowConfiguration2(name)
        return result == True
    except Exception:
        try:
            result = model.ShowConfiguration(name)
            return result == True
        except Exception:
            return False


def add_configuration(model, name: str, comment: str = "",
                      parent_config: str = "默认") -> bool:
    """添加新配置（从父配置复制）。"""
    # 先尝试新版 API AddConfiguration3
    try:
        result = model.AddConfiguration3(name, comment, "", 1, 1, parent_config, "")
        return result == 0
    except Exception:
        pass

    # 回退：尝试旧版 API AddConfiguration
    try:
        result = model.AddConfiguration(name, comment, parent_config)
        return result == 0 or result is not None
    except Exception:
        pass

    # 最后：尝试最少参数
    try:
        result = model.AddConfiguration3(name, comment, "", 1)
        return result == 0
    except Exception:
        return False


def delete_configuration(model, name: str) -> bool:
    """删除配置（不能删除最后一个）。"""
    configs = get_configuration_names(model)
    if len(configs) <= 1:
        return False
    try:
        result = model.DeleteConfiguration2(name)
        return result == True
    except Exception:
        try:
            result = model.DeleteConfiguration(name)
            return result == True
        except Exception:
            return False


def rename_configuration(model, old_name: str, new_name: str) -> bool:
    """重命名配置。late-binding 下 ChangeConfigurationName 可能不可用。"""
    try:
        if activate_configuration(model, old_name):
            try:
                return model.ChangeConfigurationName(old_name, new_name)
            except Exception:
                try:
                    return model.ChangeConfigurationName(old_name, new_name)
                except Exception:
                    return False
        return False
    except Exception:
        return False


def set_config_property(model, config_name: str, prop_name: str, value: str) -> bool:
    """设置配置级自定义属性。"""
    from sw_properties import set_custom_property
    return set_custom_property(model, prop_name, value, config_name)


def get_config_property(model, config_name: str, prop_name: str) -> Optional[str]:
    """读取配置级自定义属性。"""
    from sw_properties import get_custom_property
    return get_custom_property(model, prop_name, config_name)


def configure_dimension(model, feature_name: str, dim_name: str, value: float) -> bool:
    """修改特征下指定维度的值（在当前配置中）。value 单位为米。"""
    clear_selection(model)
    dim_full_name = f"{dim_name}@{feature_name}"
    ok = select_by_id(model, dim_full_name, "DIMENSION")
    if not ok:
        return False
    try:
        sel_mgr = model.SelectionManager
        disp_dim = sel_mgr.GetSelectedObject6(1, -1)
        if disp_dim:
            dim = disp_dim.GetDimension2(0)
            if dim:
                dim.Value = value
                model.EditRebuild3()
                return True
        return False
    except Exception:
        return False


def get_dimension_value(model, feature_name: str, dim_name: str) -> Optional[float]:
    """读取维度的当前值。返回米制。"""
    clear_selection(model)
    dim_full_name = f"{dim_name}@{feature_name}"
    ok = select_by_id(model, dim_full_name, "DIMENSION")
    if not ok:
        return None
    try:
        sel_mgr = model.SelectionManager
        disp_dim = sel_mgr.GetSelectedObject6(1, -1)
        if disp_dim:
            dim = disp_dim.GetDimension2(0)
            if dim:
                return dim.Value
        return None
    except Exception:
        return None


def create_configurations_from_table(model, variants: List[Dict], base_config: str = "默认"):
    """从参数表创建多配置。variants 每项: {"name": str, "dimensions": {dim_name: value_m}, ...}。"""
    for variant in variants:
        name = variant["name"]
        add_configuration(model, name, parent_config=base_config)
        activate_configuration(model, name)
        if "dimensions" in variant:
            for feature_dim, value in variant["dimensions"].items():
                parts = feature_dim.split("@", 1)
                if len(parts) == 2:
                    configure_dimension(model, parts[1], parts[0], value)
        if "material" in variant:
            from sw_properties import set_material
            set_material(model, variant["material"], config_name=name)
        if "properties" in variant:
            from sw_properties import set_custom_properties_batch
            set_custom_properties_batch(model, variant["properties"], config_name=name)
    activate_configuration(model, base_config)


def generate_family_parts(sw_app, source_path: str, variants: List[Dict],
                          output_dir: str):
    """从参数表生成系列零件（每个配置导出为独立文件）。"""
    from sw_export import export_single
    from sw_utils import open_doc

    os.makedirs(output_dir, exist_ok=True)

    model = None
    base_name = os.path.splitext(os.path.basename(source_path))[0]
    try:
        model, _, _ = open_doc(sw_app, source_path, swDocPART, silent=True)
        if model is None:
            return []

        results = []
        for variant in variants:
            name = variant["name"]
            add_configuration(model, name)
            activate_configuration(model, name)
            if "dimensions" in variant:
                for feature_dim, value in variant["dimensions"].items():
                    parts = feature_dim.split("@", 1)
                    if len(parts) == 2:
                        configure_dimension(model, parts[1], parts[0], value)
            model.EditRebuild3()

            out_path = os.path.join(output_dir, f"{base_name}_{name}.STEP")
            export_single(sw_app, source_path, out_path, "STEP")
            results.append(out_path)

        return results
    finally:
        if model is not None:
            try:
                title = model.GetTitle
                if callable(title):
                    title = title()
                sw_app.CloseDoc(title)
            except Exception:
                pass


def lock_configuration(model, config_name: str = ""):
    """锁定配置，防止意外修改。"""
    if not config_name:
        config_name = get_active_configuration(model)
    try:
        model.LockConfiguration(config_name, True)
    except Exception:
        pass


def unlock_configuration(model, config_name: str = ""):
    """解锁配置。"""
    if not config_name:
        config_name = get_active_configuration(model)
    try:
        model.LockConfiguration(config_name, False)
    except Exception:
        pass
