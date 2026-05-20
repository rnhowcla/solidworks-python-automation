"""简单建模测试：多特征堆叠 + 实体验证。"""
import sys, os
sys.path.insert(0, r"D:\克劳德\自动化solidwork")

from sw_utils import connect, disconnect
from sw_logger import setup_logger, log_step
from sw_part import Sketch, extrude, extrude_midplane, extrude_through_all, get_body_count, get_feature_names

setup_logger(console=True)

sw_app = None
try:
    with log_step("连接 SolidWorks"):
        sw_app = connect(visible=True)
        print(f"  SW 版本: {sw_app.RevisionNumber}")

    with log_step("新建零件"):
        template = r"C:\ProgramData\SolidWorks\SOLIDWORKS 2022\templates\gb_part.prtdot"
        sw_app.NewDocument(template, 0, 0, 0)
        model = sw_app.ActiveDoc
        print(f"  零件: {model.GetTitle}")

    # 1. 底座: Front Plane 矩形, Blind 10mm, merge=False
    with log_step("1/4 底座: Front Plane 矩形 Blind 10mm"):
        with Sketch(model, "Front Plane") as sk:
            sk.line(-0.050, -0.030, 0,  0.050, -0.030, 0)
            sk.line(0.050, -0.030, 0,   0.050,  0.030, 0)
            sk.line(0.050,  0.030, 0,  -0.050,  0.030, 0)
            sk.line(-0.050,  0.030, 0,  -0.050, -0.030, 0)
        ok = extrude(model, depth=0.010, merge=False)
        print(f"  底座: {'OK' if ok else 'FAIL'}")

    # 2. 竖圆柱: Front Plane 圆, Blind 30mm, merge=False
    with log_step("2/4 竖圆柱: Front Plane 圆 Blind 30mm"):
        with Sketch(model, "Front Plane") as sk:
            sk.circle_by_radius(0, 0, 0, 0.015)
        ok = extrude(model, depth=0.030, merge=False)
        print(f"  竖圆柱: {'OK' if ok else 'FAIL'}")

    # 3. 顶盘: Front Plane 矩形, Blind 5mm, merge=False
    with log_step("3/4 顶盘: Front Plane 矩形 Blind 5mm"):
        with Sketch(model, "Front Plane") as sk:
            sk.line(-0.040, -0.025, 0,  0.040, -0.025, 0)
            sk.line(0.040, -0.025, 0,   0.040,  0.025, 0)
            sk.line(0.040,  0.025, 0,  -0.040,  0.025, 0)
            sk.line(-0.040,  0.025, 0,  -0.040, -0.025, 0)
        ok = extrude(model, depth=0.005, merge=False)
        print(f"  顶盘: {'OK' if ok else 'FAIL'}")

    # 4. 小圆柱: Right Plane 圆, MidPlane 10mm
    with log_step("4/4 小圆柱: Right Plane 圆 MidPlane 10mm"):
        with Sketch(model, "Right Plane") as sk:
            sk.circle_by_radius(0, 0, 0.020, 0.008)
        ok = extrude_midplane(model, depth=0.010, merge=False)
        print(f"  小圆柱: {'OK' if ok else 'FAIL'}")

    model.ViewZoomToFit()

    # 实体数量验证
    body_count = get_body_count(model)
    print(f"\n实体数量: {body_count} (预期 >= 4)")

    # 特征列表
    features = get_feature_names(model)
    print(f"特征列表 ({len(features)}个): {features}")

    # 保存
    with log_step("保存 SLDPRT"):
        save_dir = r"D:\克劳德\自动化solidwork\output"
        os.makedirs(save_dir, exist_ok=True)
        save_path = os.path.join(save_dir, "test_modeling.SLDPRT")
        result = model.SaveAs(save_path)
        print(f"  保存: {'OK' if result else 'FAIL'} ({save_path})")

    # 汇总
    print(f"\n{'='*50}")
    print(f"结果: 实体={body_count}, 特征={len(features)}")
    if body_count >= 4:
        print("建模测试: 全部通过")
    else:
        print(f"建模测试: 部分通过（实体数={body_count}, 预期>=4）")

except Exception as e:
    print(f"\n错误: {e}")
    import traceback
    traceback.print_exc()

finally:
    disconnect(sw_app)
    print("已断开连接")
