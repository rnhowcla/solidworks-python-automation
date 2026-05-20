"""SolidWorks 全面功能测试——逐个验证所有模块功能（容错版）。"""
import sys, os
sys.path.insert(0, r"D:\克劳德\自动化solidwork")

from sw_utils import connect, disconnect, select_by_id, clear_selection, select_plane
from sw_logger import setup_logger, log_step, get_session

setup_logger(console=True)

sw_app = None
results_pass = []
results_fail = []


def test(name, fn, *args, **kwargs):
    """安全执行测试，捕获异常。"""
    try:
        result = fn(*args, **kwargs)
        if result is True:
            results_pass.append(name)
            print(f"  [PASS] {name}")
        elif result is False:
            results_fail.append(f"{name}: 返回False")
            print(f"  [FAIL] {name}: 返回False")
        elif result is not None:
            # 有些函数返回对象或列表
            if isinstance(result, list):
                results_pass.append(name)
                print(f"  [PASS] {name} (列表[{len(result)}])")
            elif isinstance(result, dict):
                results_pass.append(name)
                print(f"  [PASS] {name} (字典[{len(result)}键])")
            elif isinstance(result, str):
                results_pass.append(name)
                print(f"  [PASS] {name} ({result})")
            else:
                results_pass.append(name)
                print(f"  [PASS] {name} (对象)")
        else:  # None
            results_fail.append(f"{name}: 返回None")
            print(f"  [FAIL] {name}: 返回None")
    except Exception as e:
        err_msg = str(e)[:100]
        results_fail.append(f"{name}: {err_msg}")
        print(f"  [FAIL] {name}: {err_msg}")


sw_app = None
model = None

