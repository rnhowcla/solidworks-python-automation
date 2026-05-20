"""SolidWorks 材料与自定义属性——材质赋值、属性读写、摘要信息。"""

import win32com.client
import pythoncom
from typing import Optional, Dict, List

from sw_utils import nothing, byref_int


# 属性类型常量
swCustomInfoText = 30
swCustomInfoDate = 31
swCustomInfoNumber = 32
swCustomInfoYesOrNo = 33
swCustomInfoComputed = 34

# 常用 SW 材质数据库
DB_SOLIDWORKS_MATERIALS = "solidworks materials.sldmat"
DB_CUSTOM_MATERIALS = "custom materials.sldmat"
DB_SUSTAINABILITY_EXTRAS = "sustainability extras.sldmat"


def get_custom_property_manager(model, config_name: str = ""):
    """获取自定义属性管理器。config_name="" 为文件级属性。"""
    return model.Extension.CustomPropertyManager(config_name)


def get_custom_property_names(model, config_name: str = "") -> List[str]:
    """获取所有属性名称。"""
    mgr = get_custom_property_manager(model, config_name)
    try:
        names = mgr.GetNames
    except Exception:
        try:
            names = mgr.GetNames()
        except Exception:
            return []
    return list(names) if names else []


def get_custom_property(model, name: str, config_name: str = "") -> Optional[str]:
    """读取单个自定义属性值。返回 None 表示不存在。"""
    mgr = get_custom_property_manager(model, config_name)

    # 方式 1: Get5 (新版)
    try:
        val_out = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BSTR, '')
        resolved = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BSTR, '')
        was_resolved = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BOOL, False)
        result = mgr.Get5(name, False, resolved, val_out, was_resolved)
        if result == 0 and val_out.value:
            return str(val_out.value)
    except Exception:
        pass

    # 方式 2: Get (方法调用)
    try:
        result = mgr.Get(name)
        if result:
            return str(result)
    except Exception:
        pass

    return None


def get_all_custom_properties(model, config_name: str = "") -> Dict[str, str]:
    """读取所有自定义属性，返回字典。"""
    props = {}
    names = get_custom_property_names(model, config_name)
    for name in names:
        value = get_custom_property(model, name, config_name)
        if value is not None:
            props[name] = value
    return props


def set_custom_property(model, name: str, value: str, config_name: str = "",
                        overwrite: bool = True) -> bool:
    """设置自定义属性。Add3 可新增或覆盖。"""
    mgr = get_custom_property_manager(model, config_name)
    try:
        over = 0 if overwrite else 1
        result = mgr.Add3(name, swCustomInfoText, str(value), over)
        return result == 0 or result == 3  # 0=成功修改, 3=成功新增
    except Exception:
        return False


def set_custom_properties_batch(model, props: Dict[str, str], config_name: str = ""):
    """批量设置自定义属性。"""
    mgr = get_custom_property_manager(model, config_name)
    for name, value in props.items():
        try:
            mgr.Add3(name, swCustomInfoText, str(value), 0)
        except Exception:
            pass


def delete_custom_property(model, name: str, config_name: str = "") -> bool:
    """删除自定义属性。"""
    mgr = get_custom_property_manager(model, config_name)
    try:
        result = mgr.Delete(name)
        return result == 0 or result == True
    except Exception:
        try:
            result = mgr.Delete(name)
            return result == 0 or result == True
        except Exception:
            return False


def set_material(model, material_name: str, database: str = DB_SOLIDWORKS_MATERIALS,
                 config_name: str = "默认"):
    """设置零件材质。database 可用 DB_SOLIDWORKS_MATERIALS 或自定义数据库路径。"""
    try:
        model.SetMaterialPropertyName2(config_name, database, material_name)
        return True
    except Exception:
        return False


def remove_material(model, config_name: str = "默认"):
    """移除材质（设为无材质）。"""
    try:
        model.SetMaterialPropertyName2(config_name, "", "")
        return True
    except Exception:
        return False


def get_material_name(model, config_name: str = "默认") -> str:
    """获取当前材质名称。"""
    try:
        return model.GetMaterialPropertyName2(config_name)
    except Exception:
        return ""


