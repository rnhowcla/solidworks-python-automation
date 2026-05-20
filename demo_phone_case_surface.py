"""手机壳曲面建模 v2 - 先直角矩形验证全流程，再改圆角"""
import pythoncom, win32com.client, sys, math
sys.path.insert(0, r"D:\克劳德\自动化solidwork")
from sw_utils import connect, disconnect, select_by_id, select_plane, clear_selection, nothing
from sw_constants import *
from sw_part import Sketch, fillet

pythoncom.CoInitialize()
sw = connect(True, True)
TPL = r"C:\ProgramData\SolidWorks\SolidWorks 2022\templates\gb_part.prtdot"
model = sw.NewDocument(TPL, swDocPART, 0, 0)

fm = model.FeatureManager
sm = model.SketchManager
ext = model.Extension

W, H, T = 0.074, 0.148, 0.008
WALL = 0.002
hw, hh = W/2, H/2

def feat_names():
    """列出所有特征名"""
    names = []
    feat = model.FirstFeature
    while feat:
        names.append(feat.Name)
        feat = feat.GetNextFeature
    return names

def get_last_feat(kw):
    names = feat_names()
    for n in reversed(names):
        if kw in (n or ''):
            return n
    return None

# ====== Step 1: 草图(直角矩形) ======
print("Step 1: 草图...")
select_plane(model, "Front Plane")
sm.InsertSketch(True)
# 直角矩形 - 用4条线段保证闭合
sm.CreateLine(-hw, -hh, 0, hw, -hh, 0)
sm.CreateLine(hw, -hh, 0, hw, hh, 0)
sm.CreateLine(hw, hh, 0, -hw, hh, 0)
sm.CreateLine(-hw, hh, 0, -hw, -hh, 0)
clear_selection(model)
sm.InsertSketch(True)
print(f"  特征数: {model.GetFeatureCount}, 草图: {get_last_feat('草图')}")

# ====== Step 2: FeatureExtruRefSurface3 挤出外壁 ======
print("Step 2: 挤出外壁曲面...")
sk1 = get_last_feat("草图")
select_by_id(model, sk1, "SKETCH", mark=4)
fc0 = model.GetFeatureCount

fm.FeatureExtruRefSurface3(
    True, False, 0, 0.0, 0, 0, T, 0.0,
    False, False, False, False, 0.0, 0.0,
    False, False, False, False,
    False, False, False, False,  # no caps
)
fc1 = model.GetFeatureCount
bodies = model.GetBodies2(1, False)
n_b = len(bodies) if bodies else 0
print(f"  特征: {fc0}->{fc1}, 曲面体: {n_b}")
if bodies:
    for b in bodies:
        print(f"    {b.Name}")

# ====== Step 3: 创建背面平面曲面 ======
print("Step 3: 背面平面曲面...")
select_plane(model, "Front Plane")
fm.InsertRefPlane(8, T, 0, 0, 0, 0)
clear_selection(model)

# Find new plane
plane_name = None
for n in feat_names():
    if '基准面' in (n or '') and n not in ('前视基准面', '上视基准面', '右视基准面'):
        plane_name = n
print(f"  参考面: {plane_name}")

if plane_name:
    select_by_id(model, plane_name, "PLANE")
    sm.InsertSketch(True)
    sm.CreateLine(-hw, -hh, 0, hw, -hh, 0)
    sm.CreateLine(hw, -hh, 0, hw, hh, 0)
    sm.CreateLine(hw, hh, 0, -hw, hh, 0)
    sm.CreateLine(-hw, hh, 0, -hw, -hh, 0)
    clear_selection(model)
    sm.InsertSketch(True)

    back_sk = get_last_feat("草图")
    print(f"  背面草图: {back_sk}")

    select_by_id(model, back_sk, "SKETCH")
    fc0 = model.GetFeatureCount
    r = model.InsertPlanarRefSurface
    print(f"  InsertPlanarRefSurface: {r}, 特征: {fc0}->{model.GetFeatureCount}")

# ====== Step 4: 缝合曲面 ======
print("Step 4: 缝合...")
clear_selection(model)
bodies = model.GetBodies2(1, False)
if bodies:
    print(f"  曲面体数: {len(bodies)}")
    for i, b in enumerate(bodies):
        ext.SelectByID2(b.Name, "SURFACEBODY", 0, 0, 0, i > 0, 1, nothing(), 0)

    fc0 = model.GetFeatureCount
    try:
        result = fm.InsertSewRefSurface(False, True, True, 0.000001, 0.000001)
        print(f"  缝合结果: {result}, 特征: {fc0}->{model.GetFeatureCount}")
    except Exception as e:
        print(f"  缝合错误: {str(e)[:100]}")
else:
    print("  无曲面体可缝合!")

# ====== Step 5: 加厚 ======
print("Step 5: 加厚...")
clear_selection(model)
bodies = model.GetBodies2(1, False)  # still surface after knit
if not bodies:
    # Maybe knit created a solid? Check both
    bodies = model.GetBodies2(0, False)

