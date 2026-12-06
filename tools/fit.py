"""Fit main.py's logistic weights on the 12 practice weeks; report in-sample and leave-one-week-out.
usage: python tools/fit.py KIT_DIR [L2] [grid]"""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import main as M

K = sys.argv[1]
L2 = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
weeks = {}
for i in range(1, 13):
    p = f"p{i:02d}"
    data = json.load(open(f"{K}/examples/input/{p}.in"))
    weeks[p] = [data, set(json.load(open(f"{K}/examples/reference/{p}.out"))["breakouts"]), None, M.drift(data["games"])]


def build():
    for w in weeks.values():
        w[2] = [(M.feats(g, w[3]), g["id"] in w[1]) for g in w[0]["games"] if g["visits"] < M.ELIG]


def solve(A, b):
    n = len(b)
    A = [r[:] + [b[i]] for i, r in enumerate(A)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(A[r][c]))
        A[c], A[piv] = A[piv], A[c]
        for r in range(n):
            if r != c:
                f = A[r][c] / A[c][c]
                A[r] = [x - f * y for x, y in zip(A[r], A[c])]
    return [A[i][n] / A[i][i] for i in range(n)]


def fit(rows):
    n = len(rows[0][0])
    w = [0.0] * n
    for _ in range(25):  # Newton steps, L2 on all but the bias
        g = [L2 * w[j] * (j > 0) for j in range(n)]
        H = [[L2 * (i == j and i > 0) for j in range(n)] for i in range(n)]
        for x, y in rows:
            p = M.prob(x, w)
            for i in range(n):
                g[i] += (p - y) * x[i]
                for j in range(i, n):
                    H[i][j] += p * (1 - p) * x[i] * x[j]
        for i in range(n):
            for j in range(i):
                H[i][j] = H[j][i]
        w = [a - b for a, b in zip(w, solve(H, g))]
    return w


KIND = lambda nb: "nothing" if nb == 0 else "quiet" if nb <= 4 else "normal" if nb <= 8 else "viral"


def report(name, coefs, quiet=False):
    tot = sc = 0
    for p, (data, truth, _, D) in weeks.items():
        picks = M.rank(data, coefs[p])
        s = M.score(picks, truth)
        ok = s >= (1.0 if not truth else 0.4)
        tot += ok
        sc += s
        quiet or print(f"  {p} {KIND(len(truth)):7} drift {D:+.3f} guess {M.kind(D):7} nb {len(truth):2} k {len(picks):2} score {s:.3f} {'PASS' if ok else 'fail'}")
    quiet or print(f"{name}: {tot}/12 passed, mean score {sc / 12:.3f}")
    return tot, round(sc / 12, 3)


loo = lambda: {p: fit([r for q, w in weeks.items() if q != p for r in w[2]]) for p in weeks}
if len(sys.argv) > 3:  # grid search W CAP H by leave-one-week-out
    for W, M.S in ((10, 4), (10, 6), (14, 4), (14, 7), (10, 14), (14, 14)):
        for CAP in (0.12, 0.16, 0.2):
            for H in (20, 30):
                M.W, M.CAP, M.H = W, CAP, H
                build()
                print(W, M.S, CAP, H, report("", loo(), True), flush=True)
    sys.exit()
build()
full = fit([r for w in weeks.values() for r in w[2]])
print("COEF =", [round(c, 3) for c in full])
report("in-sample", {p: full for p in weeks})
report("leave-one-week-out", loo())