def get_available_materials(sw_app, database: str = DB_SOLIDWORKS_MATERIALS) -> List[str]:
    """获取指定数据库中所有材质名称。"""
    try:
        mat_db = sw_app.GetMaterialDatabase(database)
        if mat_db:
            cat_count = mat_db.GetCategoryCount()
            materials = []
            for i in range(cat_count):
                cat_name = mat_db.GetCategoryName(i)
                mat_count = mat_db.GetMaterialCount(cat_name)
                for j in range(mat_count):
                    mat_name = mat_db.GetMaterialName(cat_name, j)
                    materials.append(f"{cat_name}/{mat_name}")
            return materials
        return []
    except Exception:
        return []


def get_available_material_databases(sw_app) -> List[str]:
    """获取所有可用材质数据库。"""
    try:
        databases = sw_app.GetMaterialDatabases
        return list(databases) if databases else []
    except Exception:
        try:
            databases = sw_app.GetMaterialDatabases()
            return list(databases) if databases else []
        except Exception:
            return []


def set_material_on_body(model, body, material_name: str,
                         database: str = DB_SOLIDWORKS_MATERIALS,
                         config_name: str = "默认") -> bool:
    """为单个实体设置材质。"""
    try:
        result = body.SetMaterialProperty(config_name, database, material_name)
        return result == 1  # swBodyMaterialApplicationError_NoError
    except Exception:
        return False


def set_material_on_all_bodies(model, material_name: str,
                               database: str = DB_SOLIDWORKS_MATERIALS,
                               config_name: str = "默认"):
    """为所有实体设置材质。"""
    bodies = model.GetBodies2(0, False)  # swSolidBody=0
    if not bodies:
        return False
    for body in bodies:
        try:
            body.SetMaterialProperty(config_name, database, material_name)
        except Exception:
            pass
    return True


# === 摘要信息 ===


def set_summary_info(model, title: str = None, subject: str = None,
                     author: str = None, keywords: str = None,
                     comment: str = None):
    """设置文档摘要信息（文件属性）。late-binding 下 SummaryInfo 可能不可用。"""
    try:
        summary = model.SummaryInfo
        try:
            if title is not None:
                summary.Title = title
            if subject is not None:
                summary.Subject = subject
            if author is not None:
                summary.Author = author
            if keywords is not None:
                summary.Keywords = keywords
            if comment is not None:
                summary.Comment = comment
            return True
        except (AttributeError, TypeError):
            pass
    except Exception:
        pass

    try:
        summary = model.SummaryInfo()
        if title is not None:
            summary.Title = title
        if author is not None:
            summary.Author = author
        return True
    except Exception:
        return False


def get_summary_info(model) -> dict:
    """获取文档摘要信息。late-binding 下 SummaryInfo 可能不可用。"""
    try:
        summary = model.SummaryInfo
        return {
            "title": summary.Title,
            "subject": summary.Subject,
            "author": summary.Author,
            "keywords": summary.Keywords,
            "comment": summary.Comment,
        }
    except Exception:
        try:
            summary = model.SummaryInfo()
            return {
                "title": summary.Title,
                "author": summary.Author,
            }
        except Exception:
            return {}


# === 预设属性套件 ===


def apply_standard_properties(model, part_number: str, description: str,
                              material: str = None, revision: str = "A",
                              author: str = None, checked_by: str = None):
    """应用标准工程属性套件。"""
    props = {
        "PartNumber": part_number,
        "Description": description,
        "Revision": revision,
    }
    if author:
        props["Author"] = author
    if checked_by:
        props["CheckedBy"] = checked_by
    set_custom_properties_batch(model, props)

    if material:
        set_material(model, material)

    if author:
        set_summary_info(model, author=author)

    return True


def sync_material_to_properties(model, config_name: str = ""):
    """将材质名称和相关属性同步到自定义属性中。"""
    mat_name = get_material_name(model)
    if mat_name:
        set_custom_property(model, "Material", mat_name, config_name)
        try:
            mat_cust_mgr = model.MaterialUserPropertyValues2
            desc_val = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BSTR, '')
            resolved = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BSTR, '')
            was = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BOOL, False)
            mat_cust_mgr.Get5("Description", False, resolved, desc_val, was)
            if desc_val.value:
                set_custom_property(model, "MaterialDescription", desc_val.value, config_name)
        except Exception:
            pass
    return True
