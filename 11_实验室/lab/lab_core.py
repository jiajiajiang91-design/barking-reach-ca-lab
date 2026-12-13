"""Core of the experiment lab: runs the experiments of folder 10 with settings chosen in the app.

All training, prediction and scoring is done by the functions of 10_训练与对比/scripts/mlcommon.py. This file only
  - turns the settings of the app into the arguments of those functions,
  - adds four switches that mlcommon has no argument for (layer subset, outcomes trained, share of locations, neighbour
    exchange off), each as a thin wrapper described where it is defined,
  - runs the fits in parallel processes, collects the predictions, and summarises them in the way of 04_scores.py,
    06_final_maps.py, 05_importance.py and 09_decision.py,
  - writes a record of every run, and gives the page the read-out of the models after every step.
With the default settings every number is the same as in folder 10 (checked by check_main_settings.py).
Nothing in folders 09 and 10 is written.
"""
import os
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"                       # as mlcommon: one thread per process, the same arithmetic on every run
import sys
import json
import time
import zlib
import hashlib
import datetime
import warnings
import numpy as np
import pandas as pd

LAB = os.path.dirname(os.path.abspath(__file__))
LAB_FOLDER = os.path.dirname(LAB)
BASE = os.path.dirname(LAB_FOLDER)
D_LAYERS = os.path.join(BASE, "09_数据清洗与图层")
D_TRAIN = os.path.join(BASE, "10_训练与对比")
SCRIPTS_TRAIN = os.path.join(D_TRAIN, "scripts")
if SCRIPTS_TRAIN not in sys.path:
    sys.path.insert(0, SCRIPTS_TRAIN)
import mlcommon as mc                                                     # noqa: E402
from mlcommon import (Site, Scaler, CFG, TARGETS, CONT, NT, NC, ZONES, train_nca, predict_nca, predict_site,   # noqa: E402
                      predict_zone, predict_zone_infill, predict_voronoi_1nn, predict_rule_ca, rule_ca_sources, scores)

JM, JA = TARGETS.index("lev_ge_medium"), TARGETS.index("asb_detected")

RUNS = os.path.join(LAB, "runs")
EXPORTS = os.path.join(LAB, "exports")
MAIN_SEED = mc.SEED
_CH = pd.read_csv(os.path.join(D_TRAIN, "data", "input_channels.csv"))
LAYERS = list(dict.fromkeys(_CH[_CH.included == 1].layer))
_CAT = pd.read_csv(os.path.join(D_LAYERS, "data", "layer_catalogue.csv")).set_index("layer")
LAYER_CN = {l: _CAT.label_cn[l] for l in LAYERS}

# ---------------------------------------------------------------- names (as in figures 9-17)
KIND_CN = {"category": "分类", "ordered": "有序分类", "yes-no": "是或否", "continuous": "连续值"}
ENCODING_CN = {"one-hot": "每类一个 0/1 通道", "index / highest index": "序号除以最大序号", "0/1": "0 或 1", "min-max": "按最小值与最大值缩放到 0–1",
               "log10 min-max": "取 log10 后缩放到 0–1"}
_LANDUSE_CN = {"1939_car_manufactory": "1939 年汽车厂", "1939_tank_1939_concrete_blocks_manufactory": "1939 年储罐与混凝土砌块厂",
               "1962_car_manufactory_expansion": "1962 年汽车厂扩建", "1991_texaco_warehouse": "1991 年 Texaco 仓库"}


def channel_cn(c):
    l = _CH.set_index("channel").layer[c]
    if c.endswith("_present"):
        return LAYER_CN[l] + "（有取值）"
    if l == "zone":
        return "Arup 分区：" + {"north": "North", "central": "Central", "texaco": "Texaco", "breach": "Dagenham Breach"}[c[5:]]
    if l == "d6_landuse":
        return "历史用地：" + _LANDUSE_CN.get(c[len(l) + 1:], c)
    return LAYER_CN[l]


TN = {"As": "砷", "Pb": "铅", "CN": "总氰化物", "BaP": "苯并(a)芘", "TPH": "石油烃", "asb_detected": "检出石棉",
      "lev_ge_medium": "污染等级≥中（达公园筛选值）", "lev_high": "污染等级=高（达商业筛选值）", "level": "污染等级"}
MN = {"site": "基准", "zone": "分区基线", "zone_infill": "分区×回填查表", "voronoi_1nn": "无图层最近邻 CA", "rule_ca": "规则型元胞自动机", "rf": "随机森林", "nca": "神经元胞自动机",
      "nca_layers": "神经元胞自动机（仅图层）", "nca_seeds": "神经元胞自动机（仅实测值）"}
MC = {"site": "#666666", "zone": "#f2a600", "zone_infill": "#b8860b", "voronoi_1nn": "#b36b00", "rule_ca": "#f47230", "rf": "#00b894", "nca": "#257de0", "nca_layers": "#9dc8f7", "nca_seeds": "#0e3d7e"}
ZN = {"North": "North", "Central": "Central", "Texaco": "Texaco", "Breach": "Dagenham Breach"}
VARIANTS = {"nca": (True, True), "nca_layers": (True, False), "nca_seeds": (False, True)}
VARIANT_CN = {"nca": "图层与实测值", "nca_layers": "仅图层", "nca_seeds": "仅实测值"}

# ---------------------------------------------------------------- settings
DEFAULTS = dict(
    scheme="random", repeats=3, split_seed=MAIN_SEED,           # cross-validation splits (01_dataset.py)
    locations=0,                                                 # training locations kept per split, 0 = all (as 10_fewer_locations_and_targets.py)
    layers=LAYERS, variants=["nca"], neighbour=True, targets=TARGETS,
    state=CFG["state"], proj=CFG["proj"], hidden=CFG["hidden"], steps=CFG["steps"], step_scale=CFG["step_scale"], lr=CFG["lr"], hide_frac=CFG["hide_frac"],
    weight_decay=CFG["weight_decay"], max_iter=CFG["max_iter"], patience=CFG["patience"], n_init=CFG["n_init"],
    train_seed=MAIN_SEED, rf=True, rf_trees=CFG["rf_trees"], rf_min_leaf=CFG["rf_min_leaf"], n_init_final=CFG["n_init_final"],
)
SETTING_CN = dict(scheme="划分方式", repeats="随机划分的轮数", split_seed="划分的随机种子", locations="训练所用的取样位置数",
                  layers="输入图层", variants="神经元胞自动机的输入", neighbour="邻域信息交换", targets="预测的指标", state="状态数", proj="图层投影维数", hidden="隐藏单元数",
                  steps="步数", step_scale="总步长幅值", lr="学习率", hide_frac="每次迭代隐藏的训练位置比例", weight_decay="权重衰减", max_iter="最多迭代次数", patience="验证集损失不再下降时继续的迭代",
                  n_init="每次划分的初始化次数", train_seed="训练的随机种子", rf="随机森林", rf_trees="随机森林的树数", rf_min_leaf="随机森林的最小叶节点",
                  n_init_final="全场模型的初始化次数")


def settings_of(S=None):
    out = dict(DEFAULTS)
    out.update(S or {})
    out["layers"] = [l for l in LAYERS if l in set(out["layers"])]            # keep the order of the main run
    out["targets"] = [t for t in TARGETS if t in set(out["targets"])]
    out["variants"] = [v for v in VARIANTS if v in set(out["variants"])] or ["nca"]
    if not out["layers"]:
        out["variants"] = [v for v in out["variants"] if v == "nca_seeds"] or ["nca_seeds"]
        out["rf"] = False
    return out


def differences(S):
    """Settings that differ from the main run of folder 10 (what is run - scheme, repeats, variants - is not counted)."""
    d = {}
    for k, v in S.items():
        if k in ("scheme", "repeats", "variants", "rf", "n_init_final"):
            continue
        if v != DEFAULTS[k]:
            d[k] = v
    return d


