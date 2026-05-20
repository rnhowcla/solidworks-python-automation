"""工程图模块测试——视图创建、BOM、导出。"""
import sys, os
sys.path.insert(0, r"D:\克劳德\自动化solidwork")

from sw_utils import connect, disconnect, select_by_id, clear_selection, nothing, byref_int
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
    with log_step("连接 SolidWorks"):
        sw_app = connect(visible=True)

    out_dir = r"D:\克劳德\自动化solidwork\output"
    os.makedirs(out_dir, exist_ok=True)

    # 先创建零件用于工程图
    from sw_part import Sketch, extrude, make_cylinder
    from sw_constants import swDocPART, swDocDRAWING

    part_path = os.path.join(out_dir, "_test_draw_part.SLDPRT")
    with log_step("创建测试零件"):
        template = r"C:\ProgramData\SolidWorks\SOLIDWORKS 2022\templates\gb_part.prtdot"
        sw_app.NewDocument(template, 0, 0, 0)
        m = sw_app.ActiveDoc
        with Sketch(m, "Front Plane") as sk:
            sk.circle_by_radius(0, 0, 0, 0.030)
        extrude(m, 0.020)
        m.SaveAs(part_path)

    # ============================================================
    # 1. 新建工程图
    # ============================================================
    print("\n=== 1. 新建工程图 ===")
    from sw_drawing import (
        new_drawing, create_standard_view, create_projected_view,
        create_section_view, get_all_views, get_sheet_count,
        get_current_sheet, activate_sheet,
        insert_bom, set_view_display_mode, auto_dimension,
        rebuild_all, export_to_pdf, export_to_dwg,
    )

    # 找工程图模板
    draw_template = r"C:\ProgramData\SolidWorks\SOLIDWORKS 2022\templates\gb_a4p.drwdot"
    if not os.path.exists(draw_template):
        # fallback: try other common names
        for tpl in [
            r"C:\ProgramData\SolidWorks\SOLIDWORKS 2022\templates\gb_a4.drwdot",
            r"C:\ProgramData\SolidWorks\SOLIDWORKS 2022\templates\drawing.drwdot",
            r"C:\ProgramData\SolidWorks\SOLIDWORKS 2022\lang\chinese-simplified\Tutorial\drawing.drwdot",
        ]:
            if os.path.exists(tpl):
                draw_template = tpl
                break

    print(f"  模板: {draw_template}")
    print(f"  模板存在: {os.path.exists(draw_template)}")

    with log_step("新建工程图"):
        if os.path.exists(draw_template):
            draw = sw_app.NewDocument(draw_template, swDocDRAWING, 0, 0)
            print(f"  工程图: {draw}")
        else:
            print(f"  模板不存在，跳过工程图创建")
            draw = None

    if draw:
        # ============================================================
        # 2. 基础属性
        # ============================================================
        print("\n=== 2. 基础属性 ===")
        test("get_sheet_count", get_sheet_count, draw)
        test("get_current_sheet", get_current_sheet, draw)

        # ============================================================
        # 3. 视图创建
        # ============================================================
        print("\n=== 3. 视图创建 ===")

        # 标准视图
        with log_step("创建标准视图"):
            test("create_standard_view(Front)", create_standard_view, draw, "Front")
            test("create_standard_view(Top)", create_standard_view, draw, "Top")
            test("create_standard_view(Right)", create_standard_view, draw, "Right")
            test("create_standard_view(Isometric)", create_standard_view, draw, "Isometric")

        # 获取所有视图
        test("get_all_views", get_all_views, draw)

        # 重建
        with log_step("重建工程图"):
            test("rebuild_all", rebuild_all, draw)

        # ============================================================
        # 4. BOM 表
        # ============================================================
        print("\n=== 4. BOM 表 ===")
        test("insert_bom", insert_bom, draw, "", 0.1, 0.2)

        # ============================================================
        # 5. 导出
        # ============================================================
        print("\n=== 5. 导出 ===")
        pdf_path = os.path.join(out_dir, "_test_drawing.pdf")
        test("export_to_pdf", export_to_pdf, draw, pdf_path)
        if os.path.exists(pdf_path):
            print(f"  PDF 大小: {os.path.getsize(pdf_path)} bytes")
        else:
            print(f"  PDF 未生成")

        dwg_path = os.path.join(out_dir, "_test_drawing.dwg")
        test("export_to_dwg", export_to_dwg, draw, dwg_path)
        if os.path.exists(dwg_path):
            print(f"  DWG 大小: {os.path.getsize(dwg_path)} bytes")
        else:
            print(f"  DWG 未生成")

        # 保存工程图
        draw_path = os.path.join(out_dir, "_test_drawing.SLDDRW")
        draw.SaveAs(draw_path)
        print(f"  工程图保存到: {draw_path}")

    # ============================================================
    # 总结
    # ============================================================
    print("\n" + "=" * 60)
    total = len(results_pass) + len(results_fail)
    print(f"工程图测试: {len(results_pass)}/{total} 通过")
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
