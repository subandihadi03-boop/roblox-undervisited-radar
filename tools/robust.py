"""Perturb main.py's constants and report practice scores: python tools/robust.py KIT"""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import main as M
K = sys.argv[1]
weeks = [(json.load(open(f"{K}/examples/input/p{i:02d}.in")), set(json.load(open(f"{K}/examples/reference/p{i:02d}.out"))["breakouts"])) for i in range(1, 13)]


def run(tag):
    ss = [M.score(M.rank(d), t) for d, t in weeks]
    p04 = sum(s >= (0.4 if t else 1) for s, (_, t) in zip(ss, weeks))
    # hidden-style: average pass rate over bars 0.2/0.4/0.6 on breakout weeks, empty needed on nothing weeks
    hid = sum((sum(s >= b for b in (0.2, 0.4, 0.6)) / 3 if t else s) for s, (_, t) in zip(ss, weeks))
    print(f"{tag:22} pass@0.4 {p04}/12  hidden-style {hid:.2f}/12  mean {sum(ss) / 12:.3f}  ", " ".join(f"{s:.2f}" for s in ss))


base = (M.W, M.CAP, M.SPIKE, list(M.COEF))
run("base")
for name, val in (("W", 7), ("W", 14), ("CAP", 0.11), ("CAP", 0.18), ("SPIKE", 2.5), ("SPIKE", 4.0)):
    setattr(M, name, val); run(f"{name}={val}"); M.W, M.CAP, M.SPIKE, _ = base
for j, nm in enumerate(["bias", "logratio", "launch", "fav", "sess", "drift"]):
    for f in (0.8, 1.2):
        M.COEF = list(base[3]); M.COEF[j] *= f; run(f"coef {nm} x{f}")
M.COEF = base[3]
