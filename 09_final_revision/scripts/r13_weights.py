"""r13: training weights for yield (see results/r13/PROTOCOL_r13_r16.md). Environment: TABLES=corrected|frozen"""
import time
from r13_lib import *
cat, num = V.fsets('yield')['REF'][:2]; S.V3F.TE, S.V3F.TFIDF = [], False
TIM = ['h3_application_phase_ord', 'h3_stress_onset_phase_ord', 'h3_phase_app_minus_stress', 'h2_stress_duration_days']
df = table(); print(WHICH, len(df), df.study_id.nunique(), flush=True); W = ['ivw_global', 'ivw_fold', 'none', 'study']; P, SEL, C = [], [], []
for seed in SEEDS:
    folds = cv.make_folds('cluster', seed)
    for f in range(cv.N_OUTER):
        t0 = time.time(); te = df[df.study_id.map(folds) == f].reset_index(drop=True); tr = df[df.study_id.map(folds) != f].reset_index(drop=True)
        sp = cv.inner_splits(tr.dependency_cluster_id.values, seed=seed + f)
        s_in = sw(tr); wo = {k: wts(tr, k) for k in W}; C.append((seed, f) + fold_v(tr, te)[1:]); wi = [{k: wts(tr.iloc[a].reset_index(drop=True), k) for k in W} for a, b in sp]
        R_ = {'BASELINE_mean': np.empty(len(tr)), 'MEAN_study': np.empty(len(tr))}
        for a, b in sp:
            x = tr.iloc[a]; R_['BASELINE_mean'][b] = x.target.mean(); R_['MEAN_study'][b] = np.average(x.target, weights=sw(x))
        G = {}
        for key, n_ in {'': num, '+timing': num + TIM}.items():
            for model in GR:
                if key and model == 'RF':
                    continue
                for w in (W if not key else ['study']):
                    best = {}
                    for hp in GR[model]:
                        o = np.empty(len(tr))
                        for i, (a, b) in enumerate(sp):
                            o[b] = fitp(model, hp, tr.iloc[a].reset_index(drop=True), tr.iloc[b].reset_index(drop=True), wi[i][w], cat, n_, seed + f)
                        e = (tr.target.values - o) ** 2
                        for mt, q in (('study', np.average(e, weights=s_in)), ('contrast', e.mean())):
                            if mt not in best or q < best[mt][0]:
                                best[mt] = (q, hp)
                    G[f'{model}|{w}{key}'] = (model, w, n_, best)
        outp = {'BASELINE_mean': np.full(len(te), tr.target.mean()), 'MEAN_study': np.full(len(te), np.average(tr.target, weights=s_in))}
        for nm, (model, w, n_, best) in G.items():
            outp[nm] = fitp(model, best['study'][1], tr, te, wo[w], cat, n_, seed + f)
            outp[nm + '#c'] = outp[nm] if best['contrast'][1] == best['study'][1] else fitp(model, best['contrast'][1], tr, te, wo[w], cat, n_, seed + f)
        for mt, wq, suf in (('study', s_in, ''), ('contrast', np.ones(len(tr)), '#c')):
            q = {m: np.average((tr.target.values - R_[m]) ** 2, weights=wq) for m in R_}; q.update({nm: g[3][mt][0] for nm, g in G.items() if 'timing' not in nm})
            cx = {m: 0 if m in R_ else (1 if m.startswith('RIDGE') else 2) for m in q}; mn = min(q.values())
            s = sorted((cx[m], v, m) for m, v in q.items() if np.sqrt(v) <= np.sqrt(mn) * 1.01)[0][2]
            outp['PROCEDURE_' + mt] = outp[s] if s in R_ else outp[s + suf]; SEL.append((seed, f, mt, s))
        for m, p in outp.items():
            P.append(pd.DataFrame(dict(seed=seed, fold=f, model=m, contrast_id=te.contrast_id, study_id=te.study_id, contrast_type=te.contrast_type, y=te.target, pred=p)))
        print(WHICH, seed, f, round(time.time() - t0), SEL[-2:], C[-1], flush=True)
P = pd.concat(P); P.to_parquet(OUT / f'r13_oof_{WHICH}.parquet', index=False)
pd.DataFrame(SEL, columns=['seed', 'fold', 'metric', 'selected']).to_csv(OUT / f'r13_selected_{WHICH}.csv', index=False)
pd.DataFrame(C, columns=['seed', 'fold', 'CV_bar', 'median_n']).to_csv(OUT / f'r13_constants_{WHICH}.csv', index=False)
Q = boot(P, [m for m in P.model.unique() if m != 'BASELINE_mean'], 'BASELINE_mean'); Q.to_csv(OUT / f'r13_summary_{WHICH}.csv', index=False)
pd.set_option('display.width', 220, 'display.max_columns', 30); print(Q.round(3).to_string())
D = pd.DataFrame([boot(P, [f'{m}|{w}'], f'{m}|ivw_global').iloc[0] for m in GR for w in W[1:]] + [boot(P, ['RIDGE|study+timing'], 'RIDGE|study').iloc[0]])
D.to_csv(OUT / f'r13_vs_published_weights_{WHICH}.csv', index=False); print(D.round(3).to_string())
