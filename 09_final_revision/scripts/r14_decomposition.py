"""r14: where the prediction error sits (study mean / contrast type within study / rest) and comparison with type-specific means.
Stored out-of-fold and TEST predictions of the main analysis; baselines estimated on training rows only (see PROTOCOL)."""
from fstyle import *
T14 = OUT / 'r13'; T14.mkdir(exist_ok=True); NB = 4000
MOD = {'yield': 'RIDGE_REF', 'biomass': 'RIDGE_REF', 'chlorophyll': 'RF_REF_wn'}


def eb(tr):
    """type x stress-class means of study means, shrunk to the study-weighted type mean (method-of-moments variance between cells)"""
    s = tr.groupby(['contrast_type', 'h_stress_class', 'study_id']).y.mean().reset_index(); out = {}
    for t, g in s.groupby('contrast_type'):
        m = g.groupby('study_id').y.mean().mean(); c = g.groupby('h_stress_class').y.agg(['mean', 'size', 'var'])
        s2 = np.nansum((c['size'] - 1) * c['var'].fillna(0)) / max((c['size'] - 1).sum(), 1)
        tb = max(((c['mean'] - m) ** 2 * c['size']).sum() / c['size'].sum() - s2 / c['size'].mean(), 0) if len(c) > 1 else 0
        out[t] = (m, {k: m + (tb / (tb + s2 / r['size']) if tb > 0 else 0) * (r['mean'] - m) for k, r in c.iterrows()})
    return out


def base(tr, te):
    tr = tr.reset_index(drop=True); swt = 1 / tr.groupby('study_id').y.transform('size'); swty = 1 / tr.groupby(['study_id', 'contrast_type']).y.transform('size')
    o = {'MEAN_study': np.full(len(te), np.average(tr.y, weights=swt))}
    tc = tr.groupby('contrast_type').y.mean(); o['TYPE_contrast'] = te.contrast_type.map(tc).values
    ts = {t: np.average(g.y, weights=swty.loc[g.index]) for t, g in tr.groupby('contrast_type')}; o['TYPE_study'] = te.contrast_type.map(ts).values
    E = eb(tr); o['TYPE_STRESS_shrunk'] = np.array([E[t][1].get(s, E[t][0]) for t, s in zip(te.contrast_type, te.h_stress_class)])
    return o


def tab(ep, role='train'):
    t = train(ep, role)
    if 'contrast_id' not in t:
        t = t.reset_index(drop=True); t['contrast_id'] = np.arange(len(t)).astype(str)
    t['contrast_id'] = t.contrast_id.astype(str); t['y'] = t.effect.astype(float)
    return t


def preds(ep, role):
    t = tab(ep)
    if role == 'CV':
        P = cv_oof(ep); P = P[P.model.isin(['BASELINE_mean', 'MR0', MOD[ep]])].copy(); P['study_id'] = P.study_id.astype(str); P['contrast_id'] = P.contrast_id.astype(str); L = []
        for (s, f), g in P[P.model == 'BASELINE_mean'].groupby(['seed', 'fold']):
            te = t.set_index('contrast_id').loc[g.contrast_id].reset_index(); tr = t[~t.study_id.isin(te.study_id)]
            assert np.allclose(te.y.values, g.y.values)
            for m, p in base(tr, te).items():
                L.append(pd.DataFrame(dict(seed=s, fold=f, model=m, contrast_id=te.contrast_id, study_id=te.study_id, y=te.y, pred=p)))
        P = pd.concat([P[['seed', 'fold', 'model', 'contrast_id', 'study_id', 'y', 'pred']]] + L)
        x = t.set_index('contrast_id')
    else:
        P = test_pred(ep); P = P[P.model.isin(['BASELINE_mean', 'MR0', MOD[ep]])].copy(); P['study_id'] = P.study_id.astype(str); P['contrast_id'] = P.contrast_id.astype(str); P['seed'] = 0
        x = tab(ep, 'test').set_index('contrast_id')
        if not P.contrast_id.isin(x.index).all():
            raise SystemExit(f'{ep}: TEST ids do not match')
    P['contrast_type'] = P.contrast_id.map(x.contrast_type); P['h_stress_class'] = P.contrast_id.map(x.h_stress_class)
    if role == 'CV' and ep == 'yield':
        P['yield_tier'] = P.contrast_id.map(x.yield_tier)
    if role == 'TEST':
        g = P[P.model == 'BASELINE_mean']; P = pd.concat([P] + [g.assign(model=m, pred=p) for m, p in base(t, g).items()])
    return P


def parts(g):
    """per study: squared study-mean error (A), type difference within study (T), rest (W), total (E)"""
    g = g.assign(e=g.y - g.pred); g['em'] = g.groupby(['seed', 'study_id']).e.transform('mean'); g['et'] = g.groupby(['seed', 'study_id', 'contrast_type']).e.transform('mean')
    g = g.assign(A=g.em ** 2, T=(g.et - g.em) ** 2, W=(g.e - g.et) ** 2, E=g.e ** 2)
    return g.groupby('study_id')[['A', 'T', 'W', 'E']].agg(['mean', 'sum', 'size'])


