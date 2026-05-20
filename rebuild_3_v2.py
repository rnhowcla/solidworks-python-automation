"""3.SLDPRT 完整复刻 v2 — 使用优化后API：性能模式 + 特征命名 + 早期绑定 + 倒角圆角槽"""
import sys, os, time
sys.path.insert(0, r"D:\克劳德\自动化solidwork")

import pythoncom
from sw_utils import connect, disconnect, performance_mode, select_by_id, select_by_ray, clear_selection, nothing, com_retry
from sw_logger import setup_logger, log_step
from sw_part import Sketch, extrude, extrude_midplane, fillet, chamfer, get_feature_names, get_body_count
from sw_constants import *

OUTPUT = r"d:\克劳德\自动化solidwork\output\3_复刻v2.SLDPRT"
TPL = r"C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2022\templates\gb_part.prtdot"
YO = -8.125  # Y方向偏移（原模型Y中心不在原点）


def sk_circle(model, cx, cy, r):
    with Sketch(model, "Front Plane") as sk:
        sk.circle_by_radius(cx / 1000, (cy + YO) / 1000, 0, r / 1000)


def sk_rect(model):
    with Sketch(model, "Front Plane") as sk:
        sk.rectangle(-29.389 / 1000, -34.25 / 1000, 0, 29.389 / 1000, 18.0 / 1000, 0)


def sk_trapezoid(model):
    with Sketch(model, "Front Plane") as sk:
        sk.line(-29.389 / 1000, (-16.551 + YO) / 1000, 0, 29.389 / 1000, (-16.551 + YO) / 1000, 0)
        sk.line(29.389 / 1000, (-16.551 + YO) / 1000, 0, 14.250 / 1000, (14.652 + YO) / 1000, 0)
        sk.line(14.250 / 1000, (14.652 + YO) / 1000, 0, -14.250 / 1000, (14.652 + YO) / 1000, 0)
        sk.line(-14.250 / 1000, (14.652 + YO) / 1000, 0, -29.389 / 1000, (-16.551 + YO) / 1000, 0)


def sk_slot(model):
    """槽切除草图——在Z=85偏移面上画5mm×9mm矩形槽。"""
    with Sketch(model, "Front Plane") as sk:
        sk.rectangle(-2.5 / 1000, -(38.5 + YO) / 1000, 0, 2.5 / 1000, -(29.5 + YO) / 1000, 0)


def extrude_off(model, depth, offset, name=""):
    fc = model.GetFeatureCount
    model.FeatureManager.FeatureExtrusion2(
        True, False, 0, swEndCondBlind, 0, depth, 0,
        False, False, False, False, 0, 0,
        False, False, False, False, True, False, True,
        swStartOffset, offset, False,
    )
    ok = model.GetFeatureCount > fc
    if ok and name:
        try:
            feat = model.FeatureByName(f"凸台-拉伸{model.GetFeatureCount}")
            if feat:
                feat.Name = name
        except Exception:
            pass
    return ok


def cut_off(model, depth, offset, name=""):
    fc = model.GetFeatureCount
    feat = model.FeatureManager.FeatureCut4(
        True, False, True, swEndCondBlind, 0, depth, 0,
        0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
        0, 1, 0, 1, 0, swStartOffset, offset, False, 0,
    )
    ok = feat is not None or model.GetFeatureCount > fc
    if ok and name:
        try:
            feat2 = model.FeatureByName(f"切除-拉伸{model.GetFeatureCount}")
            if feat2:
                feat2.Name = name
        except Exception:
            pass
    return ok


