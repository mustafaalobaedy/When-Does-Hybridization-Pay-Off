"""Statistical comparison utilities (minimization: lower error is better)."""
import numpy as np
import pandas as pd
from scipy.stats import friedmanchisquare, mannwhitneyu, rankdata, wilcoxon

import cec17
from algorithms import ALGORITHMS
from core import CHECKPOINTS, ERR_TOL

CP_COLS = [f"cp{c}" for c in CHECKPOINTS]
ALPHA = 0.05
# Runs with the same index share the seed and hence the initial points (common random numbers),
# so the samples are paired and the signed-rank test is the primary test; rank-sum is kept as a
# robustness check.
PRIMARY_TEST = "signed-rank"
BOOT_B, BOOT_SEED = 2000, 2026


def load(path):
    d = pd.read_csv(path)
    for c in ["error"] + CP_COLS:
        d.loc[d[c] < ERR_TOL, c] = 0.0
    d["category"] = d.fid.map(cec17.category)
    return d


def a12(x, y):
    """Vargha-Delaney A: probability that a run of x yields a lower error than a run of y."""
    x, y = np.asarray(x)[:, None], np.asarray(y)[None, :]
    return float(((x < y).sum() + 0.5 * (x == y).sum()) / (x.size * y.size))


def rank_sum_p(x, y):
    if np.all(x == x[0]) and np.all(y == y[0]) and x[0] == y[0]:
        return 1.0
    return float(mannwhitneyu(x, y, alternative="two-sided").pvalue)