def describe(k, v):
    if k == "layers":
        return "、".join(LAYER_CN[l] for l in v) if len(v) < len(LAYERS) else "全部 15 个"
    if k == "targets":
        if len(v) >= NT:
            return "全部 8 项"
        if set(v) == {"lev_ge_medium", "lev_high"} and len(v) == 2:
            return "仅三档污染等级（含 ≥中［达公园筛选值］、=高［达商业筛选值］两道门槛）"
        if v == ["lev_ge_medium"]:
            return "仅是否达公园筛选值（污染等级≥中，1 项）"
        return "、".join(TN[t] for t in v)
    if k == "variants":
        return "、".join(VARIANT_CN[x] for x in v)
    if k == "scheme":
        return {"random": "随机 5 折", "block": "100 m 分块 5 折"}[v]
    if k == "locations":
        return "全部（每次划分 106–107 个）" if not v else "%d 个" % v
    if isinstance(v, bool):
        return "开" if v else "关"
    return str(v)


def cfg_of(S):
    return dict(CFG, state=S["state"], proj=S.get("proj", CFG["proj"]), hidden=S["hidden"], steps=S["steps"],
                step_scale=S.get("step_scale", CFG["step_scale"]), lr=S["lr"], hide_frac=S["hide_frac"],
                weight_decay=S["weight_decay"], max_iter=S["max_iter"], patience=S["patience"])


# ---------------------------------------------------------------- splits (as 01_dataset.py, with the seed as a setting)
_T = pd.read_csv(os.path.join(D_TRAIN, "data", "targets.csv"))
_BLOCK = pd.read_csv(os.path.join(D_TRAIN, "data", "splits.csv"), usecols=["cell_id", "block"]).drop_duplicates("cell_id").set_index("cell_id").block
CELL_IDS = _T.cell_id.to_numpy()


def make_splits(S):
    """The cross-validation splits of 01_dataset.py. With split_seed 20261208 these are exactly data/splits.csv."""
    from sklearn.model_selection import StratifiedKFold, GroupKFold
    warnings.filterwarnings("ignore", message="The least populated class")
    seed, T = S["split_seed"], _T
    strata = (T.zone + "_" + T.lev_ge_medium.astype(str)).to_numpy()
    out = []

    def roles(te, scheme, rep, fold):
        rest = np.setdiff1d(np.arange(len(T)), te)
        _, v = next(StratifiedKFold(5, shuffle=True, random_state=seed + 100 * rep + fold).split(rest, strata[rest]))
        val = np.sort(rest[v])
        fit = np.sort(np.setdiff1d(rest, val))
        out.append(dict(scheme=scheme, repeat=rep, fold=fold, fit=fit, val=val, test=np.sort(te)))

    if S["scheme"] == "random":
        for rep in range(1, S["repeats"] + 1):
            for fold, (_, te) in enumerate(StratifiedKFold(CFG["n_folds"], shuffle=True, random_state=seed + rep).split(T, strata), 1):
                roles(te, "random", rep, fold)
    else:
        # targets.csv keeps coordinates to 6 significant digits, which moves one location across a 100 m line;
        # the block labels are therefore read from data/splits.csv, where 01_dataset.py wrote them from full coordinates
        block = _BLOCK.loc[T.cell_id].to_numpy()
        for fold, (_, te) in enumerate(GroupKFold(CFG["n_folds"]).split(T, groups=block), 1):
            roles(te, "block", 1, fold)
    n = S["locations"]
    for sp in out:                              # lab switch: fewer training locations, test unchanged (part B of 10_fewer_locations_and_targets.py)
        train = np.sort(np.concatenate([sp["fit"], sp["val"]]))
        if not n or n >= len(train):
            continue
        g = np.random.default_rng([seed, zlib.crc32(("fewer holes|%d|%d|%d" % (n, sp["repeat"], sp["fold"])).encode())])   # mlcommon.rng_for
        sub = g.permutation(train)[:n]
        n_val = max(4, int(round(n * len(sp["val"]) / len(train))))
        sp["val"], sp["fit"], sp["fewer"] = np.sort(sub[:n_val]), np.sort(sub[n_val:]), n
    return out


# ---------------------------------------------------------------- worker side
_SITES = {}
_ORIG_LOSS = mc.loss_and_grad


def get_site(layers, neighbour):
    """Site of mlcommon, with two lab switches:
    layers     only the channels of these layers are kept in Site.X (the network and the random forest see the others not at all);
    neighbour  False sets the neighbour matrix to zero, as 08_no_neighbour.py does."""
    key = (tuple(layers), bool(neighbour))
    if key not in _SITES:
        s = Site()
        if list(layers) != LAYERS:
            keep = [i for i, c in enumerate(s.channels) if s.variable_of[c] in set(layers)]
            s.X = np.ascontiguousarray(s.X[:, keep])
            s.channels = [s.channels[i] for i in keep]
            s.rebuild_hazard_index()
        if not neighbour:
            s.switch_off_neighbours()
        _SITES[key] = s
    return _SITES[key]


def masked_loss(sel):
    """mlcommon.loss_and_grad restricted to the outcomes in `sel` (lab switch 'outcomes trained'): the other outcomes add
    nothing to the loss or the gradient. With all 8 selected the original function is used unchanged."""
    conc = np.where(sel[:NC])[0]
    binr = np.where(sel[NC:])[0]

    def loss_and_grad(O, Yz, rows, idx, n_cells, cs, want_grad=True, logit_base=None, dtype=np.float32):
        if len(idx) == 0:
            return (np.nan, np.nan, np.nan, None) if not want_grad else (0.0, 0.0, 0.0, np.zeros((n_cells, cs), dtype))
        o, y = O[rows[idx], :NT].astype(np.float64), Yz[idx]
        lc = lb = 0.0
        if len(conc):
            vc = np.isfinite(y[:, conc])
            d = np.where(vc, o[:, conc] - y[:, conc], 0.0)
            n_c = max(int(vc.sum()), 1)
            lc = float((d ** 2).sum() / n_c) if vc.any() else 0.0
        if len(binr):
            vb = np.isfinite(y[:, NC + binr])
            lb_off = np.zeros(len(binr), np.float64) if logit_base is None else np.asarray(logit_base, np.float64)[binr]
            pr = mc.sigmoid(o[:, NC + binr] + lb_off[None, :])
            yb = np.where(vb, y[:, NC + binr], 0.0)
            ce = -(yb * np.log(pr + 1e-12) + (1 - yb) * np.log(1 - pr + 1e-12))
            n_b = max(int(vb.sum()), 1)
            lb = float(np.where(vb, ce, 0.0).sum() / n_b) if vb.any() else 0.0
        if not want_grad:
            return lc + lb, lc, lb, None
        G = np.zeros((n_cells, cs), dtype)
        r = rows[idx][:, None]
        if len(conc) and vc.any():
            G[r, conc[None, :]] = (2 * d / n_c).astype(dtype)
        if len(binr) and vb.any():
            G[r, (NC + binr)[None, :]] = np.where(vb, (pr - yb) / n_b, 0.0).astype(dtype)
        return lc + lb, lc, lb, G
    return loss_and_grad


def prepare(S):
    """Settings that mlcommon reads from module level: the random seed and the loss."""
    mc.SEED = S["train_seed"]
    mc.loss_and_grad = _ORIG_LOSS if S["targets"] == TARGETS else masked_loss(np.array([t in S["targets"] for t in TARGETS]))
    return get_site(S["layers"], S["neighbour"])


def fit_task(S, key, fit, val, test, variant, init, fewer=0):
    """One fit of the neural CA: what 03_cross_validation.fit_one does (with fewer locations: 10_fewer_locations_and_targets.run)."""
    s = prepare(S)
    use_layers, use_seeds = VARIANTS[variant]
    train = np.sort(np.concatenate([fit, val]))
    sc = Scaler(s.Y, fit)
    Yz = sc.z(s.Y)
    t = time.time()
    tag = variant if not fewer else "%s fewer %d" % (variant, fewer)
    model, curve, best_iter, _ = train_nca(s, Yz, fit, val, tuple(key) + (tag, init), cfg=cfg_of(S), use_layers=use_layers, use_seeds=use_seeds, scaler=sc)
    pred = predict_nca(s, model, Yz, train, sc, use_layers, use_seeds)
    map_dec = pred[:, [JM, JA]].copy() if key[0] == "random" else None
    return dict(kind="fit", key=tuple(key), variant=variant, init=init, best_iter=int(best_iter), iterations_run=int(curve.iteration.max()),
                val_loss=float(curve.loc[curve.iteration == best_iter, "loss_val"].iloc[0]), seconds=time.time() - t,
                pred=pred[s.loc_rows[test]], map_dec=map_dec, params={k: v.copy() for k, v in model.p.items()}, mu=sc.mu, sd=sc.sd, logit_base=sc.logit_base,
                curve=curve[["iteration", "loss_hidden", "loss_val"]].to_numpy().tolist())


