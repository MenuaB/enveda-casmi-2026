# This source is appended to the final notebook cell and executes in its globals.
# P has completed and submission.csv is the immutable control at entry.
import copy as _copy
import shutil as _shutil

_shutil.copyfile("submission.csv", "submission_parent_control.csv")
P_CONTROL_SHA256 = sha256("submission_parent_control.csv")
P_CONTROL = pd.read_csv("submission_parent_control.csv")
if list(P_CONTROL.molecule_id) != list(pd.read_csv(os.path.join(COMP, "sample_submission.csv")).molecule_id):
    raise RuntimeError("P-control output identity/order mismatch before E replay")


def _merge_score_maps(parent, additional):
    merged = _copy.deepcopy(parent)
    for mid, values in (additional or {}).items():
        target = merged.setdefault(str(mid), {})
        for candidate, score in (values or {}).items():
            if candidate in target and target[candidate] is not None and score is not None:
                if abs(float(target[candidate]) - float(score)) > 1e-9:
                    raise RuntimeError(f"incompatible duplicate forward score for {mid} {candidate}")
            elif candidate not in target or target[candidate] is None:
                target[candidate] = score
    return merged


# P requests have already run in their native order. Score only genuinely new E requests.
_additional = {}
for _mid in EXP013_WEAK_IDS:
    _p = PC_E_RAW.get(str(_mid))
    if not _p or not _p.get("pc"):
        continue
    _p["pc_form"] = [_form(_s) for _s in _p["pc"]]
    _eligible = ice_fuse.ice_candidates(_p["pc"], _p["pc_form"], 25)
    _already_requested = set(cands.get(_mid, [])) | set(cands.get(str(_mid), []))
    _new = [_s for _s in _eligible if _s not in _already_requested]
    if _new:
        _additional[_mid] = _new
_extra_items = ice_fuse.build_ice_input(te, _additional)
_extra_ice, _extra_gl = {}, {}
if _extra_items:
    print(
        "EXP013 E-only ICE input",
        len(_extra_items),
        "molecules",
        sum(len(_it["cands"]) for _it in _extra_items),
        "candidates",
        flush=True,
    )
    _extra_ice = ice_fuse.run_ice(
        ICE_PKG,
        _extra_items,
        workdir="/kaggle/working/ice_work_e_additional",
        device="cuda",
        budget_s=ICE_BUDGET,
        site="/kaggle/working/ice_site",
    )
    _require_forward_health(
        "iceberg_e_additional",
        "/kaggle/working/ice_work_e_additional/ice_out.json.meta.json",
        _extra_ice,
        _extra_items,
    )
    _extra_gl_items = [
        dict(_it, spectra=[_s for _s in _it["spectra"] if _s.get("adduct") == "[M+H]+"])
        for _it in _extra_items
    ]
    _extra_gl_items = [_it for _it in _extra_gl_items if _it["spectra"]]
    if _extra_gl_items:
        _extra_gl = gl_fuse.run_gl(
            GL_PKG,
            _extra_gl_items,
            workdir="/kaggle/working/gl_work_e_additional",
            device="cuda",
            budget_s=GL_BUDGET,
            site="/kaggle/working/ice_site",
            wheels=os.path.join(ICE_PKG, "wheels"),
        )
        _require_forward_health(
            "glacier_hplus_e_additional",
            "/kaggle/working/gl_work_e_additional/gl_out.json.meta.json",
            _extra_gl,
            _extra_gl_items,
        )
    else:
        EXP012_STAGE_RECEIPTS["glacier_hplus_e_additional"] = {
            "status": "not_applicable",
            "input_molecules": 0,
            "attempted_candidates": 0,
            "non_null_scores": 0,
        }
else:
    EXP012_STAGE_RECEIPTS["iceberg_e_additional"] = {
        "status": "not_applicable",
        "input_molecules": 0,
        "attempted_candidates": 0,
        "non_null_scores": 0,
    }
    EXP012_STAGE_RECEIPTS["glacier_hplus_e_additional"] = {
        "status": "not_applicable",
        "input_molecules": 0,
        "attempted_candidates": 0,
        "non_null_scores": 0,
    }

ICE_SCORES_E = _merge_score_maps(ICE_SCORES, _extra_ice)
GL_SCORES_E = _merge_score_maps(GL_SCORES, _extra_gl)