rows, sub, tier = [], [], []
for ep in EPS:
    for role in ('CV', 'TEST'):
        P = preds(ep, role); assert P.contrast_type.notna().all()
        X = {m: parts(g) for m, g in P.groupby('model')}; st = X['BASELINE_mean'].index; ix = np.random.default_rng(7).integers(0, len(st), (NB, len(st)))
        for m, x in X.items():
            x = x.reindex(st); b = X['BASELINE_mean'].reindex(st); r = dict(endpoint=ep, role=role, model=m, studies=len(st))
            for c in 'ATWE':
                for wn, f in (('study', lambda z, i=slice(None): z[c]['mean'].values[i].mean(-1)), ('contrast', lambda z, i=slice(None): z[c]['sum'].values[i].sum(-1) / z[c]['size'].values[i].sum(-1))):
                    v, v0 = f(x), f(b); d = 100 * (f(x, ix) / np.maximum(f(b, ix), 1e-12) - 1)
                    r.update({f'{c}_{wn}': v, f'{c}_{wn}_d': 100 * (v / v0 - 1), f'{c}_{wn}_lo': np.quantile(d, .025), f'{c}_{wn}_hi': np.quantile(d, .975)})
            rows.append(r)
        for t in ('SB_vs_S', 'B_vs_C', 'ALL'):
            Q = P if t == 'ALL' else P[P.contrast_type == t]
            for bs in ('BASELINE_mean', 'TYPE_contrast', 'TYPE_study', 'TYPE_STRESS_shrunk'):
                A = {m: g.assign(e2=(g.y - g.pred) ** 2).groupby('study_id').e2.agg(['sum', 'size', 'mean']) for m, g in Q.groupby('model')}
                s2 = A[bs].index; jx = np.random.default_rng(7).integers(0, len(s2), (NB, len(s2)))
                for m in A:
                    if m == bs:
                        continue
                    z = A[m].reindex(s2); r = dict(endpoint=ep, role=role, subset=t, base=bs, model=m, studies=len(s2), contrasts=Q.contrast_id.nunique(), obs_mean=Q[Q.model == m].y.mean(), pred_mean=Q[Q.model == m].pred.mean())
                    for wn, f in (('study', lambda q, i=slice(None): np.sqrt(q['mean'].values[i].mean(-1))), ('contrast', lambda q, i=slice(None): np.sqrt(q['sum'].values[i].sum(-1) / q['size'].values[i].sum(-1)))):
                        d = 100 * (f(z, jx) / f(A[bs], jx) - 1)
                        r.update({f'RMSE_{wn}': f(z), f'base_{wn}': f(A[bs]), f'd_{wn}': 100 * (f(z) / f(A[bs]) - 1), f'd_{wn}_lo': np.quantile(d, .025), f'd_{wn}_hi': np.quantile(d, .975)})
                    r['better'] = int((z['mean'] < A[bs]['mean']).sum()); sub.append(r)
        if ep == 'yield' and role == 'CV':
            for k, Q in P.groupby('yield_tier'):
                if Q.study_id.nunique() < 8:
                    continue
                for m in ('BASELINE_mean', 'RIDGE_REF', 'TYPE_study'):
                    g = Q[Q.model == m]; e = (g.y - g.pred) ** 2
                    tier.append(dict(tier=k, model=m, studies=g.study_id.nunique(), contrasts=g.contrast_id.nunique(), RMSE_contrast=np.sqrt(e.mean()), RMSE_study=np.sqrt(e.groupby(g.study_id).mean().mean()), obs_mean=g.y.mean(), pred_mean=g.pred.mean()))
D, S, Z = pd.DataFrame(rows), pd.DataFrame(sub), pd.DataFrame(tier)
D.to_csv(T14 / 'r14_decomposition.csv', index=False); S.to_csv(T14 / 'r14_subsets.csv', index=False); Z.to_csv(T14 / 'r14_tiers.csv', index=False)
pd.set_option('display.width', 260, 'display.max_columns', 60, 'display.max_rows', 400)
print(D[['endpoint', 'role', 'model', 'studies'] + [f'{c}_study{k}' for c in 'ATWE' for k in ('', '_d', '_lo', '_hi')]].round(3).to_string())
keep = list(MOD.values()) + ['TYPE_study', 'TYPE_contrast', 'TYPE_STRESS_shrunk', 'MEAN_study']
print(S[S.model.isin(keep) & (S.base != 'TYPE_contrast')][['endpoint', 'role', 'subset', 'base', 'model', 'studies', 'contrasts', 'obs_mean', 'pred_mean', 'RMSE_contrast', 'base_contrast', 'd_contrast', 'd_contrast_lo', 'd_contrast_hi', 'd_study', 'd_study_lo', 'd_study_hi', 'better']].round(3).to_string())
print(Z.round(3).to_string())
