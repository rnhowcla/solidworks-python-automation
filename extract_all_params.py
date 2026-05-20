"""
完整提取所有特征参数 — 通过 IFeature/IExtrudeFeatureData 早期绑定
"""
import pythoncom, win32com.client, os, json
from win32com.client import gencache
from sw_utils import connect, open_doc_ctx, nothing, byref_int

SRC = r"E:\ppec文件夹\成图\练习\国17\3.SLDPRT"
OUT = r"d:\克劳德\自动化solidwork\output"

def extract():
    pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
    tlb = gencache.EnsureModule('{83A33D31-27C5-11CE-BFD4-00400513BB57}', 0, 30, 0)

    IFeatureCls = tlb.CLSIDToClassMap['{83A33D38-27C5-11CE-BFD4-00400513BB57}']
    IExtDataCls = tlb.CLSIDToClassMap['{908A7175-B72C-11D3-B981-001083029A97}']
    IChamferCls = tlb.CLSIDToClassMap['{7271D7C7-ACC9-11D3-B97F-001083029A97}']
    IFilletCls = tlb.CLSIDToClassMap['{CC929F0B-B404-11D3-B981-001083029A97}']
    IRevDataCls = tlb.CLSIDToClassMap['{B7FFF613-B735-11D3-B981-001083029A97}']

    sw = win32com.client.Dispatch("SldWorks.Application")
    sw.Visible = True

    et = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, -1)
    wt = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, -1)
    model = sw.OpenDoc6(SRC, 1, 0, "", et, wt)
    os.makedirs(OUT, exist_ok=True)

    all_data = []

    feat = model.FirstFeature
    while feat is not None:
        name = feat.Name
        tn = feat.GetTypeName2 or feat.GetTypeName

        if tn not in ("Extrusion", "ICE", "Chamfer", "Fillet", "Revolution"):
            feat = feat.GetNextFeature
            continue

        print(f"\n=== {name} ({tn}) ===")
        entry = {"name": name, "type": tn}

        try:
            i_feat = IFeatureCls(feat._oleobj_)
            def_obj = i_feat.GetDefinition()
            if not def_obj:
                print(f"  GetDefinition = None")
                feat = feat.GetNextFeature
                continue

            # 根据类型处理
            if tn in ("Extrusion", "ICE"):
                try:
                    i_ext = IExtDataCls(def_obj)
                    end_cond = i_ext.GetEndCondition()
                    depth = i_ext.GetDepth()
                    is_base = i_ext.IsBaseExtrude()
                    is_boss = i_ext.IsBossFeature()
                    is_thin = i_ext.IsThinFeature()
                    draft_angle = i_ext.GetDraftAngle()
                    draft_outward = i_ext.GetDraftOutward()
                    draft_extrude = i_ext.GetDraftWhileExtruding()

                    entry["end_condition"] = end_cond
                    entry["depth_mm"] = round(depth * 1000, 3)
                    entry["is_base"] = is_base
                    entry["is_boss"] = is_boss
                    entry["is_thin"] = is_thin
                    entry["draft_angle"] = draft_angle
                    print(f"  EndCondition={end_cond}, Depth={depth*1000:.2f}mm, Base={is_base}, Boss={is_boss}")
                except Exception as e:
                    print(f"  IExtData读取失败: {e}")

                # 也通过IFeature的Parameter系统读额外数据
                try:
                    param_count = i_feat.GetParameterCount()
                    for pi in range(min(param_count, 30)):
                        try:
                            p = i_feat.IParameter(pi)
                            if p:
                                name_p = p.Name
                                val = p.GetDoubleValue()
                                print(f"    Param[{pi}]: {name_p} = {val}")
                        except:
                            pass
                except:
                    pass

            elif tn == "Chamfer":
                try:
                    i_ch = IChamferCls(def_obj)
                    for m in ['GetDistance', 'GetAngle', 'Type']:
                        try:
                            v = getattr(i_ch, m)()
                            entry[m] = v
                            print(f"  {m} = {v}")
                        except:
                            pass
                except Exception as e:
                    print(f"  Chamfer读取失败: {e}")

            elif tn == "Fillet":
                try:
                    i_fi = IFilletCls(def_obj)
                    for m in dir(IFilletCls):
                        if not m.startswith('_') and 'Get' in m:
                            try:
                                v = getattr(i_fi, m)()
                                entry[m] = v
                                print(f"  {m} = {v}")
                            except:
                                pass
                except Exception as e:
                    print(f"  Fillet读取失败: {e}")

            elif tn == "Revolution":
                try:
                    i_rev = IRevDataCls(def_obj)
                    angle = i_rev.GetAngle()
                    rev_type = i_rev.GetReverseDirection()
                    entry["angle"] = angle
                    entry["reverse"] = rev_type
                    print(f"  Angle={angle}, Reverse={rev_type}")
                except Exception as e:
                    print(f"  Revolution读取失败: {e}")

            # 释放
            try:
                def_obj.Release()
            except:
                pass

        except Exception as e:
            print(f"  处理失败: {e}")

        all_data.append(entry)
        feat = feat.GetNextFeature

    # 保存
    path = os.path.join(OUT, "feature_params.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)
    print(f"\n数据保存到: {path}")

    sw.CloseDoc(model.GetTitle)
    pythoncom.CoUninitialize()

if __name__ == "__main__":
    extract()