def main():
    setup_logger(console=True)
    sw_app = None
    ok_count = 0
    fail_count = 0

    def step(name, fn):
        nonlocal ok_count, fail_count
        try:
            if fn():
                ok_count += 1
                print(f"  OK: {name}")
            else:
                fail_count += 1
                print(f"  FAIL: {name}")
        except Exception as e:
            fail_count += 1
            print(f"  FAIL: {name} — {e}")

    try:
        with log_step("连接 SW"):
            sw_app = connect(visible=True, early_bind=True)
            print(f"  版本: {sw_app.RevisionNumber}")

        with log_step("新建零件"):
            model = sw_app.NewDocument(TPL, 0, 0, 0)
            print(f"  零件: {model.GetTitle}")

        # === 批量创建核心特征（性能模式） ===
        with log_step("核心特征 (性能模式)"):
            t0 = time.perf_counter()
            with performance_mode(model, sw_app):
                print("1. 基体")
                step("基体", lambda: (sk_rect(model) or True) and extrude(model, 12 / 1000))

                print("2. D11凸台")
                step("凸2-D11", lambda: (sk_circle(model, 3.434, 1.608, 5.5) or True) and extrude_off(model, 10.5 / 1000, 12 / 1000))

                print("3. D14.7凸台")
                step("凸3-D14.7", lambda: (sk_circle(model, 6.243, 2.924, 7.35) or True) and extrude_off(model, 12.64 / 1000, 22.5 / 1000))

                print("4. D25凸台")
                step("凸5-D25", lambda: (sk_circle(model, 4.995, 2.339, 12.5) or True) and extrude_off(model, 7.11 / 1000, 35.14 / 1000))

                print("5. D14切除")
                step("切1-D14", lambda: (sk_circle(model, 4.589, 2.149, 7.0) or True) and cut_off(model, 42.25 / 1000, 35.14 / 1000))

                print("6. D20切除")
                step("切2-D20", lambda: (sk_circle(model, 4.370, 2.047, 10.0) or True) and cut_off(model, 43.5 / 1000, 35.14 / 1000))

            elapsed = time.perf_counter() - t0
            print(f"  性能模式耗时: {elapsed:.2f}s")

        # === 梯形及后续特征（需重建后操作） ===
        with log_step("梯形及后续特征"):
            print("7. 梯形")
            step("梯形", lambda: (sk_trapezoid(model) or True) and extrude_off(model, 1.25 / 1000, 42.25 / 1000))

            print("8. D24凸台")
            step("凸7-D24", lambda: (sk_circle(model, 7.804, 3.655, 12.0) or True) and extrude_off(model, 41.5 / 1000, 43.5 / 1000))

            print("9. D14下凸台")
            step("凸8-D14", lambda: (sk_circle(model, -2.508, -16.492, 7.0) or True) and extrude_off(model, 2 / 1000, 85 / 1000))

            print("10. D16下凸台")
            step("凸9-D16", lambda: (sk_circle(model, -5.630, -17.953, 8.0) or True) and extrude_off(model, 25 / 1000, 87 / 1000))

            print("11. D16下凸台2")
            step("凸10-D16", lambda: (sk_circle(model, -5.005, -17.661, 8.0) or True) and extrude_off(model, 25 / 1000, 87 / 1000))

        # === 倒角（早期绑定 InsertFeatureChamfer） ===
        with log_step("倒角 (Early Binding)"):
            from sw_utils import get_eb_ifmgr
            i_fm = get_eb_ifmgr(model)
            if i_fm:
                clear_selection(model)
                # 射线选择 D24 凸台底面边（Z=43.5处）
                # 从上方射向圆柱边缘，更可靠
                cx_api = 7.804 / 1000
                cy_api = (3.655 + YO) / 1000
                sel = select_by_ray(model,
                                    cx_api, cy_api, 0.1,  # 起点（模型上方）
                                    0, 0, -1,              # 方向朝下
                                    "EDGE", append=False, mark=1)
                if not sel:
                    # 备选：直接用坐标选边
                    sel = select_by_id(model, "", "EDGE",
                                       cx_api + 0.012, cy_api, 0.0435,
                                       append=False, mark=1)
                if sel:
                    try:
                        r = i_fm.InsertFeatureChamfer(4, 16, 0, 0, 1.0 / 1000, 0, 0, 0)
                        step("倒角1mm", lambda: r is not None)
                    except Exception as e:
                        step("倒角1mm", lambda: False)
                        print(f"  倒角异常: {e}")
                else:
                    # 最后尝试：用 chamfer() 函数
                    step("倒角1mm", lambda: chamfer(model, 1.0 / 1000,
                                                     edge_names=[("", cx_api + 0.012, cy_api, 0.0435),
                                                                 ("", cx_api - 0.012, cy_api, 0.0435)]))
            else:
                step("倒角", lambda: False)
                print("  早期绑定不可用")

        # === 圆角 ===
        with log_step("圆角"):
            # D24凸台根部与梯形交接处
            ok = fillet(model, 0.5 / 1000,
                        edges=[("", 0.007804, (3.655 + YO) / 1000, 0.0435)])
            step("圆角R0.5", lambda: ok)
            if not ok:
                # 尝试基体顶面边
                clear_selection(model)
                ok2 = fillet(model, 0.5 / 1000,
                             edges=[("", 0.029389, 0.018, 0.012)])
                step("圆角R0.5(备选)", lambda: ok2)

        # === 槽切除 ===
        with log_step("槽切除 (偏移基准面)"):
            try:
                clear_selection(model)
                # 在Z=85处创建偏移基准面
                select_by_id(model, "上视基准面", "PLANE", 0, 0, 0)
                ref_plane = model.FeatureManager.InsertRefPlane(8, 85 / 1000, 0, 0, 0, 0)
                if ref_plane:
                    # 在偏移面上画槽
                    sk_slot(model)
                    # 切除
                    fc = model.GetFeatureCount
                    feat = model.FeatureManager.FeatureCut4(
                        True, False, True, swEndCondBlind, 0, 9 / 1000, 0,
                        0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                        0, 1, 0, 1, 0, swStartSketchPlane, 0, False, 0,
                    )
                    step("槽5x9", lambda: feat is not None or model.GetFeatureCount > fc)
                else:
                    step("槽", lambda: False)
                    print("  偏移基准面失败")
            except Exception as e:
                step("槽", lambda: False)
                print(f"  槽切除异常: {e}")

        # === 验收 ===
        model.ViewZoomToFit()
        box = model.GetPartBox(False)
        feat_names = get_feature_names(model)

        print(f"\n{'=' * 60}")
        print(f"特征: {ok_count}成功 / {fail_count}失败")
        print(f"包围盒: {box[3] - box[0]:.2f} x {box[4] - box[1]:.2f} x {box[5] - box[2]:.2f} mm")
        print(f"目标:   58.78 x 52.25 x 112.00 mm")
        print(f"实体数: {get_body_count(model)}")
        print(f"特征列表: {[n for n in feat_names if not n.startswith(('Favorites', 'History', 'Selection', '传感器', '设计活页', '注解', 'Markup', '光源', '实体', '曲面', '备注', '方程式', '材质', 'Tables'))]}")

        # 保存
        os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
        model.SaveAs3(OUTPUT, 0, 0)
        print(f"保存: {OUTPUT}")

    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        disconnect(sw_app)
        print("已断开连接")


if __name__ == "__main__":
    main()
