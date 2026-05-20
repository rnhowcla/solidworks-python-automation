"""手机模型——完整自动化建模演示。

结构: 机身(MidPlane居中) + 屏幕 + Home键 + 听筒 + 摄像头 + 闪光灯 + 音量键×2 + 电源键
全部特征以模型中心(原点)为参考。
"""
import sys, os
sys.path.insert(0, r"D:\克劳德\自动化solidwork")

from sw_utils import connect, disconnect, nothing, byref_int, select_plane, clear_selection
from sw_part import Sketch
from sw_logger import setup_logger, log_step, get_session

setup_logger(console=True)

OUT = r"D:\克劳德\自动化solidwork\output"
os.makedirs(OUT, exist_ok=True)

# 尺寸
HW, HH = 0.036, 0.075   # 半宽36 半高75 (72×150mm竖屏)
BH = 0.008               # 机身厚8mm


class SlotSketch:
    """直槽口草图上下文管理器。"""
    def __init__(self, model, plane):
        self.model = model; self.mgr = model.SketchManager
        self.plane = plane
    def __enter__(self):
        select_plane(self.model, self.plane)
        self.mgr.InsertSketch(True)
        clear_selection(self.model)
        return self.mgr
    def __exit__(self, *a):
        clear_selection(self.model)
        self.mgr.InsertSketch(True)


def extrude_feat(depth, direction=0, t1=0, t0=0, off=0):
    """创建拉伸特征，返回是否成功。"""
    fc = model.GetFeatureCount
    model.FeatureManager.FeatureExtrusion2(
        True, False, direction, t1, 0, depth, 0,
        False, False, False, False, 0, 0,
        False, False, False, False,
        False, False, True, t0, off, False,
    )
    return model.GetFeatureCount > fc


sw_app = None
try:
    with log_step("连接 SolidWorks"):
        sw_app = connect(visible=True)

    with log_step("新建零件"):
        tpl = r"C:\ProgramData\SolidWorks\SOLIDWORKS 2022\templates\gb_part.prtdot"
        sw_app.NewDocument(tpl, 0, 0, 0)
        model = sw_app.ActiveDoc

    # === 1 机身: 72×150×8mm, MidPlane对称(Z居中) ===
    with log_step("1/9 机身 72×150×8mm (MidPlane)"):
        with Sketch(model, "Front Plane") as sk:
            sk.line(-HW, -HH, 0,  HW, -HH, 0)
            sk.line(HW, -HH, 0,  HW,  HH, 0)
            sk.line(HW,  HH, 0, -HW,  HH, 0)
            sk.line(-HW,  HH, 0, -HW, -HH, 0)
        extrude_feat(BH, t1=6)

    # === 2 屏幕: 比机身小一圈, 正面(Z=+4) ===
    with log_step("2/9 屏幕 64×142mm"):
        g = 0.004
        with Sketch(model, "Front Plane") as sk:
            sk.line(-HW+g, -HH+g, 0,  HW-g, -HH+g, 0)
            sk.line(HW-g, -HH+g, 0,  HW-g,  HH-g, 0)
            sk.line(HW-g,  HH-g, 0, -HW+g,  HH-g, 0)
            sk.line(-HW+g,  HH-g, 0, -HW+g, -HH+g, 0)
        extrude_feat(0.0002, t0=3, off=BH/2)

    # === 3 Home键: 正面底部 ===
    with log_step("3/9 Home键"):
        with Sketch(model, "Front Plane") as sk:
            sk.circle_by_radius(0, -HH + 0.010, 0, 0.004)
        extrude_feat(0.0002, t0=3, off=BH/2 + 0.0003)

    # === 4 听筒: 正面顶部 ===
    with log_step("4/9 听筒"):
        ey = HH - 0.006
        with Sketch(model, "Front Plane") as sk:
            sk.line(-0.018, ey-0.001, 0,  0.018, ey-0.001, 0)
            sk.line(0.018, ey-0.001, 0,  0.018, ey+0.001, 0)
            sk.line(0.018, ey+0.001, 0, -0.018, ey+0.001, 0)
            sk.line(-0.018, ey+0.001, 0, -0.018, ey-0.001, 0)
        extrude_feat(0.0003, t0=3, off=BH/2 + 0.0003)

    # === 5 摄像头: 背面(Z=-4) ===
    with log_step("5/9 摄像头 (背面)"):
        with Sketch(model, "Front Plane") as sk:
            sk.circle_by_radius(-HW + 0.012, HH - 0.018, 0, 0.006)
        extrude_feat(0.0015, direction=1, t0=3, off=BH/2)

    # === 6 闪光灯: 背面 ===
    with log_step("6/9 闪光灯 (背面)"):
        with Sketch(model, "Front Plane") as sk:
            sk.circle_by_radius(-HW + 0.024, HH - 0.021, 0, 0.002)
        extrude_feat(0.0005, direction=1, t0=3, off=BH/2)

    # === 7 音量+ : 左面, 直槽口5×1.5mm ===
    with log_step("7/9 音量+ (左面)"):
        with SlotSketch(model, "右视基准面") as mgr:
            mgr.CreateSketchSlot(0, 0, 0.0015,
                                 0, 0.030, 0, 0, 0.035, 0,
                                 0, 0.035, 0.0015, 1, True)
        extrude_feat(HW + 0.0002, direction=1)

    # === 8 音量- : 左面 ===
    with log_step("8/9 音量- (左面)"):
        with SlotSketch(model, "右视基准面") as mgr:
            mgr.CreateSketchSlot(0, 0, 0.0015,
                                 0, 0.018, 0, 0, 0.023, 0,
                                 0, 0.023, 0.0015, 1, True)
        extrude_feat(HW + 0.0002, direction=1)

    # === 9 电源键 : 右面 ===
    with log_step("9/9 电源键 (右面)"):
        with SlotSketch(model, "右视基准面") as mgr:
            mgr.CreateSketchSlot(0, 0, 0.0015,
                                 0, 0.000, 0, 0, 0.005, 0,
                                 0, 0.005, 0.0015, 1, True)
        extrude_feat(HW + 0.0002, direction=0)

    model.ShowNamedView2("*Isometric", -1)
    model.ViewZoomToFit()

    with log_step("保存 & 导出"):
        part_path = os.path.join(OUT, "phone.SLDPRT")
        model.SaveAs(part_path)
        model.Extension.SaveAs(os.path.join(OUT, "phone.STEP"), 0, 1, nothing(),
                               byref_int(-1), byref_int(-1))
        model.Extension.SaveAs(os.path.join(OUT, "phone.STL"), 0, 1, nothing(),
                               byref_int(-1), byref_int(-1))

    get_session().log_summary()
    print(f"\n{'='*50}")
    print(f"手机建模完成!")
    print(f"文件: {part_path}")
    for ext in ["SLDPRT", "STEP", "STL"]:
        p = os.path.join(OUT, f"phone.{ext}")
        if os.path.exists(p):
            print(f"  {ext}: {os.path.getsize(p)/1024:.0f} KB")
    print(f"{'='*50}")

except Exception as e:
    print(f"\n错误: {e}")
    import traceback
    traceback.print_exc()
    if sw_app:
        disconnect(sw_app)