def _rerank_arm(base_raw, pc_raw, ice_scores, gl_scores):
    base = _copy.deepcopy(base_raw)
    pc_values = _copy.deepcopy(pc_raw)

    def gl_for(mid):
        values = gl_scores.get(str(mid), {}) if isinstance(gl_scores, dict) else {}
        return values if isinstance(values, dict) and any(v is not None for v in values.values()) else {}

    for mid in list(base):
        smis, keys, lib_max, scores, forms = base[mid]
        ice = ice_scores.get(str(mid), {}) if isinstance(ice_scores, dict) else {}
        gl = gl_for(mid)
        if BASE_ICE and ice and any(v is not None for v in ice.values()):
            try:
                order = ice_fuse.rerank(
                    smis, keys, scores, forms, ice, lam=ICE_LAM, top_n=TOPN
                )
                if gl:
                    order = gl_fuse.rerank_multi(
                        smis,
                        keys,
                        scores,
                        forms,
                        [ice, gl],
                        [ICE_LAM, GL_LAM],
                        top_n=TOPN,
                    )
                smis = [smis[i] for i in order]
                keys = [keys[i] for i in order]
            except Exception as error:
                print("EXP013 E base rerank fallback", mid, repr(error))
        base[mid] = (smis[:25], keys[:25], lib_max)
        p = pc_values.get(str(mid)) if ICE_PC else None
        if p and p.get("pc") and lib_max < LIB_TAU:
            if not p.get("pc_form"):
                p["pc_form"] = [_form(_s) for _s in p["pc"]]
            if p.get("pc_form") and ice:
                try:
                    order = ice_fuse.rerank(
                        p["pc"],
                        p["pc_keys"],
                        p["pc_fz"],
                        p["pc_form"],
                        ice,
                        lam=ICE_LAM,
                        top_n=25,
                    )
                    if gl:
                        order = gl_fuse.rerank_multi(
                            p["pc"],
                            p["pc_keys"],
                            p["pc_fz"],
                            p["pc_form"],
                            [ice, gl],
                            [ICE_LAM, GL_LAM],
                            top_n=25,
                        )
                    first_score = p["pc_fz"][0]
                    p["pc"] = [p["pc"][i] for i in order]
                    p["pc_keys"] = [p["pc_keys"][i] for i in order]
                    p["pc_fz"] = [first_score] + [p["pc_fz"][i] for i in order][1:]
                except Exception as error:
                    print("EXP013 E PubChem rerank fallback", mid, repr(error))
    return base, pc_values, gl_for


def _merge_arm(base, pc_values):
    rows = []
    stats = {"untouched": 0, "gentle": 0, "aggressive": 0, "no_pc": 0}
    gates = {}
    for mid in te.molecule_id.unique():
        smis, keys, lib_max = base.get(mid, ([], [], 0.0))
        p = pc_values.get(str(mid))
        if p is None or not p.get("pc"):
            stats["no_pc"] += 1
            final = smis
            gates[str(mid)] = "no_pc"
        elif lib_max >= LIB_TAU:
            stats["untouched"] += 1
            final = smis
            gates[str(mid)] = "protected"
        else:
            raw_top = p.get("fz_top")
            if raw_top is None:
                raw_top = p["pc_fz"][0]
            rel = raw_top - p["best_pool_fz"] if np.isfinite(p["best_pool_fz"]) else 1e9
            slots = SLOTS_AGG if rel > REL_TH else SLOTS_GENTLE
            gate = "aggressive" if rel > REL_TH else "gentle"
            stats[gate] += 1
            gates[str(mid)] = gate
            final = merge(smis, keys, p["pc"], p["pc_keys"], slots)
        if not final:
            final = ["CCO"]
        rows.append((mid, ";".join(final[:25])))
    frame = pd.DataFrame(rows, columns=["molecule_id", "smiles"])
    sample = pd.read_csv(os.path.join(COMP, "sample_submission.csv"))
    frame = sample[["molecule_id"]].merge(frame, on="molecule_id", how="left")
    frame["smiles"] = frame["smiles"].fillna("CCO")
    return frame, stats, gates