def signed_rank_p(x, y):
    """Two-sided Wilcoxon signed-rank test on runs paired by run index (equal seeds).
    Zero differences (e.g. both runs reached the optimum) are handled by the method of Pratt
    (1959): they are kept when the absolute differences are ranked but do not enter the statistic."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if x.shape != y.shape:
        raise ValueError("signed-rank test needs paired samples of equal length")
    if np.all(x == y):
        return 1.0
    return float(wilcoxon(x, y, zero_method="pratt", alternative="two-sided").pvalue)


def test_p(x, y, test=PRIMARY_TEST):
    if test == "signed-rank":
        return signed_rank_p(x, y)
    if test == "rank-sum":
        return rank_sum_p(x, y)
    raise ValueError(test)


def holm(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for k, i in enumerate(order):
        running = max(running, min(1.0, (len(p) - k) * p[i]))
        adj[i] = running
    return adj


def outcome(p, a, alpha=ALPHA):
    if p < alpha:
        return "win" if a > 0.5 else "loss"
    return "tie"


def errors(d, col="error"):
    """dict (alg, fid, dim) -> sorted-by-run array of the given error column."""
    return {k: g.sort_values("run")[col].to_numpy() for k, g in d.groupby(["alg", "fid", "dim"])}


def _check_runs(d):
    """The paired test assumes that every (alg, fid, dim) holds the same run indices."""
    runs = d.groupby(["alg", "fid", "dim"]).run.apply(lambda s: tuple(sorted(s)))
    if runs.nunique() > 1:
        raise ValueError("run indices differ between (alg, fid, dim) groups; samples cannot be paired")


def hybrid_vs_parents(d, col="error", correction="holm", test=PRIMARY_TEST, split=False):
    """Compare every hybrid with the best of its parents (lowest median) on every (fid, dim).

    split=True selects the best parent on the even-numbered runs only and runs the test on the
    odd-numbered runs, so that selection and testing use disjoint data (robustness check)."""
    _check_runs(d)
    E = errors(d, col)
    rows = []
    for h, (_, fam, cls, parents) in ALGORITHMS.items():
        if fam != "hybrid":
            continue
        for (alg, fid, dim), xh in E.items():
            if alg != h:
                continue
            P = {pa: E[(pa, fid, dim)] for pa in parents if (pa, fid, dim) in E}
            if not P:
                continue
            sel = (np.arange(len(xh)) % 2 == 0) if split else np.ones(len(xh), bool)
            tst = ~sel if split else sel
            bp = min((np.median(v[sel]), np.mean(v[sel]), pa) for pa, v in P.items())[2]
            xh_t, xp_t = xh[tst], P[bp][tst]
            rows.append(dict(hybrid=h, cls=cls, fid=fid, dim=dim, category=cec17.category(fid),
                             best_parent=bp, med_h=np.median(xh_t), med_p=np.median(xp_t),
                             mean_h=xh_t.mean(), mean_p=xp_t.mean(),
                             p=test_p(xh_t, xp_t, test), A12=a12(xh_t, xp_t)))
    r = pd.DataFrame(rows)
    if r.empty:
        return r
    if correction == "holm":
        r["p_adj"] = r.groupby("hybrid").p.transform(holm)
    else:
        r["p_adj"] = r.p
    r["outcome"] = [outcome(p, a) for p, a in zip(r.p_adj, r.A12)]
    return r


def hybrid_vs_each_parent(d, col="error", test=PRIMARY_TEST):
    """Selection-free check: test every hybrid against every one of its parents (Holm per hybrid
    over all its comparisons) and classify each (fid, dim) case as
    'better than all parents', 'worse than at least one parent' or 'neither'."""
    _check_runs(d)
    E = errors(d, col)
    rows = []
    for h, (_, fam, cls, parents) in ALGORITHMS.items():
        if fam != "hybrid":
            continue
        for (alg, fid, dim), xh in E.items():
            if alg != h:
                continue
            for pa in parents:
                if (pa, fid, dim) in E:
                    xp = E[(pa, fid, dim)]
                    rows.append(dict(hybrid=h, cls=cls, fid=fid, dim=dim, parent=pa,
                                     p=test_p(xh, xp, test), A12=a12(xh, xp)))
    r = pd.DataFrame(rows)
    r["p_adj"] = r.groupby("hybrid").p.transform(holm)
    r["outcome"] = [outcome(p, a) for p, a in zip(r.p_adj, r.A12)]
    case = r.groupby(["hybrid", "cls", "fid", "dim"]).outcome.agg(
        better_all=lambda o: bool((o == "win").all()),
        worse_any=lambda o: bool((o == "loss").any())).reset_index()
    return r, case


def bootstrap_rates(df, cluster="fid", B=BOOT_B, seed=BOOT_SEED, level=0.95):
    """Percentile bootstrap intervals of HAR, HLR and NHG, resampling whole clusters (by default
    benchmark functions, so that the dimensions of one function move together)."""
    g = df.assign(w=df.outcome == "win", l_=df.outcome == "loss").groupby(cluster)[["w", "l_"]]
    W, L, N = g.sum().w.to_numpy(float), g.sum().l_.to_numpy(float), g.size().to_numpy(float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(N), (B, len(N)))
    n = N[idx].sum(1)
    har, hlr = W[idx].sum(1) / n, L[idx].sum(1) / n
    q = [100 * (1 - level) / 2, 100 * (1 + level) / 2]
    out = {}
    for k, v in (("HAR", har), ("HLR", hlr), ("NHG", har - hlr)):
        out[f"{k}_lo"], out[f"{k}_hi"] = np.percentile(v, q)
    return out


def pairwise(d, a, b, col="error", test=PRIMARY_TEST):
    """Win/tie/loss of algorithm a against algorithm b over all (fid, dim)."""
    _check_runs(d)
    E = errors(d, col)
    rows = []
    for (alg, fid, dim), xa in E.items():
        if alg != a or (b, fid, dim) not in E:
            continue
        xb = E[(b, fid, dim)]
        rows.append(dict(a=a, b=b, fid=fid, dim=dim, p=test_p(xa, xb, test), A12=a12(xa, xb)))
    r = pd.DataFrame(rows)
    r["p_adj"] = holm(r.p)
    r["outcome"] = [outcome(p, x) for p, x in zip(r.p_adj, r.A12)]
    return r


def friedman(d, dim=None, col="error"):
    """Average Friedman ranks of all algorithms over functions (mean error per function)."""
    sub = d if dim is None else d[d.dim == dim]
    m = sub.groupby(["fid", "dim", "alg"])[col].mean().unstack("alg")
    ranks = m.apply(lambda row: pd.Series(rankdata(row.to_numpy()), index=row.index), axis=1)
    stat, p = friedmanchisquare(*[m[c].to_numpy() for c in m.columns])
    return ranks.mean().sort_values(), stat, p, len(m)


def friedman_posthoc_holm(avg_ranks, n_problems):
    """Holm post-hoc (control = best-ranked algorithm), z-test on Friedman average ranks."""
    from scipy.stats import norm
    k = len(avg_ranks)
    se = np.sqrt(k * (k + 1) / (6.0 * n_problems))
    best = avg_ranks.idxmin()
    others = avg_ranks.drop(best)
    z = (others - avg_ranks[best]) / se
    p = pd.Series(2 * (1 - norm.cdf(np.abs(z))), index=others.index)
    return pd.DataFrame(dict(rank=others, z=z, p=p, p_holm=holm(p.to_numpy()))), best
