"""3.SLDPRT 复刻 — 最终版（11个核心特征，包围盒匹配）"""
import pythoncom, win32com.client, os
from sw_constants import *
from sw_part import Sketch, extrude

SRC = r"E:\ppec文件夹\成图\练习\国17\3.SLDPRT"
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
        True, False, 0, swEndCondBlind, 0,
        depth, 0,
        False, False, False, False, 0, 0,
        False, False, False, False,
        True, False, True,
        swStartOffset, offset, False,
    )
    return model.GetFeatureCount > fc

def cut_off(model, depth, offset):
    feat = model.FeatureManager.FeatureCut4(
        True, False, True, swEndCondBlind, 0,
        depth, 0,
        0, 0, 0, 0, 0, 0,
        0, 0, 0, 0, 0,
        0, 1, 0, 1, 0,
        swStartOffset, offset, False, 0,
    )
    return feat is not None

def main():
    pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
    sw = win32com.client.Dispatch("SldWorks.Application")
    sw.Visible = True
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    model = sw.NewDocument(TPL, 0, 0, 0)
    if not model:
        return

    def ok(name, fn):
        try:
            r = fn()
            print(f"  {'OK' if r else 'FAIL'}: {name}")
            return r
        except Exception as e:
            print(f"  FAIL: {name} — {e}")
            return False

    print("1. 基体块 58.78×52.25×12"); ok("基体", lambda: (sk_rect(model) or True) and extrude(model, 12/1000))
    print("2. D11 R5.5 Z12→22.5");   ok("凸台2", lambda: (sk_circle(model, 3.434, 1.608, 5.5) or True) and extrude_off(model, 10.5/1000, 12/1000))
    print("3. D14.7 Z22.5→35.14");   ok("凸台3", lambda: (sk_circle(model, 6.243, 2.924, 7.35) or True) and extrude_off(model, 12.64/1000, 22.5/1000))
    print("4. D25 Z35.14→42.25");    ok("凸台5", lambda: (sk_circle(model, 4.995, 2.339, 12.5) or True) and extrude_off(model, 7.11/1000, 35.14/1000))
    print("5. D14 切除");             ok("切1", lambda: (sk_circle(model, 4.589, 2.149, 7.0) or True) and cut_off(model, 42.25/1000, 35.14/1000))
    print("6. D20 切除");             ok("切2", lambda: (sk_circle(model, 4.370, 2.047, 10.0) or True) and cut_off(model, 43.5/1000, 35.14/1000))
    print("7. 梯形 Z42.25→43.5");     ok("梯形", lambda: (sk_trapezoid(model) or True) and extrude_off(model, 1.25/1000, 42.25/1000))
    print("8. D24 Z43.5→85");        ok("凸台7", lambda: (sk_circle(model, 7.804, 3.655, 12.0) or True) and extrude_off(model, 41.5/1000, 43.5/1000))
    print("9. D14 Z85→87");          ok("凸台8", lambda: (sk_circle(model, -2.508, -16.492, 7.0) or True) and extrude_off(model, 2/1000, 85/1000))
    print("10. D16 Z87→112");        ok("凸台9", lambda: (sk_circle(model, -5.630, -17.953, 8.0) or True) and extrude_off(model, 25/1000, 87/1000))
    print("11. D16 Z87→112");        ok("凸台10", lambda: (sk_circle(model, -5.005, -17.661, 8.0) or True) and extrude_off(model, 25/1000, 87/1000))

    model.ViewZoomToFit2()
    box = model.GetPartBox(False)
    print(f"\n包围盒: {box[3]-box[0]:.2f} × {box[4]-box[1]:.2f} × {box[5]-box[2]:.2f} mm")
    print(f"目标:   58.78 × 52.25 × 112.00 mm")
    model.SaveAs3(OUTPUT, 0, 0)
    print(f"保存: {OUTPUT}")
    input("Enter结束...")
    pythoncom.CoUninitialize()

if __name__ == "__main__":
    main()
