"""Local server of the experiment lab: the page in web/ sends settings here, and every computation runs in lab_core.py,
which calls the functions of 10_训练与对比/scripts/mlcommon.py. Listens on 127.0.0.1 only; nothing is sent elsewhere.
Start: double-click 启动实验室.bat in the parent folder, or  D:/anaconda3/python.exe -X utf8 -I lab_server.py
"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab_core as lc                     # sets one thread per process before numpy is loaded  # noqa: E402
import base64                             # noqa: E402
import inspect                            # noqa: E402
import threading                          # noqa: E402
import time                               # noqa: E402
import uuid                               # noqa: E402
import numpy as np                        # noqa: E402
import pandas as pd                       # noqa: E402
from flask import Flask, jsonify, request, send_from_directory, abort   # noqa: E402

WEB = os.path.join(HERE, "web")
SHORT_CN = dict(locations="取样位置", targets="训练的指标", variants="输入", neighbour="邻域信息交换", layers="输入图层", scheme="划分")
app = Flask(__name__, static_folder=None)
app.json.sort_keys = False                 # keep the order of the settings
JOBS = {}
SOURCES = {}             # 'main' and one entry per finished job: settings, CV result, whole-site model, traces
LOCK = threading.Lock()


def b64(a, dtype):
    return base64.b64encode(np.ascontiguousarray(a, dtype=dtype).tobytes()).decode()


def records(df):
    return [] if df is None else df.replace({np.nan: None}).to_dict("records")


# ---------------------------------------------------------------- the main run of folder 10
def main_source():
    if "main" not in SOURCES:
        S = lc.settings_of({})
        models = []
        param_keys = ("Wx", "bx", "W1", "b1", "W2", "b2", "a_diff", "a_keep")
        for i in range(1, S["n_init_final"] + 1):
            z = np.load(os.path.join(lc.D_TRAIN, "data", "models", "final_nca_i%d.npz" % i))
            models.append(dict(params={k: z[k] for k in param_keys}, mu=z["mu"], sd=z["sd"], logit_base=z["logit_base"]))
        M = pd.read_csv(os.path.join(lc.D_TRAIN, "data", "maps_cells.csv"))
        maps = {m: M[["%s_%s" % (m, t) for t in lc.TARGETS]].to_numpy(float) for m in ("zone", "zone_infill", "voronoi_1nn", "rule_ca", "rf", "nca")}
        fz = np.load(os.path.join(lc.D_TRAIN, "data", "fold_decision_maps.npz"))
        fold_maps = {k: fz[k] for k in fz.files}
        P = pd.read_csv(os.path.join(lc.D_TRAIN, "data", "cv_predictions.csv"))
        P.insert(4, "loc", pd.Series(np.arange(len(lc.CELL_IDS)), index=lc.CELL_IDS)[P.cell_id].to_numpy())
        F = pd.read_csv(os.path.join(lc.D_TRAIN, "data", "cv_fits.csv"))
        iters = max(20, int(F[(F.scheme == "random") & (F.variant == "nca")].best_iteration.median()))
        final = dict(settings=S, iters=iters, locs=np.arange(len(lc.CELL_IDS)), maps=maps, models=models, variant="nca")
        SOURCES["main"] = dict(name="论文主设置", settings=S, final=final, fold_maps=fold_maps, predictions=P,
                               summary=pd.read_csv(os.path.join(lc.D_TRAIN, "checks", "04_scores_summary.csv")),
                               traces=lc.model_traces(S, models, final["locs"], "nca"), need=lc.need_table(P))
    return SOURCES["main"]


def source(name):
    if name == "main":
        return main_source()
    if name not in SOURCES:
        abort(404)
    return SOURCES[name]


# ---------------------------------------------------------------- pages
@app.get("/")
def index():
    return send_from_directory(WEB, "index.html")


@app.get("/web/<path:p>")
def web(p):
    return send_from_directory(WEB, p)


# ---------------------------------------------------------------- data for the page
@app.get("/api/init")
def init():
    s = lc.site0()
    N_CELLS = len(s.r)
    main = main_source()
    T = lc._T
    layers = []
    for l in lc.LAYERS:
        layers.append(dict(layer=l, label=lc.LAYER_CN[l], group=lc._CAT.group[l], kind=lc._CAT.kind[l]))
    ref = main["summary"]
    dec = pd.read_csv(os.path.join(lc.D_TRAIN, "checks", "09_decision.csv"))
    ck = lambda f: pd.read_csv(os.path.join(lc.D_TRAIN, "checks", f))
    imp = ck("05_importance.csv")
    return jsonify(
        grid=dict(R=int(s.shape[0]), C=int(s.shape[1]), r=s.r.tolist(), c=s.c.tolist(), zone=s.zone.tolist(), soil=s.soil.astype(int).tolist(),
                  sampled=s.cells.sampled.astype(int).tolist(), cell_id=s.cells.cell_id.tolist(), infilled=s.cells.d6_infilled_n.astype(int).tolist()),
        locs=dict(rows=s.loc_rows.tolist(), cell_id=T.cell_id.tolist(), holes=T.holes.tolist(), zone=T.zone.tolist(), phase=T.phase.tolist(), level=T.level.tolist(),
                  Y=np.round(s.Y, 6).tolist(), raw={c: T[c].tolist() for c in lc.CONT}, bdl={c: T[c + "_bdl"].tolist() for c in lc.CONT}),
        layers=layers, channels=[dict(channel=c, layer=s.variable_of[c], label=lc.channel_cn(c)) for c in s.channels],
        targets=lc.TARGETS, tn=lc.TN, mn=lc.MN, mc=lc.MC, zones=lc.ZONES, zn=lc.ZN, variant_cn=lc.VARIANT_CN,
        defaults=lc.DEFAULTS, setting_cn=lc.SETTING_CN, workers=lc.n_workers(),
        main=dict(summary=records(ref), decision=records(dec), iters=int(main["final"]["iters"]), steps=int(main["traces"]["mean"].shape[0] - 1), need=records(main["need"]),
                  pairs=records(ck("04_pairs.csv")), importance=records(imp[imp.method == "nca"][["layer", "level", "level_splits_positive"]])),
        paper=dict(fewer=records(ck("10_fewer_locations.csv")), focus=records(ck("10_target_focus.csv"))),
        site=dict(cells=int(N_CELLS), soil=int(s.soil.sum()), cell_m=5),
        code=lc.code_versions(), runs=records(lc.list_runs()))


@app.get("/api/layer/<layer>")
def layer(layer):
    s = lc.site0()
    cols = [i for i, c in enumerate(s.channels) if s.variable_of[c] == layer]
    raw = pd.read_csv(os.path.join(lc.D_LAYERS, "data", "layers_cells.csv"), usecols=["cell_id", layer]).set_index("cell_id").reindex(s.cells.cell_id)[layer]
    if not pd.api.types.is_numeric_dtype(raw):
        classes = sorted(raw.dropna().unique().tolist())
        rv = [None if pd.isna(v) else classes.index(v) for v in raw]
    else:
        classes, rv = None, [None if pd.isna(v) else float(v) for v in raw]
    c = lc._CAT.loc[layer]
    return jsonify(layer=layer, label=lc.LAYER_CN[layer], kind=lc.KIND_CN.get(c.kind, c.kind), encoding=lc.ENCODING_CN.get(c.encoding, c.encoding), source=c.source,
                   classes=classes, raw=rv, channels=[dict(name=lc.channel_cn(s.channels[i]), values=s.X[:, i].round(4).tolist()) for i in cols])


@app.get("/api/trace")
def trace():
    """Read-out of the RD-NCA after every step (mean of the whole-site fits) and step-by-step fields of the preset-rule diffusion CA for one outcome."""
    src = source(request.args.get("src", "main"))
    t = request.args.get("outcome", "As")
    j = lc.TARGETS.index(t)
    tr = src["traces"]
    return jsonify(steps=int(tr["mean"].shape[0] - 1), nca=b64(tr["mean"][:, :, j], np.float32), rule=b64(tr["rule_hist"][:, :, j], np.float32),
                   rule_steps=int(tr["rule_steps"]), locs=src["final"]["locs"].tolist(), name=src["name"])


@app.get("/api/cell")
def cell():
    src = source(request.args.get("src", "main"))
    i, k = int(request.args["i"]), int(request.args["k"])
    return jsonify(lc.cell_breakdown(src["settings"], src["final"], src["traces"], i, k))


@app.get("/api/decision")
def decision():
    src = source(request.args.get("src", "main"))
    if not src.get("fold_maps"):
        abort(400)
    a = request.args
    catch = float(a["catch"]) if a.get("catch") else None
    cut = float(a["cut"]) if a.get("cut") else None
    out = lc.decision_one(src["predictions"], src["fold_maps"], a.get("definition", "park"), a.get("method", "nca"), catch=catch, cut=cut)
    out["freq"] = b64(out.pop("freq"), np.float32)
    out["prob"] = b64(out.pop("prob"), np.float32)
    return jsonify(out)


@app.get("/api/tradeoff")
def tradeoff():
    src = source(request.args.get("src", "main"))
    fm = src.get("fold_maps") or {}
    d = request.args.get("definition", "park")
    out = {}
    for m in ("zone", "zone_infill", "rule_ca", "rf", "nca", "nca_layers", "nca_seeds"):
        if m in fm and len(src["predictions"][(src["predictions"].scheme == "random") & (src["predictions"].method == m)]):
            out[m] = lc.tradeoff(src["predictions"], fm, d, m).round(4).tolist()
    return jsonify(curves=out, soil_ha=float(lc.site0().soil.sum() * lc.CELL_HA))


# ---------------------------------------------------------------- running experiments
def job_view(j):
    v = {k: j[k] for k in ("id", "status", "phase", "done", "total", "name", "error")}
    v["elapsed"] = round(time.time() - j["started"], 1)
    v["log"] = j["log"][-6:]
    v["eta"] = None
    if j["done"] and j["total"] and j["status"] == "running":
        v["eta"] = round(v["elapsed"] / j["done"] * (j["total"] - j["done"]) * j.get("phase_share", 1), 0)
    if j["status"] == "done":
        v["result"] = j["result"]
    return v


MEMORY_MSG = "内存不足，训练未完成。请关闭占用内存较多的软件（例如 Blender）后再点“训练并检验”。"


def run_job(j, S, opts):
    """Runs the job; after running out of memory, runs it once more with a quarter of the processes (results do not depend on
    the number of processes: every fit has its own seed)."""
    import traceback
    lc.WORKERS = None
    try:
        for attempt in (1, 2):
            try:
                run_once(j, S, opts, retried=attempt > 1)
                j["status"] = "done"
                return
            except lc.Cancelled:
                j["status"] = "cancelled"
                return
            except Exception as e:
                trace = traceback.format_exc()
                if attempt == 1 and lc.is_memory_error(e):
                    lc.WORKERS = max(2, lc.n_workers() // 4)
                    j["log"].append("内存不足，改为同时运行 %d 个进程，从头重新运行。" % lc.WORKERS)
                    j["phase"], j["done"], j["total"] = "重新运行", 0, 0
                    time.sleep(3)                 # let the stopped workers release their memory
                    continue
                rec = lc.save_failure(S, trace, lc.n_workers(), attempt)
                j["error"] = (MEMORY_MSG if lc.is_memory_error(e) else "训练未完成：程序出错。") + "详细信息已写入 lab/%s/error.txt。" % rec
                j["status"] = "error"
                return
    finally:
        lc.WORKERS = None


def run_once(j, S, opts, retried=False):
    def prog(i, n, r):
        if j["cancel"]:
            raise lc.Cancelled()
        j["done"], j["total"] = i, n
        j["log"].append(lc.describe_result(r))
    j["phase"] = "交叉验证"
    res = lc.run_experiment(S, progress=prog, importance=opts.get("importance", False), with_nca=opts.get("with_nca", True))
    final = None
    if opts.get("final", True) and opts.get("with_nca", True):
        j["phase"], j["done"], j["total"] = "全场模型", 0, 0
        iters = lc.final_iterations(res)
        j["log"].append("全场模型的训练迭代次数：%d（本次交叉验证保留迭代的中位数）" % iters)
        final = lc.run_final(S, iters, progress=prog)
    rid = lc.save_run(res, j["name"], final=final, extra=dict(processes=lc.n_workers(), rerun_after_memory_error=True) if retried else None)
    diffs = lc.differences(res["settings"])
    n = sum(1 for k in SOURCES if k != "main") + 1
    if not diffs:
        label = "主设置"
    elif len(diffs) == 1:
        k, v = next(iter(diffs.items()))
        label = "%s：%s" % (SHORT_CN.get(k, lc.SETTING_CN[k]), lc.describe(k, v))
    else:
        label = "%d 项设置不同" % len(diffs)
    name = j["name"] or "第 %d 次运行（%s）" % (n, label)
    src = dict(name=name, settings=res["settings"], res=res, final=final, fold_maps=res.get("fold_maps"),
               predictions=res["predictions"], summary=res["summary"], run=rid, need=res["need"])
    if final is not None:
        src["traces"] = lc.model_traces(res["settings"], final["models"], final["locs"], final["variant"])
    SOURCES[j["id"]] = src
    ref = lc.main_reference(res["settings"]["scheme"], res["splits"])
    j["result"] = dict(id=j["id"], name=name, run=rid, summary=records(res["summary"]), need=records(res["need"]), reference=records(ref), pairs=records(res["pairs"]), auc=records(res["auc"]),
                       importance=records(res.get("importance")), fits=dict(n=len(res["fits"]), median_iter=lc.final_iterations(res) if len(res["fits"]) else None,
                                                                          seconds=round(res["seconds"])),
                       notes=res["notes"], differences={k: lc.describe(k, v) for k, v in lc.differences(res["settings"]).items()},
                       has_final=final is not None, has_decision=bool(res.get("fold_maps")), iters=final["iters"] if final else None, settings=res["settings"],
                       same_splits=res["settings"]["scheme"] == "block" or res["settings"]["split_seed"] == lc.MAIN_SEED)
    src["result"] = j["result"]


@app.post("/api/run")
def run():
    body = request.get_json(force=True)
    S = lc.settings_of(body.get("settings", {}))
    with LOCK:
        busy = [j for j in JOBS.values() if j["status"] == "running"]
        if busy:
            return jsonify(error="已有一个运行在进行"), 409
        jid = uuid.uuid4().hex[:8]
        j = JOBS[jid] = dict(id=jid, status="running", phase="准备", done=0, total=0, name=body.get("name", ""), error=None, log=[], started=time.time(), cancel=False)
    threading.Thread(target=run_job, args=(j, S, body.get("options", {})), daemon=True).start()
    return jsonify(job=jid)


@app.get("/api/sources")
def sources():
    """Runs finished since the server started (their whole-site models are kept in memory), oldest first."""
    running = [job_view(j) for j in JOBS.values() if j["status"] == "running"]
    return jsonify(sources=[v["result"] for k, v in SOURCES.items() if k != "main" and "result" in v], running=running[0] if running else None)


@app.get("/api/job/<jid>")
def job(jid):
    if jid not in JOBS:
        abort(404)
    return jsonify(job_view(JOBS[jid]))


@app.post("/api/job/<jid>/cancel")
def cancel(jid):
    if jid in JOBS:
        JOBS[jid]["cancel"] = True
    return jsonify(ok=True)


@app.get("/api/runs")
def runs():
    return jsonify(runs=records(lc.list_runs()))


@app.get("/api/saved/<rid>")
def saved(rid):
    r = lc.load_run(rid)
    return jsonify(record=r["record"], summary=records(r["summary"]), decision=records(r["decision"]), importance=records(r["importance"]))


@app.get("/api/code")
def code():
    import mlcommon as mc
    out = []
    for mod, names in ((mc, ["Site.__init__", "make_seed_field", "NCA.forward", "NCA.backward", "train_nca", "loss_and_grad", "Scaler.back", "predict_nca",
                             "predict_rule_ca", "predict_voronoi_1nn", "predict_zone_infill", "predict_zone", "scores"]),
                       (lc, ["fit_task", "rf_task", "final_task", "get_site", "masked_loss", "make_splits", "summarise", "decision"])):
        for nm in names:
            obj = mod
            for part in nm.split("."):
                obj = getattr(obj, part)
            lines, start = inspect.getsourcelines(obj)
            out.append(dict(name=nm, file=os.path.relpath(inspect.getsourcefile(obj), lc.BASE).replace("\\", "/"), start=start, lines=[l.rstrip("\n") for l in lines]))
    return jsonify(functions=out)


def main():
    import argparse
    import socket
    import webbrowser
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    port = a.port
    for p in range(a.port, a.port + 20):
        with socket.socket() as so:
            if so.connect_ex(("127.0.0.1", p)) != 0:
                port = p
                break
    print("元胞自动机实验：http://127.0.0.1:%d  （关闭此窗口即停止）" % port, flush=True)
    main_source()
    if not a.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:%d" % port)).start()
    app.run(host="127.0.0.1", port=port, threaded=True, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