def rf_task(S, key, train, test, final=False, fewer=0):
    """Random forest on the layer values of a cell (03_cross_validation.main; 06_final_maps.main when final)."""
    from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
    s = get_site(S["layers"], True)
    t = time.time()
    Xtr = s.X[s.loc_rows[train]]
    Xte = s.X if final else s.X[s.loc_rows[test]]
    out = np.full((len(Xte), NT), np.nan)
    want_map = (not final) and (key[0] == "random") and ("lev_ge_medium" in S["targets"])
    map_dec = np.full((s.n, 2), np.nan) if want_map else None
    for j, tg in enumerate(TARGETS):
        if tg not in S["targets"]:
            continue
        if final:
            seed = S["train_seed"] + j
        else:
            seed = S["train_seed"] + 100000 * fewer + 1000 * key[1] + 10 * key[2] + j + (500 if key[0] == "block" else 0)
        if j < NC:
            out[:, j] = RandomForestRegressor(S["rf_trees"], min_samples_leaf=S["rf_min_leaf"], random_state=seed, n_jobs=1).fit(Xtr, s.Y[train, j]).predict(Xte)
        elif len(np.unique(s.Y[train, j])) < 2:
            out[:, j] = s.Y[train[0], j]                         # one class only among the training locations
            if want_map and j in (JM, JA):
                map_dec[:, 0 if j == JM else 1] = s.Y[train[0], j]
        else:
            clf = RandomForestClassifier(S["rf_trees"], min_samples_leaf=S["rf_min_leaf"], random_state=seed, n_jobs=1).fit(Xtr, s.Y[train, j])
            out[:, j] = clf.predict_proba(Xte)[:, 1]
            if want_map and j in (JM, JA):
                map_dec[:, 0 if j == JM else 1] = clf.predict_proba(s.X)[:, 1]
    return dict(kind="rf_final" if final else "rf", key=tuple(key), pred=out, map_dec=map_dec, seconds=time.time() - t)


def _model(S, s, params, mu, sd, logit_base=None):
    m = mc.NCA(s.X.shape[1], cfg_of(S), np.random.default_rng(0))
    m.p = params
    sc = Scaler.__new__(Scaler)
    sc.mu, sc.sd = mu, sd
    sc.logit_base = np.zeros(NT - NC, np.float64) if logit_base is None else logit_base
    return m, sc


def importance_task(S, key, train, test, variant, nets, K=5):
    """Layer shuffling at the test locations, as 05_importance.py: importance = score with the layer shuffled - score intact."""
    s = prepare(S)
    use_layers, use_seeds = VARIANTS[variant]
    models = [_model(S, s, n["params"], n["mu"], n["sd"], n.get("logit_base")) for n in nets]
    te_rows = s.loc_rows[test]
    truth = s.Y[test]
    layer_of = np.array([s.variable_of[c] for c in s.channels])
    layers = list(dict.fromkeys(layer_of))
    cols_of = {l: np.where(layer_of == l)[0] for l in layers}

    def predict(X):
        return np.mean([predict_nca(s, m, sc.z(s.Y), train, sc, use_layers, use_seeds, X=X)[te_rows] for m, sc in models], 0)

    base = scores(predict(s.X), truth)
    rows = []
    for l in layers:
        acc = {k: 0.0 for k in base}
        for k in range(K):
            perm = mc.rng_for("perm", l, k).permutation(s.n)
            X = s.X.copy()
            X[:, cols_of[l]] = s.X[perm][:, cols_of[l]]
            sc_ = scores(predict(X), truth)
            for o in acc:
                acc[o] += (sc_[o] - base[o]) / K
        rows.append(dict(scheme=key[0], repeat=key[1], fold=key[2], method=variant, layer=l, **acc))
    return dict(kind="importance", key=tuple(key), rows=rows)


def final_task(S, init, iters, locs, variant):
    """One fit of the whole-site model on the training locations, as 06_final_maps.fit_final."""
    s = prepare(S)
    use_layers, use_seeds = VARIANTS[variant]
    sc = Scaler(s.Y, locs)
    Yz = sc.z(s.Y)
    t = time.time()
    model, curve, _, _ = train_nca(s, Yz, locs, None, ("final", init), cfg=cfg_of(S), use_layers=use_layers, use_seeds=use_seeds, fixed_iters=iters, scaler=sc)
    pred = predict_nca(s, model, Yz, locs, sc, use_layers, use_seeds)
    trace = np.stack(predict_nca(s, model, Yz, locs, sc, use_layers, use_seeds, trace=True)).astype(np.float32) if init == 1 else None
    return dict(kind="final", init=init, pred=pred, trace=trace, params={k: v.copy() for k, v in model.p.items()}, mu=sc.mu, sd=sc.sd, logit_base=sc.logit_base,
                curve=curve[["iteration", "loss_hidden"]].to_numpy().tolist(), seconds=time.time() - t)


# ---------------------------------------------------------------- running tasks in parallel
WORKERS = None          # processes in parallel; set lower by lab_server.py after running out of memory


def n_workers():
    c = os.cpu_count() or 4
    return WORKERS or (max(1, c) if c <= 2 else max(2, c - 1) if c <= 4 else min(20, c - 2))


def run_tasks(tasks, progress=None, workers=None):
    """tasks: list of (function, args). progress(done, total, result) is called in the main process as results arrive."""
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor, as_completed
    out = []
    if not tasks:
        return out
    ex = ProcessPoolExecutor(workers or min(n_workers(), len(tasks)), mp_context=mp.get_context("spawn"))
    try:
        futs = [ex.submit(f, *a) for f, a in tasks]
        for i, fu in enumerate(as_completed(futs), 1):
            r = fu.result()
            out.append(r)
            if progress:
                progress(i, len(tasks), r)
    except BaseException:
        ex.shutdown(wait=False, cancel_futures=True)
        for p in list((getattr(ex, "_processes", None) or {}).values()):   # stop running workers at once, releasing their memory
            try:
                p.terminate()
            except Exception:
                pass
        raise
    ex.shutdown()
    return out


def is_memory_error(e):
    """Out of memory here or in a worker: numpy's 'Unable to allocate', a worker that died, or a full Windows paging file."""
    from concurrent.futures.process import BrokenProcessPool
    if isinstance(e, (MemoryError, BrokenProcessPool)):
        return True
    t = str(e)
    return getattr(e, "winerror", None) == 1455 or any(x in t for x in ("Unable to allocate", "paging file", "页面文件"))


def save_failure(S, trace, workers, attempts):
    """A run that did not finish: lab/runs/<time>_未完成/error.txt with the settings and the full error (not listed in index.csv)."""
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    d = os.path.join(RUNS, stamp + "_未完成")
    os.makedirs(d, exist_ok=True)
    mem = ""
    try:
        import psutil
        vm = psutil.virtual_memory()
        mem = "可用内存 %.1f GB，共 %.1f GB" % (vm.available / 2 ** 30, vm.total / 2 ** 30)
    except Exception:
        pass
    with open(os.path.join(d, "error.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("时间：%s\n尝试次数：%d；最后一次同时运行的进程：%d\n%s\n\n设置：\n%s\n\n报错：\n%s" % (
            datetime.datetime.now().isoformat(timespec="seconds"), attempts, workers, mem,
            json.dumps(S, ensure_ascii=False, indent=1, default=_json_default), trace))
    return "runs/" + os.path.basename(d)


