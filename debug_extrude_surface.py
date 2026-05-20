"""排查 FeatureExtruRefSurface3 失败原因"""
import pythoncom, win32com.client, sys
sys.path.insert(0, r"D:\克劳德\自动化solidwork")
from sw_utils import connect, select_by_id, select_plane, clear_selection, nothing
from sw_constants import *

pythoncom.CoInitialize()
sw = connect(True, True)
TPL = r"C:\ProgramData\SolidWorks\SolidWorks 2022\templates\gb_part.prtdot"
m = sw.NewDocument(TPL, swDocPART, 0, 0)

# Draw phone outline
select_plane(m, "Front Plane")
sm = m.SketchManager
sm.InsertSketch(True)

W, H, CR = 0.074, 0.148, 0.008
hw, hh = W/2, H/2

sm.CreateLine(-hw+CR, -hh, 0, hw-CR, -hh, 0)
sm.CreateArc(hw-CR, -hh+CR, 0, hw-CR, -hh, 0, hw, -hh+CR, 0, 1)
sm.CreateLine(hw, -hh+CR, 0, hw, hh-CR, 0)
sm.CreateArc(hw-CR, hh-CR, 0, hw, hh-CR, 0, hw-CR, hh, 0, 1)
sm.CreateLine(hw-CR, hh, 0, -hw+CR, hh, 0)
sm.CreateArc(-hw+CR, hh-CR, 0, -hw+CR, hh, 0, -hw, hh-CR, 0, 1)
sm.CreateLine(-hw, hh-CR, 0, -hw, -hh+CR, 0)
sm.CreateArc(-hw+CR, -hh+CR, 0, -hw, -hh+CR, 0, -hw+CR, -hh, 0, 1)
clear_selection(m)
sm.InsertSketch(True)

print(f"Features after sketch: {m.GetFeatureCount}")

# Test 1: mark=0
print("\nTest A: mark=0, CapEnd1=True")
m1 = sw.NewDocument(TPL, swDocPART, 0, 0)
# Copy approach: use simple circle first
select_plane(m1, "Front Plane")
m1.SketchManager.InsertSketch(True)
m1.SketchManager.CreateCircleByRadius(0, 0, 0, 0.02)
clear_selection(m1)
m1.SketchManager.InsertSketch(True)

fc0 = m1.GetFeatureCount
for mark in [4, 0, 8]:
    m1.ClearSelection2(True)
    select_by_id(m1, "草图1", "SKETCH", mark=mark)
    try:
        m1.FeatureManager.FeatureExtruRefSurface3(
            True, False, 0, 0.0, 0, 0, 0.01, 0.0,
            False, False, False, False, 0.0, 0.0,
            False, False, False, False,
            True, False, False, False,
        )
        fc1 = m1.GetFeatureCount
        bodies = m1.GetBodies2(1, False)
        n_bodies = len(bodies) if bodies else 0
        if fc1 > fc0:
            print(f"  mark={mark}: OK, features {fc0}->{fc1}, bodies={n_bodies}")
            break
    except Exception as e:
        print(f"  mark={mark}: error {str(e)[:80]}")

# Test 2: CapEnd1=False
print("\nTest B: CapEnd1=False (mark=4)")
m2 = sw.NewDocument(TPL, swDocPART, 0, 0)
select_plane(m2, "Front Plane")
m2.SketchManager.InsertSketch(True)
m2.SketchManager.CreateCircleByRadius(0, 0, 0, 0.02)
clear_selection(m2)
m2.SketchManager.InsertSketch(True)

fc0 = m2.GetFeatureCount
select_by_id(m2, "草图1", "SKETCH", mark=4)
try:
    m2.FeatureManager.FeatureExtruRefSurface3(
        True, False, 0, 0.0, 0, 0, 0.01, 0.0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False,
        False, False, False, False,  # NO caps!
    )
    fc1 = m2.GetFeatureCount
    bodies = m2.GetBodies2(1, False)
    n_bodies = len(bodies) if bodies else 0
    print(f"  features {fc0}->{fc1}, bodies={n_bodies}")
except Exception as e:
    print(f"  error: {str(e)[:100]}")

# Test 3: CapEnd1=False, CapEnd2=True (far end)
print("\nTest C: CapEnd1=False, CapEnd2=True")
m3 = sw.NewDocument(TPL, swDocPART, 0, 0)
select_plane(m3, "Front Plane")
m3.SketchManager.InsertSketch(True)
m3.SketchManager.CreateCircleByRadius(0, 0, 0, 0.02)
clear_selection(m3)
m3.SketchManager.InsertSketch(True)

fc0 = m3.GetFeatureCount
select_by_id(m3, "草图1", "SKETCH", mark=4)
try:
    m3.FeatureManager.FeatureExtruRefSurface3(
        True, False, 0, 0.0, 0, 0, 0.01, 0.0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False,
        False, True, False, False,  # CapEnd1=False, CapEnd2=True
    )
    fc1 = m3.GetFeatureCount
    bodies = m3.GetBodies2(1, False)
    n_bodies = len(bodies) if bodies else 0
    print(f"  features {fc0}->{fc1}, bodies={n_bodies}")
    # Check which faces exist
    face0 = m3.Extension.SelectByID2("", "FACE", 0, 0, 0, False, 0, nothing(), 0)
    faceD = m3.Extension.SelectByID2("", "FACE", 0, 0, 0.01, False, 0, nothing(), 0)
    print(f"  Face at Z=0: {face0}, Face at Z=0.01: {faceD}")
except Exception as e:
    print(f"  error: {str(e)[:100]}")

sw.CloseAllDocuments(True)
pythoncom.CoUninitialize()
