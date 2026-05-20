# Python SW 2022 API 速查手册

## 连接模板
```python
import pythoncom, win32com.client
pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
# 推荐：早期绑定（更快、可访问 constants）
sw = win32com.client.gencache.EnsureDispatch("SldWorks.Application")
sw.Visible = True
sw.NewDocument("模板路径", 0, 0, 0)
m = sw.ActiveDoc
# ... 操作 ...
sw.CloseAllDocuments(True)
sw = None
import gc; gc.collect()
pythoncom.CoUninitialize()
```

## 性能模式（10x-50x 加速）
```python
from sw_utils import performance_mode
with performance_mode(model, sw_app):
    # 批量创建特征，不逐个刷新UI
    for step in steps:
        sketch + extrude...
# 退出时自动单次 EditRebuild3
```
关键：SetAddToDB(True) + SetDisplayWhenAdded(False) + EnableGraphicsUpdate=False + CommandInProgress=True

## 属性 vs 方法
**不加括号的是属性**：`GetFeatureCount` `GetTitle` `FirstFeature` `GetNextFeature` `GetBodies2` `EditRebuild3` `CreateMassProperty`
**判断法**：先 `getattr(m, 'Name')` 不调，返回 CDispatch 再试 `()`

## 已验证 API 速查
| 操作 | 方法 | 接口 | 参数数 | 关键要求 |
|------|------|------|--------|----------|
| 拉伸凸台 | `FeatureExtrusion2` | FM | 23 | T1=6(MidPlane), T0=3(StartOffset) |
| 拉伸切除 | `FeatureCut4` | FM | **27** | Sd=True, Dir=True; **不支持StartOffset** |
| 圆角 | `FeatureFillet` | FM | 7 | 未用数组参数传整数0; 边mark=1预选 |
| 倒角 | `InsertFeatureChamfer` | FM(需EB) | 8 | FeatureChamfer2不可用 |
| 抽壳 | `InsertFeatureShell` | **IModelDoc2** | 2 | 先选开放面mark=1 |
| 旋转 | `FeatureRevolve2` | FM | 12 | 角度需转弧度 |
| 扫描曲面 | `InsertSweepSurface3` | FM | 14 | 轮廓mark=1, 路径mark=4 |
| 缝合曲面 | `InsertSewRefSurface` | FM | 5 | TrySolid=True+Merge=True |
| 平面曲面 | `InsertPlanarRefSurface` | **IModelDoc2** | 0 | 属性不加括号 |
| 挤出曲面 | `FeatureExtruRefSurface2` | FM | 21 | 先选草图mark=4 |
| 圆周阵列 | `FeatureCircularPattern2` | FM | 5 | 轴FACE mark=1 + BODYFEATURE mark=4 |
| 偏移基准面 | `InsertRefPlane` | FM | 6 | constraint=8(偏移距离) |
| 螺纹孔 | `CreateDefinition(25)`+`InitializeHole` | FM(需EB) | — | HoleWizard5 type=4 全部失败 |

## 方法名陷阱
- 圆角：FeatureFillet（**无数字后缀**）≠ FeatureFillet2/3
- 切除：FeatureCut4（**有4后缀**）≠ FeatureCut/2/3
- 倒角：FeatureChamfer2 不可用 → 用 InsertFeatureChamfer（需EB）
- 抽壳：InsertFeatureShell（**不在FeatureManager上**，在ModelDoc2上）
- 扫描曲面：InsertSweepSurface3（**有3后缀**）

## 特征创建顺序（官方最佳实践）
1. 参考几何体（基准面、轴）
2. 基础凸台/旋转（MidPlane 优先使模型居中）
3. 次级凸台（切除、凸台）
4. 圆角（**必须在打断拓扑面的特征之前**，如螺纹孔）
5. 倒角
6. 抽壳（最后）
7. 命名特征：创建后立即 `feat.Name = "xxx"` 避免冲突

## 选边选面
- 圆角/抽壳：`select_by_id(m, '', 'EDGE', x, y, z, mark=1)`
- 多选：第一个 `append=False`，后续 `append=True`
- 特征修改后坐标选面可能失效 → 用**特征名**选
- 精确切点不可选 → 偏移 0.001mm

## RPC 忙碌重试
SW 忙碌时返回 HRESULT -2147417846，需等待重试：
```python
from sw_utils import com_retry
result = com_retry(model.Save3, 1, errors, warnings, retries=5, delay=1.0)
```

## COM 错误码
| HRESULT | 含义 |
|---------|------|
| -2147417846 | RPC_E_SERVERCALL_RETRYLATER — SW忙，重试 |
| -2147352561 | DISP_E_PARAMNOTFOUND — 参数个数错 |
| -2147352571 | DISP_E_TYPEMISMATCH — 参数类型错 |
| 0x80004005 | E_FAIL — 一般性失败 |
| 0x80070057 | E_INVALIDARG — 无效参数 |

## 调试流程
1. 搜官网确认方法名+接口+参数个数
2. 扫描1-30参数找正确个数
3. 一次改一个参数定位失败源
4. CreateFeature 返回 None → 特征可能已创建，model.GetFeatureCount 增加了才是真正成功
5. 检查 EditRebuild3 返回值验证模型完整性
6. 成功后立即记入案例库