def describe_result(r):
    if r["kind"] == "fit":
        k = r["key"]
        return "%s 第 %d 轮第 %d 折，%s（%s），初始化 %d：保留第 %d 次迭代，验证集损失 %.3f，运行 %d 次迭代，用时 %.0f 秒" % (
            "随机划分" if k[0] == "random" else "分块划分", k[1], k[2], MN["nca"], VARIANT_CN[r["variant"]], r["init"], r["best_iter"], r["val_loss"], r["iterations_run"], r["seconds"])
    if r["kind"] == "rf":
        k = r["key"]
        return "%s 第 %d 轮第 %d 折，随机森林：用时 %.0f 秒" % ("随机划分" if k[0] == "random" else "分块划分", k[1], k[2], r["seconds"])
    if r["kind"] == "importance":
        k = r["key"]
        return "第 %d 轮第 %d 折：%d 个图层各随机置换 5 次" % (k[1], k[2], len(r["rows"]))
    if r["kind"] == "final":
        return "全场模型，初始化 %d：训练完成，用时 %.0f 秒" % (r["init"], r["seconds"])
    if r["kind"] == "rf_final":
        return "全场随机森林：用时 %.0f 秒" % r["seconds"]
    return r["kind"]


# ---------------------------------------------------------------- scoring (as 04_scores.py)
def r6(a):
    """Round to 6 significant digits, as write_csv('%.6g') does before 04_scores.py reads the predictions."""
    a = np.asarray(a, float)
    out = np.full(a.shape, np.nan)
    ok = np.isfinite(a)
    out[ok] = [float("%.6g" % v) for v in a[ok]]
    return out


def score_rows(targets):
    rows = [t for t in CONT if t in targets] + (["asb_detected"] if "asb_detected" in targets else [])
    if "lev_ge_medium" in targets and "lev_high" in targets:
        rows.append("level")
    else:
        rows += [t for t in ("lev_ge_medium", "lev_high") if t in targets]
    return rows


_SITE0 = None


def site0():
    global _SITE0
    if _SITE0 is None:
        _SITE0 = Site()
    return _SITE0


def _fill_missing(p, site_value):
    bad = ~np.isfinite(p)
    if bad.any():
        p = p.copy()
        p[bad] = np.broadcast_to(site_value, p.shape)[bad]
    return p


def run_experiment(S, progress=None, importance=False, with_nca=True):
    """Cross-validation with the given settings. Returns a dict with the splits, predictions, scores and fitted models.
    with_nca=False runs the reference methods only (zone baseline, rule-based CA, random forest)."""
    S = settings_of(S)
    variants = S["variants"] if with_nca else []
    t0 = time.time()
    s = site0()
    splits = make_splits(S)
    tasks = []
    for sp in splits:
        key = (sp["scheme"], sp["repeat"], sp["fold"])
        for v in variants:
            for i in range(1, S["n_init"] + 1):
                tasks.append((fit_task, (S, key, sp["fit"], sp["val"], sp["test"], v, i, sp.get("fewer", 0))))
    if S["rf"]:
        for sp in splits:
            tasks.append((rf_task, (S, (sp["scheme"], sp["repeat"], sp["fold"]), np.sort(np.concatenate([sp["fit"], sp["val"]])), sp["test"], False, sp.get("fewer", 0))))
    res = run_tasks(tasks, progress)
    fits = [r for r in res if r["kind"] == "fit"]
    rfs = {r["key"]: r for r in res if r["kind"] == "rf"}
    sel = np.array([t in S["targets"] for t in TARGETS])
    preds, notes = [], []
    want_fmaps = (S["scheme"] == "random") and ("lev_ge_medium" in S["targets"])
    fm_methods = ["zone", "zone_infill", "voronoi_1nn", "rule_ca"] + (["rf"] if S["rf"] else []) + list(variants)
    fold_maps = {m: np.zeros((len(splits), s.n, 2), dtype=np.float64) for m in fm_methods} if want_fmaps else None
    for idx_sp, sp in enumerate(splits):
        key = (sp["scheme"], sp["repeat"], sp["fold"])
        train, test = np.sort(np.concatenate([sp["fit"], sp["val"]])), sp["test"]
        sv = predict_site(s, train)[0]
        P = {"site": predict_site(s, train)[s.loc_rows[test]]}
        zf = predict_zone(s, train) if len(train) else np.full((s.n, NT), np.nan)
        z = zf[s.loc_rows[test]]
        if not np.isfinite(z).all():
            notes.append("%s：有分区无训练位置，该分区取全场值。" % str(key))
        P["zone"] = _fill_missing(z, sv)
        zif = predict_zone_infill(s, train) if len(train) else np.full((s.n, NT), np.nan)
        P["zone_infill"] = _fill_missing(zif[s.loc_rows[test]], sv)
        v1f = predict_voronoi_1nn(s, train) if len(train) else np.full((s.n, NT), np.nan)
        P["voronoi_1nn"] = _fill_missing(v1f[s.loc_rows[test]], sv)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            rcf = predict_rule_ca(s, train) if len(train) else np.full((s.n, NT), np.nan)
        rc = rcf[s.loc_rows[test]]
        if not np.isfinite(rc).all():
            notes.append("%s：规则型元胞自动机有元胞无记录（所在分区无训练位置），取全场值。" % str(key))
        P["rule_ca"] = _fill_missing(rc, sv)
        if S["rf"]:
            P["rf"] = rfs[key]["pred"]
        v_maps = {}
        for v in variants:
            rr = sorted([r for r in fits if r["key"] == key and r["variant"] == v], key=lambda r: r["init"])
            P[v] = np.mean([r["pred"] for r in rr], 0)
            if want_fmaps:
                v_maps[v] = np.mean([r["map_dec"] for r in rr], 0)
        if want_fmaps:
            raw_fm = {
                "zone": zf[:, [JM, JA]],
                "zone_infill": zif[:, [JM, JA]],
                "voronoi_1nn": v1f[:, [JM, JA]],
                "rule_ca": rcf[:, [JM, JA]],
            }
            if S["rf"]:
                raw_fm["rf"] = rfs[key]["map_dec"]
            raw_fm.update(v_maps)
            for m_fm, arr_fm in raw_fm.items():
                c0 = np.where(np.isfinite(arr_fm[:, 0]), arr_fm[:, 0], sv[JM])
                c1 = np.where(np.isfinite(arr_fm[:, 1]), arr_fm[:, 1], sv[JA])
                fold_maps[m_fm][idx_sp, :, 0] = r6(c0)
                fold_maps[m_fm][idx_sp, :, 1] = r6(c1)
        for m, p in P.items():
            p = r6(p)
            p[:, ~sel] = np.nan
            d = pd.DataFrame(p, columns=["pred_" + t for t in TARGETS])
            d.insert(0, "method", m)
            d.insert(0, "cell_id", CELL_IDS[test])
            d.insert(0, "loc", test)
            for name, val in zip(("fold", "repeat", "scheme"), key[::-1]):
                d.insert(0, name, val)
            preds.append(d)
    P = pd.concat(preds, ignore_index=True)
    by_split, summary = summarise(P, S)
    fit_table = pd.DataFrame(columns=["scheme", "repeat", "fold", "variant", "init", "best_iteration", "loss_val_at_best", "iterations_run", "seconds"]) if not fits else pd.DataFrame([dict(scheme=r["key"][0], repeat=r["key"][1], fold=r["key"][2], variant=r["variant"], init=r["init"], best_iteration=r["best_iter"],
                                   loss_val_at_best=r["val_loss"], iterations_run=r["iterations_run"], seconds=round(r["seconds"], 1)) for r in fits])
    out = dict(settings=S, splits=splits, predictions=P, by_split=by_split, summary=summary, fits=fit_table, notes=notes,
               fold_maps=fold_maps,
               models={(r["key"], r["variant"], r["init"]): dict(params=r["params"], mu=r["mu"], sd=r["sd"], logit_base=r["logit_base"]) for r in fits},
               curves={(r["key"], r["variant"], r["init"]): r["curve"] for r in fits}, seconds=time.time() - t0)
    out["pairs"] = pairs(by_split)
    out["auc"] = auc_table(P)
    out["need"] = need_table(P) if "lev_ge_medium" in S["targets"] else None
    if importance:
        out["importance"] = run_importance(out, progress)
    return out


