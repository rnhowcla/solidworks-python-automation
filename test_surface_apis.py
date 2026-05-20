"""曲面API测试 - 每个测试独立模型"""
import pythoncom, win32com.client, sys
sys.path.insert(0, r"D:\克劳德\自动化solidwork")
from sw_utils import connect, disconnect, select_by_id, select_plane, clear_selection, nothing
from sw_constants import *
from sw_part import Sketch, extrude

pythoncom.CoInitialize()
sw = connect(True, True)
TPL = r"C:\ProgramData\SolidWorks\SolidWorks 2022\templates\gb_part.prtdot"

def new_model():
    return sw.NewDocument(TPL, swDocPART, 0, 0)

def get_first_by_name(model, keyword):
    feat = model.FirstFeature
    while feat:
        if keyword in (feat.Name or ''):
            return feat.Name
        feat = feat.GetNextFeature
    return None

# ===== Test 1: FeatureExtruRefSurface3 CapEnd =====
print("=== Test 1: FeatureExtruRefSurface3 CapEnd direction ===")
m = new_model()
select_plane(m, "Front Plane")
m.SketchManager.InsertSketch(True)
m.SketchManager.CreateCircleByRadius(0, 0, 0, 0.02)
clear_selection(m)
m.SketchManager.InsertSketch(True)

fc0 = m.GetFeatureCount
select_by_id(m, "草图1", "SKETCH", mark=4)

m.FeatureManager.FeatureExtruRefSurface3(
    True, False, 0, 0.0, 0, 0, 0.01, 0.0,
    False, False, False, False, 0.0, 0.0,
    False, False, False, False,
    True, False, False, False,  # CapEnd1=True, CapEnd2=False
)

# Check: did CapEnd1 cap the sketch end (Z=0) or far end (Z=0.01)?
# We can test by trying to select a face at Z=0 vs Z=0.01
# If face at Z=0 exists, CapEnd1 caps the sketch end
face_at_0 = m.Extension.SelectByID2("", "FACE", 0, 0, 0, False, 0, nothing(), 0)
face_at_d = m.Extension.SelectByID2("", "FACE", 0, 0, 0.01, False, 0, nothing(), 0)
print(f"  Face at Z=0 (sketch end): {face_at_0}")
print(f"  Face at Z=0.01 (far end): {face_at_d}")
print(f"  CapEnd1 caps the {'sketch (front)' if face_at_0 else 'far (back)'} end")

bodies = m.GetBodies2(1, False)
print(f"  Surface bodies: {len(bodies) if bodies else 0}")
sw.CloseAllDocuments(True)

# ===== Test 2: InsertPlanarRefSurface =====
print("\n=== Test 2: InsertPlanarRefSurface ===")
m = new_model()
select_plane(m, "Front Plane")
m.SketchManager.InsertSketch(True)
m.SketchManager.CreateCircleByRadius(0, 0, 0, 0.02)
clear_selection(m)
m.SketchManager.InsertSketch(True)

fc0 = m.GetFeatureCount
select_by_id(m, "草图1", "SKETCH")

# Try property access
try:
    r = m.InsertPlanarRefSurface
    fc1 = m.GetFeatureCount
    print(f"  Property: features {fc0}->{fc1}, type={type(r).__name__}")
except Exception as e:
    print(f"  Property error: {str(e)[:80]}")

# Try method call with 0 params
if m.GetFeatureCount == fc0:
    try:
        r = m.InsertPlanarRefSurface()
        fc1 = m.GetFeatureCount
        print(f"  Method(): features {fc0}->{fc1}")
    except Exception as e:
        print(f"  Method() error: {str(e)[:80]}")

sw.CloseAllDocuments(True)

# ===== Test 3: InsertCutSurface =====
print("\n=== Test 3: InsertCutSurface ===")
m = new_model()

# Create solid block
with Sketch(m, "Front Plane") as sk:
    sk.rectangle(-0.02, -0.02, 0, 0.02, 0.02, 0)
extrude(m, 0.01)

# Create cutting plane at X=0 (Right Plane)
select_plane(m, "Right Plane")
m.FeatureManager.InsertRefPlane(8, 0.0, 0, 0, 0, 0)
clear_selection(m)
plane_name = get_first_by_name(m, "基准面")
print(f"  Cut plane: {plane_name}")

select_by_id(m, plane_name, "PLANE")
fc0 = m.GetFeatureCount

# Try InsertCutSurface with 6 params (Error needs ByRef)
from sw_utils import byref_int
errors = byref_int(0)
args = [False, -1, False, True, nothing(), errors]
for n in range(3, 8):
    try:
        r = m.FeatureManager.InsertCutSurface(*args[:n])
        if m.GetFeatureCount > fc0:
            print(f"  InsertCutSurface OK with {n} params ✅")
            break
    except Exception as e:
        err = str(e)
        if "PARAMNOTFOUND" in err: continue
        elif "TYPEMISMATCH" in err:
            # Try without Bodies (null)
            if n == 6:
                try:
                    r = m.FeatureManager.InsertCutSurface(False, -1, False, True, None, errors)
                    if m.GetFeatureCount > fc0:
                        print(f"  InsertCutSurface OK with None bodies ✅")
                        break
                except Exception as e2:
                    print(f"  None bodies: {str(e2)[:80]}")
            print(f"  Type mismatch at {n}")
            continue
        else:
            print(f"  Error at {n}: {err[:100]}")
            continue
else:
    print("  InsertCutSurface: ALL param counts failed")

print(f"  Features: {fc0} -> {m.GetFeatureCount}")
sw.CloseAllDocuments(True)

pythoncom.CoUninitialize()
print("\nDone.")
