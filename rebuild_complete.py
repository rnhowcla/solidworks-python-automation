"""3.SLDPRT 完整复刻 — 含倒角圆角槽 + IFeatureManager早期绑定"""
import pythoncom, win32com.client, os
from win32com.client import gencache
from sw_constants import *
from sw_part import Sketch, extrude
from sw_utils import clear_selection, nothing

OUTPUT = r"d:\克劳德\自动化solidwork\output\3_复刻.SLDPRT"
TPL = r"C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2022\templates\gb_part.prtdot"
YO = -8.125

def sk_circle(model, cx, cy, r):
    with Sketch(model, "Front Plane") as sk:
        sk.circle_by_radius(cx/1000, (cy+YO)/1000, 0, r/1000)

def sk_rect(model):
    with Sketch(model, "Front Plane") as sk:
        sk.rectangle(-29.389/1000, -34.25/1000, 0, 29.389/1000, 18.0/1000, 0)

def sk_trapezoid(model):
    with Sketch(model, "Front Plane") as sk:
        sk.line(-29.389/1000, (-16.551+YO)/1000, 0, 29.389/1000, (-16.551+YO)/1000, 0)
        sk.line(29.389/1000, (-16.551+YO)/1000, 0, 14.250/1000, (14.652+YO)/1000, 0)
        sk.line(14.250/1000, (14.652+YO)/1000, 0, -14.250/1000, (14.652+YO)/1000, 0)
        sk.line(-14.250/1000, (14.652+YO)/1000, 0, -29.389/1000, (-16.551+YO)/1000, 0)

def extrude_off(model, depth, offset):
    fc = model.GetFeatureCount
    model.FeatureManager.FeatureExtrusion2(
        True, False, 0, swEndCondBlind, 0, depth, 0,
        False, False, False, False, 0, 0,
        False, False, False, False, True, False, True,
        swStartOffset, offset, False,
    )
    return model.GetFeatureCount > fc

def cut_off(model, depth, offset):
    feat = model.FeatureManager.FeatureCut4(
        True, False, True, swEndCondBlind, 0, depth, 0,
        0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
        0, 1, 0, 1, 0, swStartOffset, offset, False, 0,
    )
    return feat is not None