def summarise(P, S):
    truth = site0().Y
    rows = []
    srows = score_rows(S["targets"])
    for (sc, rep, fold, m), d in P.groupby(["scheme", "repeat", "fold", "method"], sort=False):
        pr, tr = d[["pred_" + t for t in TARGETS]].to_numpy(), truth[d["loc"].to_numpy()]
        with np.errstate(invalid="ignore"):
            s = scores(pr, tr)
        for k in srows:
            rows.append(dict(scheme=sc, repeat=rep, fold=fold, method=m, outcome=k, n_test=len(d), score=s[k],
                             rmse_log10=float(np.sqrt(((pr[:, CONT.index(k)] - tr[:, CONT.index(k)]) ** 2).mean())) if k in CONT else np.nan))
    B = pd.DataFrame(rows)
    idx = ["scheme", "repeat", "fold", "outcome"]
    ref = B[B.method == "site"].set_index(idx).score
    B["score_site"] = ref.reindex(pd.MultiIndex.from_frame(B[idx])).to_numpy()
    B["skill"] = 1 - B.score / B.score_site
    rref = B[B.method == "site"].set_index(idx).rmse_log10
    B["rmse_site"] = rref.reindex(pd.MultiIndex.from_frame(B[idx])).to_numpy()
    summ = B.groupby(["scheme", "method", "outcome"], sort=False).agg(
        splits=("skill", "size"), score_mean=("score", "mean"), score_site_mean=("score_site", "mean"), rmse_log10_mean=("rmse_log10", "mean"),
        rmse_site_mean=("rmse_site", "mean"), skill_mean=("skill", "mean"), skill_min=("skill", "min"), skill_max=("skill", "max"),
        splits_better_than_site=("skill", lambda x: int((x > 0).sum()))).reset_index()
    summ["skill_pooled"] = 1 - summ.score_mean / summ.score_site_mean
    summ["rmse_skill_pooled"] = 1 - summ.rmse_log10_mean / summ.rmse_site_mean
    return B, summ


def pairs(B):
    rows = []
    for sc, d in B.groupby("scheme"):
        w = d.pivot_table(index=["repeat", "fold", "outcome"], columns="method", values="score")
        for a in [m for m in ("nca", "nca_layers", "nca_seeds", "rf") if m in w.columns]:
            for b in [m for m in w.columns if m != a]:
                for k in dict.fromkeys(B.outcome):
                    diff = (w[a] - w[b]).xs(k, level="outcome")
                    rows.append(dict(scheme=sc, method=a, against=b, outcome=k, splits=len(diff), splits_where_method_is_better=int((diff < 0).sum()),
                                     splits_where_other_is_better=int((diff > 0).sum()), mean_difference_in_score=diff.mean()))
    return pd.DataFrame(rows)


def auc_table(P):
    from sklearn.metrics import roc_auc_score
    truth = site0().Y
    rows = []
    for (sc, rep, fold, m), d in P.groupby(["scheme", "repeat", "fold", "method"], sort=False):
        tr = truth[d["loc"].to_numpy()]
        for t in ("lev_ge_medium", "asb_detected"):
            j = TARGETS.index(t)
            pr = d["pred_" + t].to_numpy()
            ok = np.isfinite(pr).all() and np.ptp(pr) > 0 and np.ptp(tr[:, j]) > 0
            rows.append(dict(scheme=sc, repeat=rep, fold=fold, method=m, outcome=t, auc=roc_auc_score(tr[:, j], pr) if ok else np.nan))
    return pd.DataFrame(rows).groupby(["scheme", "method", "outcome"], sort=False).auc.mean().reset_index()


def need_table(P):
    """Measures of 'needs treatment' (level medium or high) used in 10_fewer_locations_and_targets.py, per method on the random splits:
    error reduction of the Brier score (mean over splits), AUC (mean over splits with both classes), and the share of locations
    treated without need when at least 90 % or 80 % of the locations that need treatment are caught (leak-free out-of-fold calibration)."""
    from sklearn.metrics import roc_auc_score
    truth = site0().Y
    j = TARGETS.index("lev_ge_medium")
    PR = P[P.scheme == "random"]
    if not len(PR):
        return None
    brier = {}
    for (rep, fold, m), d in PR.groupby(["repeat", "fold", "method"], sort=False):
        y, p = truth[d["loc"].to_numpy(), j], d["pred_lev_ge_medium"].to_numpy()
        brier[(rep, fold, m)] = float(((p - y) ** 2).mean())
    rows = []
    for m in [m for m in dict.fromkeys(PR.method) if m != "site"]:
        d = PR[PR.method == m]
        if d["pred_lev_ge_medium"].isna().all():
            continue
        er, au = [], []
        for (rep, fold), e in d.groupby(["repeat", "fold"], sort=False):
            y, p = truth[e["loc"].to_numpy(), j], e["pred_lev_ge_medium"].to_numpy()
            er.append(1 - brier[(rep, fold, m)] / brier[(rep, fold, "site")])
            if len(np.unique(y)) == 2 and len(np.unique(p)) > 1:
                au.append(roc_auc_score(y, p))
        y, p = truth[d["loc"].to_numpy(), j], d["pred_lev_ge_medium"].to_numpy()
        row = dict(method=m, splits=len(er), need_error_reduction=float(np.mean(er)), need_auc=float(np.mean(au)) if au else np.nan, splits_with_auc=len(au))
        folds_m = [(int(rp), int(fl), truth[e["loc"].to_numpy(), j], e["pred_lev_ge_medium"].to_numpy()) for (rp, fl), e in d.groupby(["repeat", "fold"], sort=True)]
        for c in (0.9, 0.8):
            fps = []
            for rp_i, fl_k, y_te, p_te in folds_m:
                y_cal = np.concatenate([x[2] for x in folds_m if x[0] == rp_i and x[1] != fl_k])
                p_cal = np.concatenate([x[3] for x in folds_m if x[0] == rp_i and x[1] != fl_k])
                tau = cut_for(p_cal, y_cal, c) if (y_cal == 1).any() else 0.5
                if (y_te == 0).any():
                    fps.append(float((p_te[y_te == 0] >= tau).mean()))
            row["treated_without_need_catch_%d" % (c * 100)] = float(np.mean(fps)) if fps else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def run_importance(res, progress=None):
    S = res["settings"]
    tasks = []
    for sp in res["splits"]:
        if sp["scheme"] != "random":
            continue
        key = (sp["scheme"], sp["repeat"], sp["fold"])
        train = np.sort(np.concatenate([sp["fit"], sp["val"]]))
        for v in [v for v in S["variants"] if v != "nca_seeds"]:
            nets = [res["models"][(key, v, i)] for i in range(1, S["n_init"] + 1)]
            tasks.append((importance_task, (S, key, train, sp["test"], v, nets)))
    rows = [x for r in run_tasks(tasks, progress) for x in r["rows"]]
    if not rows:
        return None
    R = pd.DataFrame(rows).sort_values(["repeat", "fold"], kind="mergesort")
    outs = [o for o in score_rows(S["targets"])]
    out = R.groupby(["method", "layer"], sort=False)[outs].mean().reset_index()
    wins = R.groupby(["method", "layer"], sort=False)[outs].agg(lambda x: int((x > 0).sum())).reset_index()
    return out.merge(wins, on=["method", "layer"], suffixes=("", "_splits_positive"))


# ---------------------------------------------------------------- whole-site model and maps (as 06_final_maps.py)
def final_iterations(res):
    f = res["fits"]
    f = f[(f.scheme == "random") & (f.variant == res["settings"]["variants"][0])] if len(f) else f
    return max(20, int(f.best_iteration.median())) if len(f) else 80


