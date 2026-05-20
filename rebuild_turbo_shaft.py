"""涡轮轴 — D25内台阶(Z=26→38) + 圆周阵列3个M6"""
import sys, os, math, pythoncom, win32com.client
sys.path.insert(0, r"d:\克劳德\自动化solidwork")
sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)
from sw_utils import nothing, select_by_id, select_plane, clear_selection
from sw_constants import swEndCondBlind, swEndCondThroughAll, swStartOffset, swDocPART
from sw_part import Sketch

VAR = win32com.client.VARIANT
OUT = r"d:\克劳德\自动化solidwork\output"
os.makedirs(OUT, exist_ok=True)

pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
sw_app = win32com.client.Dispatch("SldWorks.Application")
sw_app.Visible = True
tpl = r"C:\ProgramData\SolidWorks\SOLIDWORKS 2022\templates\gb_part.prtdot"
sw_app.NewDocument(tpl, 0, 0, 0)
model = sw_app.ActiveDoc

def boss(r, d, z0=0):
    with Sketch(model, "Front Plane") as sk: sk.circle_by_radius(0,0,0,r)
    model.FeatureManager.FeatureExtrusion2(True,False,False,0,0,d,0,False,False,False,False,0,0,False,False,False,False,True,False,True,3 if z0>0 else 0,z0,False)

# 6段阶梯轴
for r,d,z0 in [(0.015,0.023,0),(0.0175,0.001,0.023),(0.024,0.008,0.024),(0.019,0.008,0.032),(0.0175,0.001,0.040),(0.015,0.023,0.041)]: boss(r,d,z0)

# D18通孔
with Sketch(model,"Front Plane") as sk: sk.circle_by_radius(0,0,0,0.009)
model.FeatureManager.FeatureCut4(True,False,True,1,0,0.140,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,1,0,0,0.0,0,0)

# D25盲孔 (Z=26→Z=38): 偏移基准面
clear_selection(model)
select_plane(model, "前视基准面")
pf = model.FeatureManager.InsertRefPlane(8, 0.026, 0, 0, 0, 0)
clear_selection(model)
pf.Select2(False, 0)
model.SketchManager.InsertSketch(True)
clear_selection(model)
model.SketchManager.CreateCircleByRadius(0, 0, 0, 0.0125)
clear_selection(model)
model.SketchManager.InsertSketch(True)
model.FeatureManager.FeatureCut4(True,False,True,0,0,0.012,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,1,0,0,0.0,0,0)

# 键槽
with Sketch(model,"Front Plane") as sk: sk.rectangle(-0.003,-0.01180,0,0.003,-0.00779,0)
model.FeatureManager.FeatureCut4(True,False,True,1,0,0.138,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,1,0,0,0.0,0,0)

# 圆角 D48下端
clear_selection(model)
select_by_id(model, "", "EDGE", 0.024, 0, 0.024, append=False, mark=1)
model.FeatureManager.FeatureFillet(2|1|64|128, 0.001, 0, 0, 0, 0, 0)

# M6螺纹孔: 原模型CreateFeature
doc_title = model.GetTitle
err = VAR(pythoncom.VT_BYREF|pythoncom.VT_I4, -1)
mo = sw_app.OpenDoc6(r"E:\ppec文件夹\成图\练习\国5\三维\14.SLDPRT", swDocPART, 0, "", err, VAR(pythoncom.VT_BYREF|pythoncom.VT_I4, -1))
fd = mo.FeatureByName("M6 螺纹孔1").GetDefinition
if fd:
    sw_app.ActivateDoc(doc_title); model = sw_app.ActiveDoc
    clear_selection(model)
    select_by_id(model, "", "FACE", 0.001, 0.023, 0.028, append=False, mark=0)
    model.FeatureManager.CreateFeature(fd)
sw_app.CloseDoc(mo.GetTitle)
sw_app.ActivateDoc(doc_title); model = sw_app.ActiveDoc

# 圆周阵列: 3个等间距 (D30底边作轴)
clear_selection(model)
select_by_id(model, "", "EDGE", 0.015, 0, 0, append=False, mark=1)
select_by_id(model, "M6 螺纹孔1", "BODYFEATURE", append=True, mark=4)
pat = model.FeatureManager.FeatureCircularPattern2(3, 2*math.pi/3, False, "NULL", False)
print(f"阵列: {pat.Name if pat else 'SUCCESS'}")

# 验证
b = model.GetBodies2(0, False)
if b:
    box = b[0].GetBodyBox()
    print(f"包围盒: X[{box[0]*1000:.4f},{box[3]*1000:.4f}] Z[{box[2]*1000:.4f},{box[5]*1000:.4f}]")
    v = model.Extension.CreateMassProperty.Volume * 1e9
    print(f"体积: {v:.2f} (参考:37680.43) 误差: {(v-37680.43)/37680.43*100:.2f}%")

model.Extension.SaveAs(os.path.join(OUT, "涡轮轴_复刻.SLDPRT"), 0, 1, nothing(), err, VAR(pythoncom.VT_BYREF|pythoncom.VT_I4, -1))
print("完成!")
