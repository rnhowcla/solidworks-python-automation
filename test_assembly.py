"""装配体模块测试——组件插入、配合、爆炸、干涉检查。"""
import sys, os
sys.path.insert(0, r"D:\克劳德\自动化solidwork")

from sw_utils import connect, disconnect, select_by_id, clear_selection
from sw_constants import swDocPART, swDocASSEMBLY
from sw_logger import setup_logger, log_step, get_session

setup_logger(console=True)

sw_app = None
results_pass = []
results_fail = []


def test(name, fn, *args, **kwargs):
    try:
        result = fn(*args, **kwargs)
        if result is True:
            results_pass.append(name)
            print(f"  [PASS] {name}")
        elif result is False:
            results_fail.append(f"{name}: 返回False")
            print(f"  [FAIL] {name}: 返回False")
        elif isinstance(result, list):
            results_pass.append(name)
            print(f"  [PASS] {name} (列表[{len(result)}])")
        elif isinstance(result, str):
            results_pass.append(name)
            print(f"  [PASS] {name} ({result})")
        elif result is not None:
            results_pass.append(name)
            print(f"  [PASS] {name} (对象)")
        else:
            results_fail.append(f"{name}: 返回None")
            print(f"  [FAIL] {name}: 返回None")
    except Exception as e:
        err_msg = str(e)[:120]
        results_fail.append(f"{name}: {err_msg}")
        print(f"  [FAIL] {name}: {err_msg}")


