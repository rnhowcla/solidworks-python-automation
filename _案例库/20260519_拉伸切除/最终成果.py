"""拉伸切除 — 最终成果。

用法:
  # Blind 指定深度
  with Sketch(model, "Front Plane") as sk:
      sk.rectangle(...)
  cut_extrude(model, depth=0.003)  # 切除3mm深

  # ThroughAll 贯穿
  with Sketch(model, "Front Plane") as sk:
      sk.circle_by_radius(...)
  cut_extrude(model, through_all=True)

完整手机壳案例见: demo_phone_case.py
"""
from sw_constants import swEndCondThroughAll, swEndCondBlind, swStartSketchPlane


def cut_extrude(model, depth: float = 0.01, direction: int = 0,
                through_all: bool = False) -> bool:
    """拉伸切除。Sd=True & Dir=True 必须同时满足。27参数版本。"""
    end_cond = swEndCondThroughAll if through_all else swEndCondBlind
    feat = model.FeatureManager.FeatureCut4(
        True, False, True,       # Sd, Flip, Dir
        end_cond, 0,             # T1, T2
        depth, 0,                # D1, D2
        0, 0,  0, 0,  0, 0,     # 无拔模
        0, 0,  0, 0,            # OffsetReverse, TranslateSurface
        0,                       # NormalCut
        0, 1,                    # UseFeatScope, UseAutoSelect
        0, 1, 0,                 # Assembly, AutoSelect, Propagate
        0, 0.0, 0,               # T0, StartOffset, FlipStartOffset
        0,                       # OptimizeGeometry
    )
    return feat is not None


def cut_extrude_through_all_both(model) -> bool:
    """贯穿所有双向切除。"""
    feat = model.FeatureManager.FeatureCut4(
        True, False, True,       # Sd, Flip, Dir
        9, 0,                    # T1=ThroughAllBoth
        0, 0,
        0, 0,  0, 0,  0, 0,
        0, 0,  0, 0,
        0,
        0, 1,
        0, 1, 0,
        0, 0.0, 0,
        0,
    )
    return feat is not None
