"""r16: can the stress damage D = ln(S/C) be predicted before the experiment, and does D-hat help the yield model? (corrected tables; PROTOCOL)."""
import time
from r13_lib import *
cat, num = V.fsets('yield')['REF'][:2]; S.V3F.TE, S.V3F.TFIDF = [], False
BIO = ('compos', 'dose', 'route', 'frequency', 'application', 'biostim', 'microorg', 'strain', 'dujardin', 'n_components', 'microb', 'product', 'live', 'inocul', 'is_B_vs_C')
c1 = [c for c in cat if not any(b in c.lower() for b in BIO) or c in ('f_stress_type',)]; n1 = [c for c in num if not any(b in c.lower() for b in BIO)]
print('stage-1 descriptors', len(c1), len(n1), c1, n1, flush=True)
df = table(); df['D'] = df.mod_lnrr_stress_SvsC.where(df.contrast_type == 'SB_vs_S'); P, Q = [], []


def stage1(tr, te, seed):
    """D-hat for te from stressed training rows with observed D, equal study weight; model and hyper-parameters by inner grouped folds"""
    x = tr[tr.D.notna()].reset_index(drop=True); sp = cv.inner_splits(x.dependency_cluster_id.values, seed=seed); best = None
    for model in GR:
        for hp in GR[model]:
            o = np.empty(len(x))
            for a, b in sp:
                z = x.iloc[a].reset_index(drop=True); o[b] = fitp(model, hp, z, x.iloc[b].reset_index(drop=True), sw(z), c1, n1, seed, 'D')
            e = np.average((x.D.values - o) ** 2, weights=sw(x))
            if best is None or e < best[0]:
                best = (e, model, hp)
    return fitp(best[1], best[2], x, te, sw(x), c1, n1, seed, 'D'), best


def dhat(tr, te, seed):
    """cross-fitted D-hat on tr, out-of-sample on te; unstressed contrasts have D = 0 by design"""
    h = np.zeros(len(tr)); sp = cv.inner_splits(tr.dependency_cluster_id.values, seed=seed + 77)
    for a, b in sp:
        h[b] = stage1(tr.iloc[a].reset_index(drop=True), tr.iloc[b].reset_index(drop=True), seed)[0]
    g, best = stage1(tr, te, seed)
    return np.where(tr.contrast_type == 'B_vs_C', 0, h), np.where(te.contrast_type == 'B_vs_C', 0, g), best


def ridge(tr, te, n_, seed):
    sp = cv.inner_splits(tr.dependency_cluster_id.values, seed=seed); best = None
    for hp in GR['RIDGE']:
        o = np.empty(len(tr))
        for a, b in sp:
            z = tr.iloc[a].reset_index(drop=True); o[b] = fitp('RIDGE', hp, z, tr.iloc[b].reset_index(drop=True), wts(z, 'study'), cat, n_, seed)
        e = np.average((tr.target.values - o) ** 2, weights=sw(tr))
        if best is None or e < best[0]:
            best = (e, hp)
    return fitp('RIDGE', best[1], tr, te, wts(tr, 'study'), cat, n_, seed)


for seed in SEEDS:
    folds = cv.make_folds('cluster', seed)
    for f in range(cv.N_OUTER):
        t0 = time.time(); te = df[df.study_id.map(folds) == f].reset_index(drop=True); tr = df[df.study_id.map(folds) != f].reset_index(drop=True)
        a, b, best = dhat(tr, te, seed + f); tr['Dhat'], te['Dhat'] = a, b
        tr['Dobs'], te['Dobs'] = [x.mod_lnrr_stress_SvsC.where(x.contrast_type == 'SB_vs_S', 0.0) for x in (tr, te)]
        dm = np.average(tr.D.dropna(), weights=sw(tr[tr.D.notna()])); y = te[te.D.notna()]
        Q.append(pd.DataFrame(dict(seed=seed, fold=f, study_id=y.study_id, contrast_id=y.contrast_id, y=y.D, stress=y.h_stress_class, dhat=y.Dhat, mean=dm)))
        o = {'BASELINE_mean': np.full(len(te), tr.target.mean()), 'RIDGE_study': ridge(tr, te, num, seed + f), 'RIDGE_study+Dhat': ridge(tr, te, num + ['Dhat'], seed + f), 'RIDGE_study+Dobs': ridge(tr, te, num + ['Dobs'], seed + f)}
        for m, p in o.items():
            P.append(pd.DataFrame(dict(seed=seed, fold=f, model=m, contrast_id=te.contrast_id, study_id=te.study_id, contrast_type=te.contrast_type, y=te.target, pred=p)))
        print(seed, f, round(time.time() - t0), best[1:], flush=True)
P, Q = pd.concat(P), pd.concat(Q); P.to_parquet(OUT / 'r16_oof.parquet', index=False); Q.to_csv(OUT / 'r16_dhat.csv', index=False)
L = pd.concat([Q.assign(model='mean', pred=Q['mean']), Q.assign(model='dhat', pred=Q.dhat)]); B1 = boot(L, ['dhat'], 'mean'); B1.insert(0, 'what', 'stage 1: D')
B2 = boot(P, ['RIDGE_study', 'RIDGE_study+Dhat', 'RIDGE_study+Dobs'], 'BASELINE_mean'); B2.insert(0, 'what', 'yield vs mean')
B3 = boot(P, ['RIDGE_study+Dhat', 'RIDGE_study+Dobs'], 'RIDGE_study'); B3.insert(0, 'what', 'yield vs Ridge')
Z = pd.concat([B1, B2, B3]); sm = Q.groupby('study_id')[['y', 'dhat', 'mean']].mean(); w = 1 / Q.groupby(['seed', 'study_id']).y.transform('size')
Z.attrs = {}; Z.to_csv(OUT / 'r16_summary.csv', index=False)
mse = lambda e: float((e ** 2 * w).sum() / w.sum()); ybar = float((Q.y * w).sum() / w.sum())
info = dict(studies=int(Q.study_id.nunique()), contrasts=int(Q.contrast_id.nunique()), R2_study_weight=1 - mse(Q.y - Q.dhat) / mse(Q.y - ybar), R2_vs_mean=1 - mse(Q.y - Q.dhat) / mse(Q.y - Q['mean']), r_study_means=float(sm.y.corr(sm.dhat)), rho=float(sm.y.corr(sm.dhat, method='spearman')), sd_D_study_means=float(sm.y.std()))
import json; (OUT / 'r16_info.json').write_text(json.dumps(info, indent=1)); pd.set_option('display.width', 220, 'display.max_columns', 30); print(Z.round(3).to_string()); print(info)