def run_final(S, iters, progress=None):
    S = settings_of(S)
    s = site0()
    locs = np.arange(len(_T))
    if S["locations"] and S["locations"] < len(locs):         # lab switch: the same number of locations, drawn from all 133
        g = np.random.default_rng([S["split_seed"], zlib.crc32(("fewer holes|final|%d" % S["locations"]).encode())])
        locs = np.sort(g.permutation(locs)[:S["locations"]])
    v = S["variants"][0]
    tasks = [(final_task, (S, i, iters, locs, v)) for i in range(1, S["n_init_final"] + 1)]
    if S["rf"]:
        tasks.append((rf_task, (S, ("final",), locs, None, True)))
    res = run_tasks(tasks, progress)
    fin = sorted([r for r in res if r["kind"] == "final"], key=lambda r: r["init"])
    sel = np.array([t in S["targets"] for t in TARGETS])
    sv = predict_site(s, locs)[0]
    maps = {
        "zone": _fill_missing(predict_zone(s, locs), sv),
        "zone_infill": _fill_missing(predict_zone_infill(s, locs), sv),
        "voronoi_1nn": _fill_missing(predict_voronoi_1nn(s, locs), sv),
    }
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rc_pred, n_steps, hist = predict_rule_ca(s, locs, cfg=cfg_of(S), return_steps=True)
        maps["rule_ca"] = _fill_missing(rc_pred, sv)
    if S["rf"]:
        maps["rf"] = [r for r in res if r["kind"] == "rf_final"][0]["pred"]
    maps["nca"] = np.mean([r["pred"] for r in fin], 0)
    spread = np.std([r["pred"] for r in fin], 0)
    for m in maps:
        maps[m] = maps[m].copy()
        for j in range(NT):
            ok_obs = np.isfinite(s.Y[locs, j])
            maps[m][s.loc_rows[locs[ok_obs]], j] = s.Y[locs[ok_obs], j]   # sampled cells carry the measured value (06_final_maps.py)
        maps[m][:, ~sel] = np.nan
    return dict(settings=S, iters=iters, locs=locs, maps=maps, spread=spread, trace=fin[0]["trace"], rule_hist=np.stack(hist).astype(np.float32), rule_steps=n_steps,
                models=[dict(params=r["params"], mu=r["mu"], sd=r["sd"], logit_base=r["logit_base"]) for r in fin], curves=[r["curve"] for r in fin], variant=v)


# ---------------------------------------------------------------- remediation decision (as 09_decision.py)
PER_CELL_M3, CELL_HA = 15.0, 25.0 / 10000.0
DEF_CN = {"park": "定义一：污染等级为中或高", "park_asb": "定义二：污染等级为中或高，或检出石棉"}


def need_of(definition):
    T = _T
    return (T.lev_ge_medium if definition == "park" else ((T.lev_ge_medium == 1) | (T.asb_detected == 1)).astype(int)).to_numpy()


def prob(lev, asb, definition):
    lev = np.asarray(lev, float)
    return 1 - (1 - lev) * (1 - np.asarray(asb, float)) if definition == "park_asb" else lev


def cut_for(p, y, c):
    cuts = np.unique(np.concatenate([np.asarray(p, float), [0.0]]))[::-1]
    ok = [t for t in cuts if (p[y == 1] >= t).mean() >= c - 1e-12]
    return float(ok[0]) if ok else 0.0


def _extract_fold_maps(fold_maps):
    if isinstance(fold_maps, dict) and "fold_maps" in fold_maps:
        return fold_maps["fold_maps"]
    return fold_maps


