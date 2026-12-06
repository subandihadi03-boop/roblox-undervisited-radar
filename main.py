"""Undervisited Radar: rank eligible games likeliest to pass 100k visits in 30 days."""
import glob, json, math, os, random

ELIG, GOAL = 25000, 100000
# Logistic weights fitted on the 12 practice weeks by tools/fit.py (order = feats()).
COEF = [-3.331, 1.1, 1.279, 1.034, 1.016, 1.018]
W, CAP = 10, 0.14  # recent growth-slope window (days), growth cap per day
SPIKE = 6.0  # a day this many times the earlier median is a spike
# a nothing week: platform drift below this (practice: nothing <= -0.165, quiet >= -0.073) ...
NOTHING_DRIFT = -0.12
NOTHING_SUM = 2.5  # ... and expected breakouts (sum of p) below this (practice: nothing <= 1.0, quiet >= 1.8)


def num(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def slope(ys):
    n = len(ys)
    if n < 2:
        return 0.0
    mx, my = (n - 1) / 2, sum(ys) / n
    return sum((i - mx) * (y - my) for i, y in enumerate(ys)) / sum((i - mx) ** 2 for i in range(n))


def daily(g):
    d = [max(num(v), 0.0) for v in g.get("daily_visits") or []]
    return d or [0.0]


def drift(games):
    """Median per-game log ratio of last vs first days for established games: the week's kind."""
    r = []
    for g in games:
        d = daily(g)
        k = max(1, min(5, len(d) // 3))
        if num(g.get("days_since_release"), 99) >= len(d) * 2 and len(d) >= 3:
            r.append(math.log((sum(d[-k:]) + 1) / (sum(d[:k]) + 1)) * 9 / max(len(d) - k, 1))
    r.sort()
    return r[len(r) // 2] if r else 0.0


def kind(D):
    return "nothing" if D < NOTHING_DRIFT else "quiet" if D < 0 else "normal" if D < 0.15 else "viral"


def feats(g, D):
    d = daily(g)
    n = len(d)
    v = num(g.get("visits"), sum(d))
    rel = int(min(num(g.get("days_since_release"), n), n))
    live = d[n - max(rel, 1):]
    # a one-day spike fades within days: project from the days before the jump
    for j in range(3, len(live)):
        pre = sorted(live[:j])
        if live[j] > SPIKE * (pre[len(pre) // 2] + 5):
            live = live[:j]
            break
    L = sorted(live[-3:])[len(live[-3:]) // 2]  # median of last 3 days: ignores a one-day spike
    lg = [math.log1p(x) for x in live]
    # the lower of recent and whole-window growth, so a fading launch never counts as growth
    gr = max(min(slope(lg[-W:]), slope(lg), CAP), -0.3) if len(lg) >= 3 else 0.0
    proj = L * sum(math.exp(gr * t) for t in range(1, 31))
    fav = num(g.get("favorites")) / max(v, 1)
    sess = math.log1p(num(g.get("avg_session_min"), 12))
    return [1.0, math.log((proj + 1) / max(GOAL - v, 1)), 1.0 if rel <= 2 else 0.0, fav * 10, sess - 2.5, D * 5]


def prob(x, coef):
    z = sum(a * b for a, b in zip(x, coef))
    return 1 / (1 + math.exp(-max(min(z, 30), -30)))


def score(picks, truth):
    dcg = sum(1 / math.log2(i + 2) for i, p in enumerate(picks) if p in truth)
    m = max(len(picks), min(len(truth), 10))
    if m == 0:
        return 1.0
    return dcg / sum(1 / math.log2(i + 2) for i in range(m))


def choose_k(ps, rng, sims=1500):
    """List length maximising P(score >= bar) averaged over bars 0.2/0.4/0.6, by seeded simulation."""
    top = min(10, len(ps))
    win = [0.0] * 11
    for _ in range(sims):
        hit = [rng.random() < p for p in ps]
        nb = sum(hit)  # breakouts outside our top candidates are ignored: shortcut, their p is tiny
        if nb == 0:
            continue
        for k in range(1, top + 1):
            dcg = sum(1 / math.log2(i + 2) for i in range(k) if hit[i])
            m = max(k, min(nb, 10))
            s = dcg / sum(1 / math.log2(i + 2) for i in range(m))
            win[k] += (s >= 0.2) + (s >= 0.4) + (s >= 0.6)
    return max(range(1, top + 1), key=lambda k: (win[k], -k))


def rank(data, coef=None):
    coef = coef or COEF
    games = [g for g in data.get("games") or [] if isinstance(g, dict) and isinstance(g.get("id"), str)]
    D = drift(games)
    seen, cand = set(), []
    for g in games:
        v = num(g.get("visits"), sum(daily(g)))
        if v < ELIG and g["id"] not in seen:
            seen.add(g["id"])
            cand.append((-prob(feats(g, D), coef), g["id"]))
    cand.sort()
    ps = [-c[0] for c in cand[:40]]
    if not ps or (D < NOTHING_DRIFT and sum(ps) < NOTHING_SUM):
        return []
    k = choose_k(ps, random.Random(12345))
    return [c[1] for c in cand[:k]]


def main():
    # the grader's local process driver moves /input and /output into these variables
    inp, outd = os.environ.get("MAKEFUN_INPUT_DIR", "/input"), os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outd, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(inp, "*.in"))):
        try:
            with open(f, encoding="utf-8-sig") as h:
                out = rank(json.load(h))
        except Exception:
            out = []
        with open(os.path.join(outd,os.path.basename(f)[:-3] + ".out"), "w") as h:
            json.dump({"ranked": out}, h)


if __name__ == "__main__":
    main()
