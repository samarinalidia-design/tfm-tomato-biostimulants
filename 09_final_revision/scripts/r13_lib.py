"""Shared engine of r13/r16: tables, folds and featuriser of the published pipeline; own weights, tuning and bootstrap."""
import sys, os, pathlib, numpy as np, pandas as pd, warnings
warnings.filterwarnings('ignore')
R = pathlib.Path(__file__).resolve().parents[2]; FR = R / 'TFM_FINAL_REVISION'; OUT = FR / 'results/r13'; OUT.mkdir(exist_ok=True)
WHICH = os.environ.get('TABLES', 'corrected')
_a = sys.argv; sys.argv = sys.argv[:1]
V5P = (FR / 'corrected_chain/v5/scripts') if WHICH == 'corrected' else (R / 'TFM_TRAIN_EXPANSION/v5/scripts')
sys.path.insert(0, str(V5P)); import v5_common as V; import v5_02_cv_select as S
sys.argv = _a; cv = V.cv; SEEDS = V.SEEDS
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
GR = {'RIDGE': [dict(alpha=a) for a in (0.1, 1, 10, 100, 1000)], 'RF': [dict(max_features=m, min_samples_leaf=l) for m in (0.33, 0.66) for l in (3, 10)]}


def table():
    df, _ = S.pools('yield', cv.Y, cv.B)
    return df.reset_index(drop=True)


def fold_v(tr, df):
    """variance of df with CV-bar and median n learnt on the rows tr only (study mean CV weighted by n, as in the build script)"""
    L = []
    for s in 'tc':
        L.append(tr[tr['cv_source_' + s] == 'AUTHOR_SD'][['study_id', 'cv_used_' + s, 'n_imp_' + s]].set_axis(['study_id', 'cv', 'n'], axis=1))
    a = pd.concat(L).drop_duplicates(); st = a.groupby('study_id').agg(cv=('cv', 'mean'), n=('n', 'mean')); cvb = float(np.average(st.cv, weights=st.n))
    nn = np.median(np.concatenate([tr.loc[tr['n_imputed_' + s] == 0, 'n_imp_' + s].values for s in 'tc'])); v = 0
    for s in 'tc':
        c = df['cv_used_' + s].where(df['cv_source_' + s] != 'IMPUTED_MEAN_CV', cvb); n = df['n_imp_' + s].where(df['n_imputed_' + s] == 0, nn); v = v + c.astype(float) ** 2 / n.astype(float)
    return v.astype(float).values, cvb, nn


def sw(df):
    return (1 / df.groupby('study_id').study_id.transform('size')).values


def wts(tr, kind):
    if kind == 'none':
        return np.ones(len(tr))
    if kind == 'study':
        return sw(tr) * len(tr) / tr.study_id.nunique()
    t = tr.copy()
    if kind == 'ivw_fold':
        t['v'] = fold_v(tr, tr)[0]
    tau2 = cv.fit_mr(t, t.iloc[:2], 'MR0', 'yield')[3].sigma2.sum()
    return 1 / (t.v.values + tau2)


def fitp(model, hp, tr, te, w, cat, num, seed, target='target'):
    fz = cv.Featurizer(cat, num).fit(tr); kind = 'imputed' if model == 'RF' else 'scaled'
    A, B = fz.transform(tr, kind)[0], fz.transform(te, kind)[0]
    m = RandomForestRegressor(n_estimators=300, n_jobs=-1, random_state=seed, **hp) if model == 'RF' else Ridge(**hp)
    return m.fit(A, tr[target].values.astype(float), sample_weight=w).predict(B)


def boot(P, models, base, B=4000, seed=7):
    """change vs base (%) with equal study weight and over contrasts, study bootstrap"""
    P = P.assign(e2=(P.y - P.pred) ** 2); T = {m: g.groupby('study_id').e2.agg(['sum', 'size', 'mean']) for m, g in P.groupby('model') if m in set(models) | {base}}
    st = T[base].index; ix = np.random.default_rng(seed).integers(0, len(st), (B, len(st))); rows = []
    fs = lambda t, i=slice(None): np.sqrt(t['mean'].values[i].mean(-1)); fc = lambda t, i=slice(None): np.sqrt(t['sum'].values[i].sum(-1) / t['size'].values[i].sum(-1))
    for m in models:
        t = T[m].reindex(st); r = dict(model=m, base=base)
        for n, f in (('study', fs), ('contrast', fc)):
            d = 100 * (f(t, ix) / f(T[base], ix) - 1)
            r.update({f'RMSE_{n}': float(f(t)), f'd_{n}': 100 * (float(f(t)) / float(f(T[base])) - 1), f'd_{n}_lo': np.quantile(d, .025), f'd_{n}_hi': np.quantile(d, .975)})
        r['better'] = int((t['mean'] < T[base]['mean']).sum()); r['studies'] = len(st); rows.append(r)
    return pd.DataFrame(rows)