def _fold_decision_eval(d_m, need, fm_m, un_mask, need_samp, n_soil, definition, method, target_c, manual_cut=None):
    fold_records = []
    for idx_f, ((rep, fold), g) in enumerate(d_m.groupby(["repeat", "fold"], sort=True)):
        yv = need[g["loc"].to_numpy()].astype(float)
        pv = prob(g.pred_lev_ge_medium, g.pred_asb_detected, definition)
        ok = np.isfinite(yv) & np.isfinite(pv)
        pm_un_f = prob(fm_m[idx_f, un_mask, 0].astype(np.float64), fm_m[idx_f, un_mask, 1].astype(np.float64), definition)
        fold_records.append((int(rep), int(fold), yv[ok], pv[ok], pm_un_f))

    y_all = np.concatenate([x[2] for x in fold_records])
    if manual_cut is not None:
        taus = [float(manual_cut)] * len(fold_records)
        treats = [x[3] >= float(manual_cut) for x in fold_records]
    elif target_c is None:
        taus = [0.5] * len(fold_records)
        treats = [x[3] >= 0.5 for x in fold_records]
    else:
        taus, treats = [], []
        for rep_i, fold_k, y_te, p_te, _ in fold_records:
            cal_y = [x[2] for x in fold_records if x[0] == rep_i and x[1] != fold_k]
            cal_p = [x[3] for x in fold_records if x[0] == rep_i and x[1] != fold_k]
            y_cal = np.concatenate(cal_y) if cal_y else y_te
            p_cal = np.concatenate(cal_p) if cal_p else p_te
            tau = float(cut_for(p_cal, y_cal, target_c)) if (y_cal == 1).any() else 0.5
            taus.append(tau)
            treats.append(p_te >= tau)

    treat_all = np.concatenate(treats)
    from decimal import Decimal, ROUND_HALF_UP
    cells_per_split = [int((rec[4] >= tau_f).sum()) + need_samp for rec, tau_f in zip(fold_records, taus)]
    cells_sum = int(sum(cells_per_split))
    n_sp = len(cells_per_split)
    cells_mean = cells_sum / float(n_sp)
    med_cells = float(np.median(cells_per_split))
    row = dict(
        definition=definition,
        method=method,
        catch_at_least=target_c if isinstance(target_c, float) else np.nan,
        cut_off=round(float(np.mean(taus)), 4),
        test_predictions=len(y_all),
        need_treatment=int((y_all == 1).sum()),
        share_caught=round(float(treat_all[y_all == 1].mean()), 3) if (y_all == 1).any() else np.nan,
        missed=int((~treat_all[y_all == 1]).sum()),
        share_treated_without_need=round(float(treat_all[y_all == 0].mean()), 3) if (y_all == 0).any() else np.nan,
        share_of_locations_treated=round(float(treat_all.mean()), 3),
        site_cells_treated=int(round(cells_mean)),
        site_ha_treated=float((Decimal(cells_sum) / Decimal(400 * n_sp)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        site_ha_median=float((Decimal(str(med_cells)) / Decimal(400)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        site_ha_min=float((Decimal(int(min(cells_per_split))) / Decimal(400)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        site_ha_max=float((Decimal(int(max(cells_per_split))) / Decimal(400)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        min_m3=int(min(cells_per_split) * int(PER_CELL_M3)),
        max_m3=int(max(cells_per_split) * int(PER_CELL_M3)),
        site_share_of_soil=round(cells_mean / n_soil, 3),
        cover_soil_m3=int(round(cells_mean * PER_CELL_M3)),
    )
    return row, fold_records, taus, treats


def decision(P, fold_maps, definition, catch=(1.0, 0.9, 0.8), cut=None):
    """Fold-paired out-of-fold remediation cover evaluation matching 09_decision.py."""
    fm = _extract_fold_maps(fold_maps)
    if fm is None:
        return pd.DataFrame()
    s = site0()
    soil = s.soil
    n_soil = int(soil.sum())
    un_mask = soil & (s.cells.sampled.to_numpy() == 0)
    samp = np.where(soil & (s.cells.sampled.to_numpy() == 1))[0]
    need = need_of(definition)
    loc_of_row = {r: k for k, r in enumerate(s.loc_rows)}
    need_samp = int(sum(need[loc_of_row[r]] for r in samp))
    PR = P[P.scheme == "random"]
    if not len(PR) or (definition == "park_asb" and PR["pred_asb_detected"].isna().all()):
        return pd.DataFrame()
    rows = []
    cand = ("zone", "zone_infill", "voronoi_1nn", "rule_ca", "rf", "nca", "nca_layers", "nca_seeds")
    for m in [m for m in cand if m in fm]:
        d_m = PR[PR.method == m]
        if not len(d_m) or d_m["pred_lev_ge_medium"].isna().all():
            continue
        targets = ["manual"] if cut is not None else ([None] if m == "voronoi_1nn" else list(catch))
        for c in targets:
            row, _, _, _ = _fold_decision_eval(
                d_m, need, fm[m], un_mask, need_samp, n_soil, definition, m,
                c if isinstance(c, float) else None, manual_cut=cut if c == "manual" else None
            )
            rows.append(row)
    return pd.DataFrame(rows)


def tradeoff(P, fold_maps, definition, method):
    """Fold-paired OOF recall vs 15-split mean cover area (and min/max split range) across target recall levels."""
    fm = _extract_fold_maps(fold_maps)
    s = site0()
    soil = s.soil
    n_soil = int(soil.sum())
    un_mask = soil & (s.cells.sampled.to_numpy() == 0)
    samp = np.where(soil & (s.cells.sampled.to_numpy() == 1))[0]
    need = need_of(definition)
    loc_of_row = {r: k for k, r in enumerate(s.loc_rows)}
    need_samp = int(sum(need[loc_of_row[r]] for r in samp))
    d_m = P[(P.scheme == "random") & (P.method == method)]
    out = []
    for c in (0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.0):
        row, _, _, _ = _fold_decision_eval(d_m, need, fm[method], un_mask, need_samp, n_soil, definition, method, float(c))
        out.append((row["share_caught"], row["site_ha_treated"], row["site_ha_min"], row["site_ha_max"]))
    return np.array(out, dtype=float)


# ---------------------------------------------------------------- reference: the main run of folder 10
def main_reference(scheme, splits_run):
    """Summary of the main run on the same splits, recomputed from 04_scores_by_split.csv (all 3 random repeats: 04_scores_summary.csv)."""
    B = pd.read_csv(os.path.join(D_TRAIN, "checks", "04_scores_by_split.csv"))
    keys = {(sp["scheme"], sp["repeat"], sp["fold"]) for sp in splits_run}
    B = B[[(a, b, c) in keys for a, b, c in zip(B.scheme, B.repeat, B.fold)]]
    return B.groupby(["scheme", "method", "outcome"], sort=False).agg(splits=("skill", "size"), skill_mean=("skill", "mean"), skill_min=("skill", "min"),
                                                                      skill_max=("skill", "max"), splits_better_than_site=("skill", lambda x: int((x > 0).sum()))).reset_index()


# ---------------------------------------------------------------- checks of the premise and the fill history (folder 09)
def nearest_pairs_test(n_shuffles=5000):
    """Difference between two results by scale and the permutation test of 09_数据清洗与图层/scripts/03_clean.py (2020 investigation)."""
    P = pd.read_csv(os.path.join(D_LAYERS, "data", "cells_clean.csv"))
    T = pd.read_csv(os.path.join(D_LAYERS, "data", "samples_clean.csv"))
    MG = T[T.strata == "MG"].copy()
    xy = P[["easting", "northing"]].to_numpy()
    dist = np.hypot(xy[:, None, 0] - xy[None, :, 0], xy[:, None, 1] - xy[None, :, 1])
    same = P.zone.to_numpy()[:, None] == P.zone.to_numpy()[None, :]
    iu = np.triu_indices(len(P), 1)
    rows = []
    for n_key, key in enumerate(("As", "Pb", "BaP", "CN", "TPH")):
        rng = np.random.default_rng([20261208, n_key])
        r = dict(variable=key)
        w = []
        for h, m in MG.dropna(subset=[key]).groupby("hole_id"):
            v = np.log10(m[key].to_numpy())
            if len(v) > 1:
                w += [abs(v[i] - v[j]) for i in range(len(v)) for j in range(i + 1, len(v))]
        r["same_hole_two_depths"], r["n_same_hole"] = float(np.median(w)), len(w)
        lv = np.log10(P[key].to_numpy())
        okv = ~np.isnan(lv)
        dd = np.abs(lv[:, None] - lv[None, :])
        dmask = np.where(same & okv[:, None] & okv[None, :], dist, np.inf)
        np.fill_diagonal(dmask, np.inf)
        nn = dmask.argmin(1)
        has = np.isfinite(dmask.min(1))
        pi = np.array(sorted({tuple(sorted((i, int(nn[i])))) for i in np.where(has)[0]}))
        obs = float(np.median(dd[pi[:, 0], pi[:, 1]]))
        r["nearest_location_same_zone"], r["n_nearest"] = obs, len(pi)
        r["nearest_distance_median_m"] = float(np.median(dist[pi[:, 0], pi[:, 1]]))
        valid = okv[iu[0]] & okv[iu[1]]
        sz = same[iu] & valid
        r["any_two_locations_same_zone"], r["n_same_zone"] = float(np.median(dd[iu][sz])), int(sz.sum())
        dz = (~same[iu]) & valid
        r["two_locations_different_zones"] = float(np.median(dd[iu][dz]))
        cnt = 0
        zarr = P.zone.to_numpy()
        for _ in range(n_shuffles):
            p = lv.copy()
            for z in ZONES:
                ix = np.where((zarr == z) & okv)[0]
                p[ix] = p[rng.permutation(ix)]
            if np.median(np.abs(p[pi[:, 0]] - p[pi[:, 1]])) <= obs:
                cnt += 1
        r["p_nearest_closer_than_shuffled"] = (cnt + 1) / (n_shuffles + 1)
        rows.append(r)
    NS = pd.DataFrame(rows)
    pv = NS.p_nearest_closer_than_shuffled.round(4).to_numpy()
    adj, run = np.empty(len(pv)), 1.0
    for rank, i in enumerate(np.argsort(pv)[::-1]):
        run = min(run, pv[i] * len(pv) / (len(pv) - rank))
        adj[i] = run
    NS["p_nearest_adjusted_over_5_variables"] = adj
    return NS


def infill_test():
    """Infilled land (Arup 2021 Drawing 6) against the measured results at the 133 locations."""
    from scipy.stats import fisher_exact, spearmanr
    s = site0()
    T = _T
    inf = s.cells.d6_infilled_n.to_numpy()[s.loc_rows]
    y = T.lev_ge_medium.to_numpy()
    tab = dict(inside_n=int((inf == 1).sum()), inside_need=int(y[inf == 1].sum()), outside_n=int((inf == 0).sum()), outside_need=int(y[inf == 0].sum()))
    tab["p_fisher"] = float(fisher_exact([[tab["inside_need"], tab["inside_n"] - tab["inside_need"]], [tab["outside_need"], tab["outside_n"] - tab["outside_need"]]])[1])
    rho = {}
    for k in ("As", "Pb", "BaP", "CN", "TPH", "asb_detected", "level"):
        v = np.log10(T[k].to_numpy(float)) if k in CONT else T[k].to_numpy(float)
        rho[k] = float(spearmanr(inf, v)[0])
    by_zone = []
    for z in ZONES:
        m = (T.zone == z).to_numpy()
        by_zone.append(dict(zone=z, inside_n=int((inf[m] == 1).sum()), inside_need=int(y[m & (inf == 1)].sum()), outside_n=int((inf[m] == 0).sum()), outside_need=int(y[m & (inf == 0)].sum())))
    return tab, rho, pd.DataFrame(by_zone)


# ---------------------------------------------------------------- record of runs
def code_versions():
    out = {}
    for name, p in (("mlcommon.py", os.path.join(SCRIPTS_TRAIN, "mlcommon.py")), ("lab_core.py", os.path.abspath(__file__))):
        out[name] = hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
    return out


def save_run(res, name="", final=None, extra=None):
    """One folder per run under lab/runs: settings.json, summary.csv, by_split.csv, predictions.csv, fits.csv, record.json; index.csv lists all runs."""
    os.makedirs(RUNS, exist_ok=True)
    S = res["settings"]
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    rid = stamp + ("_" + "".join(ch for ch in name if ch.isalnum() or ch in "_-")[:30] if name else "")
    d = os.path.join(RUNS, rid)
    os.makedirs(d, exist_ok=True)
    fmt = dict(index=False, float_format="%.6g", lineterminator="\n")
    res["summary"].to_csv(os.path.join(d, "summary.csv"), **fmt)
    res["by_split"].to_csv(os.path.join(d, "by_split.csv"), **fmt)
    res["predictions"].to_csv(os.path.join(d, "predictions.csv"), **fmt)
    res["fits"].to_csv(os.path.join(d, "fits.csv"), **fmt)
    res["pairs"].to_csv(os.path.join(d, "pairs.csv"), **fmt)
    if res.get("importance") is not None:
        res["importance"].to_csv(os.path.join(d, "importance.csv"), **fmt)
    rec = dict(run=rid, name=name, time=datetime.datetime.now().isoformat(timespec="seconds"), settings=S, differences_from_main=differences(S),
               seeds=dict(split_seed=S["split_seed"], train_seed=S["train_seed"]), seconds=round(res["seconds"], 1),
               splits=[dict(scheme=sp["scheme"], repeat=sp["repeat"], fold=sp["fold"], fit=sp["fit"].tolist(), val=sp["val"].tolist(), test=sp["test"].tolist()) for sp in res["splits"]],
               notes=res["notes"], code=code_versions(), extra=extra or {})
    if final is not None:
        rec["final"] = dict(iterations=final["iters"], n_init=len(final["models"]))
    if res.get("fold_maps") is not None and "lev_ge_medium" in S["targets"]:
        decs = [decision(res["predictions"], res["fold_maps"], df) for df in ("park", "park_asb")]
        decs = [x for x in decs if len(x)]
        if decs:
            pd.concat(decs, ignore_index=True).to_csv(os.path.join(d, "decision.csv"), **fmt)
    json.dump(rec, open(os.path.join(d, "record.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=_json_default)
    sm = res["summary"]
    head = {}
    for m in ("zone", "zone_infill", "rule_ca", "rf", "nca"):
        r = sm[(sm.method == m) & (sm.outcome == "level")]
        head["level_skill_" + m] = float(r.skill_mean.iloc[0]) if len(r) else np.nan
    row = dict(run=rid, name=name, time=rec["time"], scheme=S["scheme"], repeats=S["repeats"] if S["scheme"] == "random" else 1, variants="+".join(S["variants"]),
               differences="；".join("%s %s" % (SETTING_CN[k], describe(k, v)) for k, v in differences(S).items()) or "主设置", seconds=round(res["seconds"]), **head)
    ip = os.path.join(RUNS, "index.csv")
    pd.concat([pd.read_csv(ip) if os.path.exists(ip) else pd.DataFrame(), pd.DataFrame([row])], ignore_index=True).to_csv(ip, index=False, float_format="%.4g")
    return rid


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def list_runs():
    ip = os.path.join(RUNS, "index.csv")
    return pd.read_csv(ip) if os.path.exists(ip) else pd.DataFrame()


def load_run(rid):
    d = os.path.join(RUNS, rid)
    rec = json.load(open(os.path.join(d, "record.json"), encoding="utf-8"))
    out = dict(record=rec, summary=pd.read_csv(os.path.join(d, "summary.csv")), by_split=pd.read_csv(os.path.join(d, "by_split.csv")),
               predictions=pd.read_csv(os.path.join(d, "predictions.csv")), fits=pd.read_csv(os.path.join(d, "fits.csv")))
    for f in ("pairs", "importance", "decision"):
        p = os.path.join(d, f + ".csv")
        out[f] = pd.read_csv(p) if os.path.exists(p) else None
    return out


# ---------------------------------------------------------------- the model step by step (for the page)
def model_traces(S, models, locs, variant):
    """Read-out after every step, mean of the whole-site fits (predict_nca with trace=True), and the step-by-step fields of the preset-rule diffusion CA."""
    S = settings_of(S)
    s = get_site(S["layers"], S["neighbour"])
    use_layers, use_seeds = VARIANTS[variant]
    tr = []
    for n in models:
        m, sc = _model(S, s, n["params"], n["mu"], n["sd"], n.get("logit_base"))
        tr.append(np.stack(predict_nca(s, m, sc.z(s.Y), locs, sc, use_layers, use_seeds, trace=True)))
    _, n_steps, hist = predict_rule_ca(s, locs, cfg=cfg_of(S), return_steps=True)
    return dict(mean=np.mean(tr, 0).astype(np.float32), rule_hist=np.stack(hist).astype(np.float32), rule_steps=n_steps)


def cell_breakdown(S, final, traces, i, k):
    """Step k of one cell in the first whole-site fit: the terms of RD-NCA.forward for that cell."""
    S = settings_of(S)
    s = get_site(S["layers"], S["neighbour"])
    use_layers, use_seeds = VARIANTS[final["variant"]]
    n = final["models"][0]
    m, sc = _model(S, s, n["params"], n["mu"], n["sd"], n.get("logit_base"))
    Yz = sc.z(s.Y)
    X_in = s.X if use_layers else np.zeros_like(s.X)
    seeds_v = final["locs"][np.isfinite(Yz[final["locs"]]).any(axis=1)] if (use_seeds and len(final["locs"])) else np.array([], int)
    S0, mask = mc.make_seed_field(s, Yz, seeds_v, m.cs, use_seeds, np.float32, sc.logit_base)
    _, states = m.forward(X_in, S0, mask, s.L, s.Gx, s.Gy, trace=True)
    p, cs = m.p, m.cs
    dt = np.float32(m.step_scale / m.steps)
    St = states[k - 1]
    Lap = np.asarray(s.L[i] @ St).ravel()
    Dx = np.asarray(s.Gx[i] @ St).ravel()
    Dy = np.asarray(s.Gy[i] @ St).ravel()
    Xp_i = np.tanh(X_in[i] @ p["Wx"] + p["bx"])
    P_i = np.concatenate([St[i], Lap, Dx, Dy])
    pre = P_i @ p["W1"][:4 * cs] + Xp_i @ p["W1"][4 * cs:] + p["b1"]
    h = np.maximum(pre, 0.0)
    u = np.tanh(h @ p["W2"] + p["b2"])
    alpha = mc.sigmoid(p["a_diff"]).astype(np.float32)
    gamma = mc.sigmoid(p["a_keep"]).astype(np.float32)
    s_pre = St[i] + alpha * Lap + dt * u
    m_g = mask[i] * gamma
    s_next = (1.0 - m_g) * s_pre + m_g * S0[i]
    assert np.allclose(s_next, states[k][i], atol=1e-4)
    d = s_next - St[i]
    inputs = [[channel_cn(c), float(X_in[i, q])] for q, c in enumerate(s.channels) if use_layers and X_in[i, q] != 0]
    seeds = bool(mask[i].max() > 0)
    f = lambda a: [float(x) for x in np.asarray(a).ravel()]
    return dict(s=f(St[i]), m=f(Lap), pre=f(pre), h=f(h), d=f(d), readout=f(traces["mean"][k, i]), inputs=inputs, seeds=seeds)


def decision_one(P, fold_maps, definition, method, catch=None, cut=None):
    """Single-method fold-paired OOF decision summary + per-cell split cover frequency and mean exceedance probability."""
    fm = _extract_fold_maps(fold_maps)
    s = site0()
    soil = s.soil
    n_soil = int(soil.sum())
    sampled = s.cells.sampled.to_numpy() == 1
    un_mask = soil & (~sampled)
    samp = np.where(soil & sampled)[0]
    need = need_of(definition)
    loc_of_row = {r: k for k, r in enumerate(s.loc_rows)}
    need_samp = int(sum(need[loc_of_row[r]] for r in samp))
    d_m = P[(P.scheme == "random") & (P.method == method)]
    target_c = None if (cut is not None or method == "voronoi_1nn") else float(catch if catch is not None else 1.0)
    row, fold_records, taus, treats = _fold_decision_eval(
        d_m, need, fm[method], un_mask, need_samp, n_soil, definition, method, target_c, manual_cut=cut
    )
    out = {k: (None if isinstance(v, float) and not np.isfinite(v) else v.item() if hasattr(v, "item") else v) for k, v in row.items()}

    fm_m = fm[method]
    n_splits = len(fold_records)
    pm_all = prob(fm_m[:, :, 0].astype(np.float64), fm_m[:, :, 1].astype(np.float64), definition)
    cov_splits = pm_all >= np.asarray(taus, dtype=np.float64)[:, None]
    freq = np.where(soil, cov_splits.mean(axis=0), 0.0)
    mean_prob = np.where(soil, pm_all.mean(axis=0), 0.0)
    for r_idx in samp:
        v_obs = float(need[loc_of_row[r_idx]])
        freq[r_idx] = v_obs
        mean_prob[r_idx] = v_obs
    assert abs(round(float(freq[soil].sum()) * CELL_HA, 2) - out["site_ha_treated"]) <= 0.01

    rounds = sorted({rec[0] for rec in fold_records})
    missed_by_round = [
        int(sum((~tr_f[rec[2] == 1]).sum() for rec, tr_f in zip(fold_records, treats) if rec[0] == r_id))
        for r_id in rounds
    ]
    need_per_round = int(sum((rec[2] == 1).sum() for rec in fold_records if rec[0] == rounds[0]))
    assert sum(missed_by_round) == out["missed"]
    out.update(
        rounds=len(rounds),
        n_splits=n_splits,
        need_locations=need_per_round,
        missed_by_round=missed_by_round,
        freq=freq.astype(np.float32),
        prob=mean_prob.astype(np.float32),
        soil_ha=round(n_soil * CELL_HA, 2),
        soil_m3=int(n_soil * PER_CELL_M3),
    )
    return out


class Cancelled(Exception):
    pass