def main():
    pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
    tlb = gencache.EnsureModule('{83A33D31-27C5-11CE-BFD4-00400513BB57}', 0, 30, 0)
    IFMgrCls = tlb.CLSIDToClassMap['{6B39655E-381B-4BD0-89F5-640D48593F15}']

    sw = win32com.client.Dispatch("SldWorks.Application")
    sw.Visible = True
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    model = sw.NewDocument(TPL, 0, 0, 0)
    if not model: return

    i_fm = IFMgrCls(model.FeatureManager._oleobj_)
    ok = 0; fail = 0
    def do(name, fn):
        nonlocal ok, fail
        try:
            if fn(): ok += 1; print(f"  OK: {name}")
            else: fail += 1; print(f"  FAIL: {name}")
        except Exception as e:
            fail += 1; print(f"  FAIL: {name} — {e}")

    # === 1-11: 核心特征 ===
    print("1. 基体"); do("基体", lambda: (sk_rect(model) or True) and extrude(model, 12/1000))
    print("2. D11"); do("凸2", lambda: (sk_circle(model, 3.434, 1.608, 5.5) or True) and extrude_off(model, 10.5/1000, 12/1000))
    print("3. D14.7"); do("凸3", lambda: (sk_circle(model, 6.243, 2.924, 7.35) or True) and extrude_off(model, 12.64/1000, 22.5/1000))
    print("4. D25"); do("凸5", lambda: (sk_circle(model, 4.995, 2.339, 12.5) or True) and extrude_off(model, 7.11/1000, 35.14/1000))
    print("5. 切D14"); do("切1", lambda: (sk_circle(model, 4.589, 2.149, 7.0) or True) and cut_off(model, 42.25/1000, 35.14/1000))
    print("6. 切D20"); do("切2", lambda: (sk_circle(model, 4.370, 2.047, 10.0) or True) and cut_off(model, 43.5/1000, 35.14/1000))
    print("7. 梯形"); do("梯形", lambda: (sk_trapezoid(model) or True) and extrude_off(model, 1.25/1000, 42.25/1000))
    print("8. D24"); do("凸7", lambda: (sk_circle(model, 7.804, 3.655, 12.0) or True) and extrude_off(model, 41.5/1000, 43.5/1000))
    print("9. D14"); do("凸8", lambda: (sk_circle(model, -2.508, -16.492, 7.0) or True) and extrude_off(model, 2/1000, 85/1000))
    print("10. D16"); do("凸9", lambda: (sk_circle(model, -5.630, -17.953, 8.0) or True) and extrude_off(model, 25/1000, 87/1000))
    print("11. D16"); do("凸10", lambda: (sk_circle(model, -5.005, -17.661, 8.0) or True) and extrude_off(model, 25/1000, 87/1000))

    # === 12. 倒角 (IFeatureManager.InsertFeatureChamfer) ===
    print("12. 倒角")
    try:
        clear_selection(model)
        if model.Extension.SelectByID2("", "EDGE", 0.01425, (14.652+YO)/1000, 0.0435, False, 1, nothing(), 0):
            r = i_fm.InsertFeatureChamfer(0, 1, 1/1000, 0, 1/1000, 0, 0, 0, 0)
            if r: ok += 1; print(f"  OK: 倒角")
            else: fail += 1; print(f"  FAIL: 倒角")
        else: fail += 1; print(f"  FAIL: 选边失败")
    except Exception as e: fail += 1; print(f"  FAIL: 倒角 — {e}")

    # === 13. 圆角 ===
    print("13. 圆角")
    try:
        clear_selection(model)
        if model.Extension.SelectByID2("", "EDGE", 0.01425, (14.652+YO)/1000, 0.0435, False, 1, nothing(), 0):
            r = i_fm.FeatureFillet(2|1|64|128, 0.5/1000, 0, 0, 0, 0, 0)
            if r: ok += 1; print(f"  OK: 圆角")
            else: fail += 1; print(f"  FAIL: 圆角")
        else: fail += 1; print(f"  FAIL: 选边失败")
    except Exception as e: fail += 1; print(f"  FAIL: 圆角 — {e}")

    # === 14. 槽切除 (在Z=85平面创建偏移基准面) ===
    print("14. 槽切除(在Z=85平面)")
    try:
        clear_selection(model)
        # 选择平面
        model.Extension.SelectByID2("上视基准面", "PLANE", 0, 0, 0, False, 0, nothing(), 0)
        # 创建偏移平面
        ref_plane = i_fm.InsertRefPlane(8, 85/1000, 0, 0, 0, 0)
        if ref_plane:
            print(f"  参考平面创建成功")
            clear_selection(model)
            # 在参考平面上画槽
            ref_plane.Select2(False, 0)
            sk_mgr = model.SketchManager
            sk_mgr.InsertSketch(True)
            # 槽的中心应该对应到Y=-29.5~-38.5在全局坐标的位置
            # 在Z=85平面，这些Y坐标是在该平面的局部坐标系中
            sk_mgr.CreateRectangle(-2.5/1000, -(38.5+YO)/1000, 0, 2.5/1000, -(29.5+YO)/1000, 0)
            sk_mgr.InsertSketch(True)
            clear_selection(model)

            # 切除-反向切除（朝-Z方向）
            r = model.FeatureManager.FeatureCut4(
                True, False, False,  # Sd, Flip, Dir=False(反向)
                swEndCondThroughAll, 0, 0, 0,
                0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                0, 1, 0, 1, 0, swStartSketchPlane, 0, False, 0,
            )
            if r: ok += 1; print(f"  OK: 槽")
            else: fail += 1; print(f"  FAIL: 槽")
        else:
            fail += 1; print(f"  FAIL: 参考平面失败")
    except Exception as e:
        fail += 1; print(f"  FAIL: 槽 — {e}")

    # 验收
    print(f"\n{'='*50}")
    print(f"特征: {ok}成功 / {fail}失败")
    model.ViewZoomToFit2()
    box = model.GetPartBox(False)
    print(f"包围盒: {box[3]-box[0]:.2f} × {box[4]-box[1]:.2f} × {box[5]-box[2]:.2f} mm")
    print(f"目标:   58.78 × 52.25 × 112.00 mm")
    model.SaveAs3(OUTPUT, 0, 0)
    print(f"保存: {OUTPUT}")
    input("Enter结束...")
    pythoncom.CoUninitialize()

if __name__ == "__main__":
    main()