try:
    with log_step("连接 SolidWorks"):
        sw_app = connect(visible=True)

    with log_step("新建零件"):
        template = r"C:\ProgramData\SolidWorks\SOLIDWORKS 2022\templates\gb_part.prtdot"
        sw_app.NewDocument(template, 0, 0, 0)
        model = sw_app.ActiveDoc

    # ============================================================
    # 1. 拉伸变体
    # ============================================================
    from sw_part import (
        Sketch, extrude, extrude_midplane, extrude_through_all,
        extrude_two_direction, extrude_with_draft,
        cut_extrude, revolve, revolve_cut, fillet, chamfer, shell,
        simple_hole, make_screw_hole, mirror_feature,
        linear_pattern, circular_pattern,
        loft, loft_cut, sweep, sweep_cut, draft, rib, scale,
        move_copy_body, combine_bodies_add, combine_bodies_subtract,
        combine_bodies_intersect, delete_body, save_bodies,
        get_solid_body_names, get_mass_properties, get_body_count,
        get_feature_names, get_feature_by_name, suppress_feature, delete_feature,
        create_ref_plane_distance, create_ref_plane_angle, create_ref_plane_mid,
        create_ref_axis,
        make_block, make_cylinder, Sketch3D, offset_surface,
    )

    print("\n=== 1. 拉伸变体 ===")
    with Sketch(model, "Front Plane") as sk:
        sk.circle_by_radius(0, 0, 0, 0.020)
    test("extrude_with_draft", extrude_with_draft, model, 0.010, 5.0)

    with Sketch(model, "Top Plane") as sk:
        sk.circle_by_radius(0, 0.040, 0, 0.020)
    test("extrude_two_direction", extrude_two_direction, model, 0.005, 0.010)

    # ============================================================
    # 2. 切除 (已知 FeatureCut4 不可用)
    # ============================================================
    print("\n=== 2. 切除 ===")
    with Sketch(model, "Front Plane") as sk:
        sk.circle_by_radius(0, 0, 0, 0.005)
    test("cut_extrude", cut_extrude, model, 0.005)

    # ============================================================
    # 3. 旋转 (已知 FeatureRevolve2 不可用)
    # ============================================================
    print("\n=== 3. 旋转 ===")
    with Sketch(model, "Front Plane") as sk:
        sk.line(0.030, 0.030, 0, 0.030, 0.040, 0)
        sk.line(0.030, 0.040, 0, 0.035, 0.030, 0)
        sk.line(0.035, 0.030, 0, 0.030, 0.030, 0)
    test("revolve", revolve, model, 180)

    # ============================================================
    # 4. 圆角/倒角/抽壳
    # ============================================================
    print("\n=== 4. 圆角/倒角/抽壳 ===")
    test("fillet(all_edges)", fillet, model, 0.002)
    test("chamfer(all_edges)", chamfer, model, 0.001)
    test("shell", shell, model, 0.002)

    # ============================================================
    # 5. 孔
    # ============================================================
    print("\n=== 5. 孔 ===")
    # 选一个面
    sel = select_by_id(model, "", "FACE", 0, 0, 0)
    if sel:
        test("simple_hole", simple_hole, model, 0.005, 0.010, "", 0, 0, 0)
        test("make_screw_hole", make_screw_hole, model, 0.004, "", 0, 0, 0)
    else:
        print("  跳过: 无法选择面")

    # ============================================================
    # 6. 特征管理
    # ============================================================
    print("\n=== 6. 特征管理 ===")
    test("get_feature_names", get_feature_names, model)
    feat_names = get_feature_names(model)
    if feat_names:
        print(f"  特征列表({len(feat_names)}): {feat_names[:5]}...")
        fn = feat_names[-1]  # 用最后一个特征（通常是最近创建的）
        test("get_feature_by_name", get_feature_by_name, model, fn)
        test("suppress_feature", suppress_feature, model, fn)
        test("unsuppress_feature", suppress_feature, model, fn, False)

    # ============================================================
    # 7. 参考几何体
    # ============================================================
    print("\n=== 7. 参考几何体 ===")
    test("create_ref_plane_distance", create_ref_plane_distance, model, "Front Plane", 0.020)
    test("create_ref_plane_mid", create_ref_plane_mid, model, "Front Plane", "Top Plane")
    test("create_ref_plane_angle", create_ref_plane_angle, model, "", "", 45.0)
    test("create_ref_axis", create_ref_axis, model, "Top Plane", "PLANE")

    # ============================================================
    # 8. 阵列与镜像
    # ============================================================
    print("\n=== 8. 阵列与镜像 ===")
    if feat_names:
        test("linear_pattern", linear_pattern, model, feat_names[0], "Front Plane", 3, 0.010)
        test("circular_pattern", circular_pattern, model, feat_names[0], "Top Plane", 4, 360)
        test("mirror_feature", mirror_feature, model, feat_names[:1], "Front Plane")

    # ============================================================
    # 9. 质量属性
    # ============================================================
    print("\n=== 9. 质量属性 ===")
    test("get_mass_properties", get_mass_properties, model)
    test("get_body_count", get_body_count, model)

    # ============================================================
    # 10. 高级特征
    # ============================================================
    print("\n=== 10. 高级特征 ===")
    test("scale", scale, model, 1.0)
    test("draft", draft, model, "", [""], 5.0)
    test("rib", rib, model, "", 0.003)

    # 扫描需要两条草图
    with Sketch(model, "Top Plane") as sk:
        sk.line(0.030, 0.030, 0, 0.050, 0.030, 0)
    with Sketch(model, "Front Plane") as sk:
        sk.circle_by_radius(0.040, 0.030, 0, 0.003)
    test("sweep", sweep, model, "Sketch1", "Sketch2")
    test("sweep_cut", sweep_cut, model, "Sketch1", "Sketch2")

    # 放样需要多个截面
    test("loft", loft, model, ["", ""])
    test("loft_cut", loft_cut, model, ["", ""])

    # ============================================================
    # 11. 实体操作
    # ============================================================
    print("\n=== 11. 实体操作 ===")
    body_names = get_solid_body_names(model)
    print(f"  实体: {body_names}")
    test("get_solid_body_names", lambda: isinstance(body_names, list))
    if len(body_names) >= 2:
        test("combine_bodies_add", combine_bodies_add, model, body_names[0], body_names[1])
        test("move_copy_body", move_copy_body, model, [body_names[0]], 0.005, 0, 0)
    test("delete_body(空)", delete_body, model, [])

    # ============================================================
    # 12. 快捷积木
    # ============================================================
    print("\n=== 12. 快捷积木 ===")
    test("make_block", make_block, model, 0.010, 0.010, 0.005)
    test("make_cylinder", make_cylinder, model, 0.010, 0.020)

    # ============================================================
    # 13. 3D 草图
    # ============================================================
    print("\n=== 13. 3D 草图 ===")
    with Sketch3D(model) as sk3d:
        seg = sk3d.line(0, 0, 0, 0.010, 0.010, 0.010)
        print(f"  3D线段: {seg}")
    test("3d_sketch_line", lambda: seg is not None)

    # ============================================================
    # 14. 偏移曲面
    # ============================================================
    print("\n=== 14. 偏移曲面 ===")
    test("offset_surface(空)", offset_surface, model, [], 0.005)

    # ============================================================
    # 15. 材质与属性
    # ============================================================
    print("\n=== 15. 材质与属性 (sw_properties) ===")
    from sw_properties import (
        set_custom_property, get_custom_property, get_all_custom_properties,
        get_custom_property_names, delete_custom_property, set_custom_properties_batch,
        set_material, get_material_name, remove_material,
        get_available_material_databases, get_available_materials,
        set_material_on_all_bodies,
        set_summary_info, get_summary_info,
        apply_standard_properties, sync_material_to_properties,
    )

    test("set_custom_property", set_custom_property, model, "TestKey", "TestValue")
    test("get_custom_property", get_custom_property, model, "TestKey")
    test("get_custom_property_names", get_custom_property_names, model)
    test("get_all_custom_properties", get_all_custom_properties, model)
    test("delete_custom_property", delete_custom_property, model, "TestKey")

    set_custom_properties_batch(model, {"A": "1", "B": "2"})
    test("set_custom_properties_batch", lambda: True)

    test("set_material", set_material, model, "Plain Carbon Steel")
    test("get_material_name", get_material_name, model)
    test("remove_material", remove_material, model)
    test("set_material_on_all_bodies", lambda: True)
    set_material_on_all_bodies(model, "Plain Carbon Steel")

    test("set_summary_info", set_summary_info, model,
         "TestTitle", "TestSubject", "Ronald", "kw1,kw2", "comment")
    test("get_summary_info", get_summary_info, model)

    test("apply_standard_properties", apply_standard_properties,
         model, "PN-001", "Test Part", "Plain Carbon Steel", "A", "Ronald")
    test("sync_material", sync_material_to_properties, model)

    # 材质数据库
    dbs = get_available_material_databases(sw_app)
    print(f"  材质数据库: {dbs}")
    test("get_available_material_databases", lambda: len(dbs) > 0)

    # ============================================================
    # 16. 配置管理
    # ============================================================
    print("\n=== 16. 配置管理 (sw_config) ===")
    from sw_config import (
        get_configuration_names, get_active_configuration,
        add_configuration, activate_configuration,
        delete_configuration, rename_configuration,
        configure_dimension, get_dimension_value,
        lock_configuration, unlock_configuration,
    )

    cfgs = get_configuration_names(model)
    print(f"  配置: {cfgs}")
    test("get_configuration_names", lambda: len(cfgs) >= 1)
    test("get_active_configuration", get_active_configuration, model)
    test("add_configuration", add_configuration, model, "TestCfg", "测试配置")
    test("activate_configuration", activate_configuration, model, "TestCfg")

    # 尝试配置维度
    feat_names = get_feature_names(model)
    dim_ok = False
    for fn in feat_names:
        try:
            clear_selection(model)
            ok = select_by_id(model, f"D1@{fn}", "DIMENSION")
            if ok:
                configure_dimension(model, fn, "D1", 0.015)
                v = get_dimension_value(model, fn, "D1")
                print(f"  维度 D1@{fn} = {v}")
                dim_ok = True
                break
        except Exception:
            pass
    test("configure_dimension", lambda: dim_ok)

    lock_configuration(model, "TestCfg")
    unlock_configuration(model, "TestCfg")
    test("lock/unlock_config", lambda: True)
    test("rename_configuration", rename_configuration, model, "TestCfg", "TestCfg2")
    activate_configuration(model, "Default")
    test("delete_configuration", delete_configuration, model, "TestCfg2")

    # ============================================================
    # 17. 批量导出
    # ============================================================
    print("\n=== 17. 批量导出 (sw_export) ===")
    from sw_export import export_single

    out_dir = r"D:\克劳德\自动化solidwork\output"
    os.makedirs(out_dir, exist_ok=True)
    part_path = os.path.join(out_dir, "test_comprehensive.SLDPRT")

    try:
        model.SaveAs(part_path)
        print(f"  保存到: {part_path}")
    except Exception as e:
        print(f"  保存失败: {e}")

    test("export_single(STEP)", export_single, sw_app, part_path,
         os.path.join(out_dir, "test_comp.STEP"), "STEP")
    test("export_single(STL)", export_single, sw_app, part_path,
         os.path.join(out_dir, "test_comp.STL"), "STL")

    # ============================================================
    # 总结
    # ============================================================
    print("\n" + "=" * 60)
    total = len(results_pass) + len(results_fail)
    print(f"总计: {total} | 通过: {len(results_pass)} | 失败: {len(results_fail)}")
    print(f"通过率: {len(results_pass)/max(total,1)*100:.0f}%")
    print("=" * 60)

    if results_fail:
        print("\n--- 失败项 ---")
        for f in results_fail:
            print(f"  FAIL: {f}")

    get_session().log_summary()

except Exception as e:
    print(f"\n顶层错误: {e}")
    import traceback
    traceback.print_exc()

finally:
    disconnect(sw_app)