if bodies:
    print(f"  要加厚的体: {[b.Name for b in bodies]}")
    ext.SelectByID2(bodies[0].Name, "SURFACEBODY", 0, 0, 0, False, 1, nothing(), 0)

    fc0 = model.GetFeatureCount
    for d in [1, 0, 2]:
        try:
            r = fm.FeatureBossThicken(WALL, d, 0, False, True, False, True)
            if model.GetFeatureCount > fc0:
                print(f"  FeatureBossThicken OK direction={d}")
                break
        except Exception as e:
            print(f"  direction={d}: {str(e)[:80]}")
            continue
    else:
        print("  FeatureBossThicken 所有方向失败!")

solids = model.GetBodies2(0, False)
n_s = len(solids) if solids else 0
print(f"  实体数: {n_s}")

# ====== Step 6-8: 打孔 ======
def cut_now():
    """立即用当前草图做 FeatureCut4 贯穿切除"""
    fc0 = model.GetFeatureCount
    fm.FeatureCut4(
        True, False, True, swEndCondThroughAll, 0, 0, 0,
        0,0,0,0,0,0, 0,0,0,0, 0, 0,1, 0,1,0, 0,0.0,0, 0,
    )
    return model.GetFeatureCount > fc0

if n_s > 0:
    # --- 摄像头孔（背面）---
    print("Step 6: 摄像头孔...")
    cam_x, cam_y, cam_r = -0.018, 0.05, 0.006
    ext.SelectByID2("", "FACE", 0, 0, T, False, 0, nothing(), 0)
    sm.InsertSketch(True)
    sm.CreateCircleByRadius(cam_x, cam_y, 0, cam_r)
    sm.InsertSketch(True)  # 退出草图，不clear_selection
    ok = cut_now()
    print(f"  摄像头孔: {'✅' if ok else '❌'}")

    # --- 音量键槽（右侧面上部）---
    print("Step 7: 侧键槽...")
    vl, vw = 0.015, 0.003

    ext.SelectByID2("", "FACE", hw, 0.04, T/2, False, 0, nothing(), 0)
    sm.InsertSketch(True)
    sm.CreateLine(-vl/2, -vw/2, 0, vl/2, -vw/2, 0)
    sm.CreateLine(vl/2, -vw/2, 0, vl/2, vw/2, 0)
    sm.CreateLine(vl/2, vw/2, 0, -vl/2, vw/2, 0)
    sm.CreateLine(-vl/2, vw/2, 0, -vl/2, -vw/2, 0)
    sm.InsertSketch(True)
    ok = cut_now()
    print(f"  音量键槽: {'✅' if ok else '❌'}")

    # --- 电源键槽（右侧面下部）---
    ext.SelectByID2("", "FACE", hw, -0.02, T/2, False, 0, nothing(), 0)
    sm.InsertSketch(True)
    sm.CreateLine(-vl/2, -vw/2, 0, vl/2, -vw/2, 0)
    sm.CreateLine(vl/2, -vw/2, 0, vl/2, vw/2, 0)
    sm.CreateLine(vl/2, vw/2, 0, -vl/2, vw/2, 0)
    sm.CreateLine(-vl/2, vw/2, 0, -vl/2, -vw/2, 0)
    sm.InsertSketch(True)
    ok = cut_now()
    print(f"  电源键槽: {'✅' if ok else '❌'}")

    # --- 底部USB口 ---
    print("Step 8: USB口...")
    usb_w, usb_h = 0.008, 0.003
    ext.SelectByID2("", "FACE", 0, -hh, T/2, False, 0, nothing(), 0)
    sm.InsertSketch(True)
    sm.CreateLine(-usb_w/2, -usb_h/2, 0, usb_w/2, -usb_h/2, 0)
    sm.CreateLine(usb_w/2, -usb_h/2, 0, usb_w/2, usb_h/2, 0)
    sm.CreateLine(usb_w/2, usb_h/2, 0, -usb_w/2, usb_h/2, 0)
    sm.CreateLine(-usb_w/2, usb_h/2, 0, -usb_w/2, -usb_h/2, 0)
    sm.InsertSketch(True)
    ok = cut_now()
    print(f"  USB口: {'✅' if ok else '❌'}")

    # --- Step 9: 倒角 ---
    print("Step 9: 倒角...")
    corners = [(hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0), (-hw, -hh, 0)]
    clear_selection(model)
    for i, (x, y, z) in enumerate(corners):
        ext.SelectByID2("", "EDGE", x, y, z, i > 0, 1, nothing(), 0)
    options = 3 | 64 | 128
    r = fm.FeatureFillet(options, 0.002, 0, 0, 0, 0, 0)
    print(f"  棱边倒角: {'✅' if r else '❌'}")

print(f"\n=== 完成 ===")
print(f"实体: {len(model.GetBodies2(0, False)) if model.GetBodies2(0, False) else 0}")
print(f"曲面: {len(model.GetBodies2(1, False)) if model.GetBodies2(1, False) else 0}")
model.ViewZoomToFit()
print("检查SW界面。")
