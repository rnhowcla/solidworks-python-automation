# SW 2022 中文版 Late-Binding COM 排错铁律

## 一、属性 vs 方法（最高频错误）
- 以下**不加括号**：`GetFeatureCount` `GetTitle` `FirstFeature` `GetNextFeature` `CreateMassProperty` `EditRebuild3` `GetBodies2` `RevisionNumber` `InsertPlanarRefSurface`
- 不确定时：先 `getattr` 不加括号读值，如果返回 CDispatch 再试加括号调用

## 二、参数个数是硬门槛
- 任何 API 参数个数不对 → `DISP_E_PARAMNOTFOUND`（-2147352561）
- 个数对但类型错 → `DISP_E_TYPEMISMATCH`（-2147352571）
- **必须搜官网文档查参数签名**，不能凭猜想给
- 已验证的参数个数速查：
  - `FeatureCut4`: **27参数**，Sd=True+Dir=True
  - `FeatureFillet`: **7参数**
  - `InsertSweepSurface3`: **14参数**
  - `InsertSewRefSurface`: **5参数** (False, True, True, tol, tol 才能创建)
  - `InitializeHole`: **5参数**
  - `PreTrimSurface`: **4参数**
  - `FeatureExtrusion2`: **23参数**

## 三、方法在哪个接口上（名不对直接不存在）
| 功能 | 常见错误 | 正确位置 |
|------|---------|----------|
| 抽壳 | FeatureManager.FeatureShell | **IModelDoc2.InsertFeatureShell** |
| 草图标注 | SketchManager.AddDimension2 | **IModelDoc2.AddDimension2** |
| 圆角 | FeatureManager.FeatureFillet2 | **IFeatureManager.FeatureFillet**（无数字后缀） |
| 切除 | FeatureManager.FeatureCut | **IFeatureManager.FeatureCut4**（4后缀） |
| 扫描曲面 | InsertSweepSurface | **InsertSweepSurface3**（3后缀） |

## 四、选边选面规则
- 圆角需要 `mark=1`: `select_by_id(..., mark=1)`
- 缝合曲面需要**全部面 mark=1**
- 坐标选面在特征修改后可能失效 → 用**特征名**选更稳
- 多选时：第一次 `append=False`，后续 `append=True`

## 五、COM 生命周期
- 单线程 COM：`CoInitializeEx(COINIT_APARTMENTTHREADED)` 每个线程一次
- 完成后必须 `CoUninitialize()`
- SW 对象引用用后置 None 防悬挂
- `dir(COM对象)` 可能崩溃 → 改用 `getattr` + try/except 探测

## 六、FeatureManager 已弃用的 API（彻底不可用）
- FeatureFillet2 (28参)、FeatureFillet3 (14参) → 用 FeatureFillet (7参)
- FeatureCut2/3 → 用 FeatureCut4 (27参)
- FeatureRevolve2/FeatureRevolve → 全部不可用
- FeatureShell → 不可用，用 InsertFeatureShell (IModelDoc2)
- AddMate5/AddMate → 全部不可用
- CreateRectangle → 回退到4条线段

## 七、调试流程
1. 搜官网 API 签名 → 确认方法名、接口、参数个数
2. 扫描参数个数 1-30 → 找到正确个数
3. 对比 VBA 示例 → 确认参数类型
4. 一次改一个参数 → 精确定位失败参数
5. 成功后立即记入案例库
