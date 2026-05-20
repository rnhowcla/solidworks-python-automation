"""模型圆角 — 最终成果。

使用方法：
  1. 选边: select_by_id(..., mark=1)
  2. 调用: fillet(model, radius, edges=[(x,y,z), ...])

支持单边/多边圆角，坐标选边或按名称选边。
"""
from typing import List, Optional, Tuple, Union
from sw_utils import clear_selection, select_by_id


def fillet(model, radius: float, edges=None,
           propagate: bool = True) -> bool:
    """为指定边创建等半径圆角。radius 单位为米。

    edges: 边列表，每个元素可以是:
      - str: 边名 "EDGE(n)" 或 ""+默认坐标
      - (x, y, z): 坐标选择最近的边
      - (name, x, y, z): 指定名称+坐标
    先选中边 (Mark=1)，FeatureFillet 自动拾取。
    """
    if edges:
        clear_selection(model)
        for item in edges:
            if isinstance(item, str):
                select_by_id(model, item, "EDGE", mark=1, append=True)
            elif len(item) == 3:
                x, y, z = item
                select_by_id(model, "", "EDGE", x, y, z, mark=1, append=True)
            elif len(item) == 4:
                name, x, y, z = item
                select_by_id(model, name, "EDGE", x, y, z, mark=1, append=True)

    # Options: 2=UniformRadius, 64=AttachEdges, 128=KeepFeatures
    options = 2 | 64 | 128
    if propagate:
        options |= 1  # Propagate to tangent edges

    # 未用数组参数传 0，不能传 None/nothing()/空数组
    feat = model.FeatureManager.FeatureFillet(
        options, radius, 0, 0, 0, 0, 0
    )
    return feat is not None