try:
    # ============================================================
    # 0. 准备：创建两个零件用于装配
    # ============================================================
    with log_step("连接 SolidWorks"):
        sw_app = connect(visible=True)

    out_dir = r"D:\克劳德\自动化solidwork\output"
    os.makedirs(out_dir, exist_ok=True)

    from sw_part import Sketch, extrude, make_cylinder

    # 零件 1: 底板
    part1_path = os.path.join(out_dir, "_test_base.SLDPRT")
    with log_step("创建底板零件"):
        template = r"C:\ProgramData\SolidWorks\SOLIDWORKS 2022\templates\gb_part.prtdot"
        sw_app.NewDocument(template, 0, 0, 0)
        m1 = sw_app.ActiveDoc
        with Sketch(m1, "Front Plane") as sk:
            sk.line(-0.050, -0.040, 0, 0.050, -0.040, 0)
            sk.line(0.050, -0.040, 0, 0.050, 0.040, 0)
            sk.line(0.050, 0.040, 0, -0.050, 0.040, 0)
            sk.line(-0.050, 0.040, 0, -0.050, -0.040, 0)
        extrude(m1, 0.010)
        m1.SaveAs(part1_path)

    # 零件 2: 圆柱销
    part2_path = os.path.join(out_dir, "_test_pin.SLDPRT")
    with log_step("创建圆柱销零件"):
        sw_app.NewDocument(template, 0, 0, 0)
        m2 = sw_app.ActiveDoc
        with Sketch(m2, "Front Plane") as sk:
            sk.circle_by_radius(0, 0, 0, 0.008)
        extrude(m2, 0.030)
        m2.SaveAs(part2_path)

    # ============================================================
    # 1. 新建装配体
    # ============================================================
    print("\n=== 1. 装配体基础 ===")
    with log_step("新建装配体"):
        asm_template = r"C:\ProgramData\SolidWorks\SOLIDWORKS 2022\templates\gb_assembly.asmdot"
        sw_app.NewDocument(asm_template, swDocASSEMBLY, 0, 0)
        asm = sw_app.ActiveDoc

    # 测试组件插入
    from sw_assembly import (
        add_component, add_components_batch, get_components,
        get_component_by_name, supress_component, set_component_lightweight,
        add_mate, add_mate_coincident, add_mate_concentric,
        add_mate_parallel, add_mate_perpendicular, add_mate_tangent,
        add_mate_distance, add_mate_angle,
        try_create_mate_2025,
        create_explode_step, check_interference,
    )

    print("\n=== 2. 组件插入 ===")
    test("add_component(base)", add_component, sw_app, asm, part1_path, 0, 0, 0)
    test("add_component(pin)", add_component, sw_app, asm, part2_path, 0.020, 0, 0)

    comps = get_components(asm)
    print(f"  组件数: {len(comps)}")
    test("get_components", lambda: len(comps) >= 2)

    if comps:
        comp_name = comps[0].Name2
        print(f"  第一个组件: {comp_name}")
        comp = get_component_by_name(asm, comp_name)
        test("get_component_by_name", lambda: comp is not None)

    # 压缩/轻化
    if comps:
        test("supress_component", supress_component, comps[0], True)
        test("unsuppress_component", supress_component, comps[0], False)
        test("set_lightweight", set_component_lightweight, comps[0], False)

    # ============================================================
    # 3. 配合
    # ============================================================
    print("\n=== 3. 配合 ===")

    # 尝试面配合（需要用正确的面名）
    if len(comps) >= 2:
        # 用 AddMate5
        test("add_mate_coincident", add_mate_coincident,
             asm, "", "FACE", "", "FACE")
        test("add_mate_concentric", add_mate_concentric,
             asm, "", "FACE", "", "FACE")
        test("add_mate_parallel", add_mate_parallel,
             asm, "", "FACE", "", "FACE")
        test("add_mate_perpendicular", add_mate_perpendicular,
             asm, "", "FACE", "", "FACE")
        test("add_mate_tangent", add_mate_tangent,
             asm, "", "FACE", "", "FACE")
        test("add_mate_distance", add_mate_distance,
             asm, "", "FACE", "", "FACE", 0.010)
        test("add_mate_angle", add_mate_angle,
             asm, "", "FACE", "", "FACE", 45.0)

        # 尝试 CreateMate (SW2025+)
        test("try_create_mate_2025", try_create_mate_2025,
             asm, "", "FACE", "", "FACE")

    # ============================================================
    # 4. 爆炸视图
    # ============================================================
    print("\n=== 4. 爆炸视图 ===")
    if comps:
        test("create_explode_step", lambda: None)  # 不返回值
        try:
            clear_selection(asm)
            select_by_id(asm, comps[0].Name2, "COMPONENT")
            asm.Extension.CreateExplodeStep(0.010, 0, 0, True, True)
            print("  [PASS] create_explode_step")
            results_pass.append("create_explode_step")
        except Exception as e:
            print(f"  [FAIL] create_explode_step: {e}")
            results_fail.append(f"create_explode_step: {str(e)[:100]}")

    # ============================================================
    # 5. 干涉检查
    # ============================================================
    print("\n=== 5. 干涉检查 ===")
    if len(comps) >= 2:
        test("check_interference", check_interference,
             asm, comps[0].Name2, comps[1].Name2)

    # ============================================================
    # 6. 批量插入
    # ============================================================
    print("\n=== 6. 批量插入 ===")
    test("add_components_batch", add_components_batch,
         asm, [part2_path], [(0.040, 0, 0)])

    # ============================================================
    # 保存装配体
    # ============================================================
    asm_path = os.path.join(out_dir, "_test_assembly.SLDASM")
    try:
        asm.SaveAs(asm_path)
        print(f"\n装配体保存到: {asm_path}")
    except Exception as e:
        print(f"\n保存失败: {e}")

    # ============================================================
    # 总结
    # ============================================================
    print("\n" + "=" * 60)
    total = len(results_pass) + len(results_fail)
    print(f"装配体测试: {len(results_pass)}/{total} 通过")
    if results_fail:
        print("--- 失败项 ---")
        for f in results_fail:
            print(f"  FAIL: {f}")
    print("=" * 60)

    get_session().log_summary()

except Exception as e:
    print(f"\n顶层错误: {e}")
    import traceback
    traceback.print_exc()

finally:
    disconnect(sw_app)