def _fuse_arm(frame, ice_scores, gl_scores):
    output = []
    for mid, value in zip(frame.molecule_id, frame.smiles):
        vs = [x for x in value.split(";") if x and x != "CCO"]
        engine = ENG.get(str(mid))
        if engine and engine["smiles"]:
            fsm, keys, scores = fuse2(vs, engine["smiles"], engine["keys"])
            ice = ice_scores.get(str(mid), {}) if isinstance(ice_scores, dict) else {}
            if ice:
                try:
                    forms = [_form2(x) for x in fsm]
                    order = ice_fuse.rerank(
                        fsm, keys, scores, forms, ice, lam=ICE_LAM, top_n=len(fsm)
                    )
                    gl = gl_scores.get(str(mid), {}) if isinstance(gl_scores, dict) else {}
                    if gl and any(v is not None for v in gl.values()):
                        order = gl_fuse.rerank_multi(
                            fsm,
                            keys,
                            scores,
                            forms,
                            [ice, gl],
                            [ICE_LAM, GL_LAM],
                            top_n=len(fsm),
                        )
                    fsm = [fsm[i] for i in order]
                except Exception as error:
                    print("EXP013 E fused rerank fallback", mid, repr(error))
            vs = fsm[:25]
        output.append((mid, ";".join(vs[:25]) if vs else "CCO"))
    return pd.DataFrame(output, columns=["molecule_id", "smiles"])


BASE_E, PC_E, _gl_for_e = _rerank_arm(BASE_RAW, PC_E_RAW, ICE_SCORES_E, GL_SCORES_E)
_e_merged, E_MERGE_STATS, E_GATES = _merge_arm(BASE_E, PC_E)
E_OUTPUT = _fuse_arm(_e_merged, ICE_SCORES_E, GL_SCORES_E)

# The genuine parent library gate is absolute: protected E rows equal P exactly.
_p_by_mid = dict(zip(P_CONTROL.molecule_id.astype(str), P_CONTROL.smiles))
_protected = []
for _index, _mid in enumerate(E_OUTPUT.molecule_id):
    _base_key = _mid if _mid in BASE_RAW else str(_mid)
    _lib_max = BASE_RAW[_base_key][2]
    if _lib_max >= LIB_TAU:
        E_OUTPUT.at[_index, "smiles"] = _p_by_mid[str(_mid)]
        _protected.append(str(_mid))
E_OUTPUT.to_csv("submission.csv", index=False)
if any(
    E_OUTPUT.loc[E_OUTPUT.molecule_id.astype(str) == mid, "smiles"].iloc[0] != _p_by_mid[mid]
    for mid in _protected
):
    raise RuntimeError("strong-library protection failed")
if sha256("submission_parent_control.csv") != P_CONTROL_SHA256:
    raise RuntimeError("E replay mutated the snapshotted P-control output")

_p_gates = {}
for _mid in EXP013_WEAK_IDS:
    _p = PC_P_RAW.get(str(_mid), {})
    _base_key = _mid if _mid in BASE_RAW else str(_mid)
    if not _p.get("pc"):
        _p_gates[str(_mid)] = "no_pc"
    else:
        _raw = _p.get("fz_top")
        if _raw is None:
            _raw = _p["pc_fz"][0]
        _rel = _raw - _p["best_pool_fz"] if np.isfinite(_p["best_pool_fz"]) else 1e9
        _p_gates[str(_mid)] = "aggressive" if _rel > REL_TH else "gentle"
EXP013_GATE_SWITCHES = sum(
    _p_gates.get(str(mid)) != E_GATES.get(str(mid)) for mid in EXP013_WEAK_IDS
)
EXP013_CHANGED_ROWS = int(
    (P_CONTROL.smiles.astype(str).values != E_OUTPUT.smiles.astype(str).values).sum()
)
EXP013_CHANGED_TOP1 = int(
    sum(
        p.split(";")[0] != e.split(";")[0]
        for p, e in zip(P_CONTROL.smiles.astype(str), E_OUTPUT.smiles.astype(str))
    )
)
print(
    "EXP013 paired outputs",
    "protected", len(_protected),
    "changed", EXP013_CHANGED_ROWS,
    "top1", EXP013_CHANGED_TOP1,
    "gate_switches", EXP013_GATE_SWITCHES,
    "E merge", E_MERGE_STATS,
)
