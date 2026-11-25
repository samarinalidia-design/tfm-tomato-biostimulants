"""r05: the secondary analyses that existed only for yield / biomass, repeated for the two chlorophyll endpoints with the same
definitions: S x B interaction, stress-damage gradient, choice between arms, data-preparation sensitivity, permutation importance.
Usage: r05_chl_parity.py inter gradient choice | sens chlorophyll | imp chl_index ...
"""
import sys, pathlib, json, importlib.util
import numpy as np, pandas as pd
from scipy import stats
R = pathlib.Path(__file__).resolve().parents[2]; OUT = R / 'TFM_FINAL_REVISION/results'; C8 = R / 'TFM_GITHUB_REPO/08_chlorophyll_target'
EPS = ['chlorophyll', 'chl_index']


def load(ep, role):
    d = pd.read_parquet(C8 / f'data/{role}_{ep}_V8.parquet'); d = d[d.in_default == 1].copy(); d['study_id'] = d.study_id.astype(str)
    return d.reset_index(drop=True)


def inter():
    out, pooled = [], []
    for ep in EPS:
        for role in ('train', 'test'):
            d = load(ep, role); k = ['study_id', 'experiment_key', 'bio_code', 'chl_measure_kind', 'chl_basis']
            b = d[d.contrast_type == 'B_vs_C'].groupby(k, dropna=False).effect.mean().rename('eb').reset_index()
            s = d[d.contrast_type == 'SB_vs_S'].merge(b, on=k, how='inner'); s['I'] = s.effect - s.eb
            sm = s.groupby('study_id').I.agg(['mean', 'size']).reset_index()
            out.append(pd.DataFrame(dict(endpoint=ep, role=role, study_id=sm.study_id, effect=sm['mean'], k=sm['size'])))
            if len(sm) > 2:
                t = stats.t.interval(0.95, len(sm) - 1, sm['mean'].mean(), stats.sem(sm['mean']))
                pooled.append(dict(endpoint=ep, role=role, type='SxB', studies=len(sm), k=int(sm['size'].sum()), mean_of_study_means=sm['mean'].mean(),
                                   ci_lo=t[0], ci_hi=t[1], positive=int((sm['mean'] > 0).sum())))
    pd.concat(out).to_csv(OUT / 'r05_chl_SxB_studies.csv', index=False); P = pd.DataFrame(pooled); P.to_csv(OUT / 'r05_chl_SxB_pooled.csv', index=False)
    print(P.assign(pct=100 * (np.exp(P.mean_of_study_means) - 1), lo=100 * (np.exp(P.ci_lo) - 1), hi=100 * (np.exp(P.ci_hi) - 1)).round(3).to_string())


def attach_svc(x, ep, role):
    """D = ln(S/C) of the same study, experiment, measure, unit and basis, matched on the stressed untreated arm."""
    a = pd.read_csv(C8 / f"data/{'all' if role == 'train' else 'test'}_contrasts.csv", low_memory=False); a['study_id'] = a.study_id.astype(str)
    a = a[a.contrast_type == 'S_vs_C']; k = ['study_id', 'experiment_key', 'endpoint', 'measure', 'basis', 'arm_key_t']
    m = a.groupby(k, dropna=False).lnRR.mean()
    x = x[x.contrast_type == 'SB_vs_S'].copy()
    ek = list(zip(x.study_id, x.experiment_key, x.endpoint, x.measure, x.basis if 'basis' in x else x.chl_basis, x.arm_key_c))
    x['D'] = [m.get(z, np.nan) for z in ek]
    return x[x.D.notna()]


def gradient():
    rows, allsm = [], []
    for ep in EPS:
        for role in ('train', 'test'):
            x = load(ep, role); x = attach_svc(x, ep, role)
            x['R'] = x.effect; x['vS'] = x.var_lnrr_imp / 2
            sm = x.groupby('study_id').agg(D=('D', 'mean'), R=('R', 'mean'), vS=('vS', 'mean'), k=('R', 'size')).reset_index()
            sm['endpoint'], sm['role'] = ep, role.upper(); allsm.append(sm)
            if len(sm) < 4:
                continue
            sl = stats.linregress(sm.D, sm.R); rng = np.random.default_rng(0); bs = []
            for _ in range(2000):
                q = sm.iloc[rng.integers(0, len(sm), len(sm))]
                if q.D.nunique() > 2:
                    bs.append(stats.linregress(q.D, q.R).slope)
            rl = (lambda z: z.R / -z.D)(sm[sm.D < -0.05])
            rows.append(dict(endpoint=ep, role=role.upper(), studies=len(sm), slope=sl.slope, slope_ci_lo=np.quantile(bs, .025), slope_ci_hi=np.quantile(bs, .975),
                             intercept=sl.intercept, R2=sl.rvalue ** 2, null_artefact_slope_approx=-sm.vS.mean() / sm.D.var(), studies_damaged=len(rl),
                             recovered_share_median=rl.median(), recovered_share_iqr=f'{rl.quantile(.25):.2f}-{rl.quantile(.75):.2f}'))
    pd.concat(allsm).to_csv(OUT / 'r05_chl_gradient_studies.csv', index=False); G = pd.DataFrame(rows); G.to_csv(OUT / 'r05_chl_gradient.csv', index=False); print(G.round(3).to_string())


def choice():
    out = []
    MODELS = {'RIDGE_REF_wivw_re': 'Ridge', 'RF_REF_wivw_re': 'RF', 'RF_REF_wn': 'RF equal study weight'}
    for ep in EPS:
        d = load(ep, 'train')
        O = pd.read_parquet(C8 / f'results/c09_oof_{ep}.parquet')
        if 'contrast_id' not in d:
            d['contrast_id'] = np.arange(len(d)).astype(str)
        Rg = []; Pr = []
        for seed in (11, 22, 33):
            o = O[(O.seed == seed) & O.model.isin(MODELS)].pivot_table(index='contrast_id', columns='model', values='pred'); x0 = d.join(o, on='contrast_id')
            fold = O[(O.seed == seed) & (O.model == 'MR0')].set_index('contrast_id').fold; x0['fold'] = x0.contrast_id.map(fold)
            x0['CLASS_PRIOR'] = np.nan
            for f in sorted(x0.fold.dropna().unique()):
                tr = x0[x0.fold != f]; sm = tr.groupby(['h2_dujardin', 'study_id']).effect.mean().groupby(level=0).mean(); g0 = tr.groupby('study_id').effect.mean().mean()
                x0.loc[x0.fold == f, 'CLASS_PRIOR'] = x0.loc[x0.fold == f, 'h2_dujardin'].map(sm).fillna(g0)
            x0['g'] = x0.study_id + '|' + x0.experiment_key.astype(str) + '|' + x0.arm_key_c.astype(str) + '|' + x0.chl_measure_kind.astype(str) + '|' + x0.chl_basis.astype(str)
            for g, x in x0.groupby('g'):
                x = x.drop_duplicates('arm_key_t').reset_index(drop=True)
                if len(x) < 2:
                    continue
                y = x.effect.values
                for m in list(MODELS) + ['CLASS_PRIOR']:
                    p = x[m].values
                    if np.isnan(p).any():
                        continue
                    ch = np.flatnonzero(p == p.max()); Rg.append(dict(seed=seed, study_id=x.study_id[0], model=m, multi=int(x.h2_dujardin.nunique() > 1), regret=y.max() - y[ch].mean(), rnd=y.max() - y.mean()))
                    for i in range(len(x)):
                        for j in range(i + 1, len(x)):
                            if str(x.bio_code[i]) == str(x.bio_code[j]):
                                continue
                            dd = y[i] - y[j]; dp = p[i] - p[j]; se = np.sqrt(x.var_lnrr_imp[i] / 2 + x.var_lnrr_imp[j] / 2)
                            Pr.append(dict(seed=seed, study_id=x.study_id[0], model=m, diff=int(x.h2_dujardin[i] != x.h2_dujardin[j]), dec=int(abs(dd) > 1.96 * se), c=0.5 if dp == 0 or dd == 0 else float(np.sign(dp) == np.sign(dd))))
        Pr, Rg = pd.DataFrame(Pr), pd.DataFrame(Rg); rng = np.random.default_rng(0)

        def bm(v):
            v = v.values; b = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(2000)]; return v.mean(), np.quantile(b, .025), np.quantile(b, .975)
        for m, g in Pr.groupby('model'):
            for sub, s in (('all pairs', g), ('different class', g[g['diff'] == 1]), ('decisive pairs', g[g.dec == 1]), ('decisive, different class', g[(g.dec == 1) & (g['diff'] == 1)])):
                if s.study_id.nunique() < 3:
                    continue
                v = s.groupby(['seed', 'study_id']).c.mean().groupby('study_id').mean(); a = bm(v)
                out.append(dict(endpoint=ep, model=m, subset=sub, metric='correct', value=a[0], ci_lo=a[1], ci_hi=a[2], studies=len(v), pairs=int(len(s) / 3)))
        for m, g in Rg.groupby('model'):
            for sub, s in (('all sets', g), ('multi-class sets', g[g.multi == 1])):
                ps = s.groupby(['seed', 'study_id'])[['regret', 'rnd']].mean().groupby('study_id').mean()
                for met, v in (('regret', ps.regret), ('regret_random', ps.rnd), ('regret_minus_random', ps.regret - ps.rnd)):
                    a = bm(v); out.append(dict(endpoint=ep, model=m, subset=sub, metric=met, value=a[0], ci_lo=a[1], ci_hi=a[2], studies=len(ps), pairs=int(len(s) / 3)))
    S = pd.DataFrame(out); S.to_csv(OUT / 'r05_chl_choice.csv', index=False)
    print(S[S.metric == 'correct'].round(3).to_string()); print(S[S.metric != 'correct'].round(3).to_string())


def engine(ep):
    sys.argv = ['c09', ep]
    spec = importlib.util.spec_from_file_location('c09', C8 / 'scripts/c09_cv_three_targets.py'); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
    return c


def sens(ep):
    c = engine(ep); cv = c.cv; T = c.T.copy()
    from v5_13_sensitivity import SCMeta
    T['sc'] = T.study_id + '|' + T.experiment_key.astype(str) + '|' + T.arm_key_c.astype(str)
    st = T.variance_status.astype(str); imp = st.str.contains('IMPUTED'); one = st.str.count('IMPUTED')
    const = {'chlorophyll': 'CHL_CONTENT', 'chl_index': 'CHL_INDEX'}[ep]
    fz = json.loads((C8 / 'freeze/MODEL_FREEZE_CHL.json').read_text(encoding='utf-8'))['variance_imputation_from_train']; cvb, nb = fz['cv_bar_by_endpoint'][const], fz['median_n']
    nt, nc = T.n_t.fillna(nb), T.n_c.fillna(nb)

    def scen(nm):
        x = T.copy(); cov = True; keep = pd.Series(True, index=x.index)
        if nm == 'VAR_CVBAR_ALL':
            x['v'] = cvb ** 2 / nt + cvb ** 2 / nc
        elif nm.startswith('VAR_IMPUTED_x'):
            x.loc[imp, 'v'] *= float(nm.split('x')[1]) ** 2
        elif nm == 'N_IMPUTED_3':
            m = (T.n_t.isna() | T.n_c.isna()); x.loc[m, 'v'] *= nb / 3
        elif nm == 'SC_NO_COVARIANCE':
            cov = False
        elif nm == 'SC_ONE_PER_CONTROL':
            keep = ~x.duplicated('sc')
        elif nm == 'AUTHOR_SD_ONLY':
            keep = st.eq('REPORTED|REPORTED')
        elif nm == 'DEF_KNOWN':
            keep = x.chl_basis.isin(['FRESH_MASS', 'DRY_MASS']) if ep == 'chlorophyll' else x.chl_measure_kind.eq('SPAD')
        elif nm == 'DEF_NO_UNSPECIFIED':
            keep = x.is_computed_total.eq(0) if ep == 'chlorophyll' else ~st.str.contains('ASSUMED')
        return x[keep].reset_index(drop=True), cov
    rows = []
    M, W = ('RF', 'n') if ep == 'chlorophyll' else ('RF', 'ivw_re')
    for nm in ['MAIN', 'VAR_CVBAR_ALL', 'VAR_IMPUTED_x0.5', 'VAR_IMPUTED_x1.5', 'N_IMPUTED_3', 'SC_NO_COVARIANCE', 'SC_ONE_PER_CONTROL', 'AUTHOR_SD_ONLY', 'DEF_KNOWN', 'DEF_NO_UNSPECIFIED']:
        x, cov = scen(nm); x['w_n'] = 1.0 / x.groupby('study_id').target.transform('size')
        vb = {}
        for s, ix in x.groupby('study_id').indices.items():
            V = np.diag(x.v.values[ix]).astype(float)
            if cov:
                q = x.sc.values[ix]
                for a in range(len(ix)):
                    for b in range(a + 1, len(ix)):
                        if q[a] == q[b]:
                            V[a, b] = V[b, a] = min(x.v.values[ix[a]], x.v.values[ix[b]]) / 2
            vb[s] = V
        m = SCMeta().fit(x.target.values, vb, x.study_id.values, x.exp_uid.values, np.ones((len(x), 1))); se = np.sqrt(m.vcov[0, 0]); t = stats.t.ppf(.975, max(m.k - 1, 1))
        base = dict(endpoint=ep, scenario=nm, studies=x.study_id.nunique(), contrasts=len(x), mu=m.b[0], ci_lo=m.b[0] - t * se, ci_hi=m.b[0] + t * se)
        folds = cv.make_folds('cluster', 11); P = []
        for f in range(cv.N_OUTER):
            tr = x[x.study_id.map(folds) != f].reset_index(drop=True); te = x[x.study_id.map(folds) == f].reset_index(drop=True)
            if not len(te):
                continue
            mu, lo, hi, m0, _ = cv.fit_mr(tr, te, 'MR0', 'biomass'); tau2 = m0.sigma2.sum(); mean = tr.target.mean(); hw = np.quantile(np.abs(tr.target - mean), .95)
            c.r5.V3Featurizer.TE, c.r5.V3Featurizer.TFIDF = [], False
            p, l, h, *_ = cv.fit_predict_ml(M, tr, te, c.cat, c.num, W, tau2, 'cluster', 11 + f)
            for k, (a, b1, b2) in {'BASELINE_mean': (np.full(len(te), mean), np.full(len(te), mean - hw), np.full(len(te), mean + hw)), 'MR0': (mu, lo, hi), 'ML': (p, l, h)}.items():
                P.append(pd.DataFrame(dict(model=k, y=te.target, pred=a, lo=b1, hi=b2)))
        P = pd.concat(P)
        rm = {k: np.sqrt(((g.pred - g.y) ** 2).mean()) for k, g in P.groupby('model')}
        for k, g in P.groupby('model'):
            rows.append(dict(base, model=k, RMSE=rm[k], RMSE_mean=rm['BASELINE_mean'], ridge_gain_pct=100 * (rm[k] / rm['BASELINE_mean'] - 1), coverage95=((g.y >= g.lo) & (g.y <= g.hi)).mean()))
        print(ep, nm, len(x), round(100 * (np.exp(m.b[0]) - 1), 1), {k: round(v, 3) for k, v in rm.items()}, flush=True)
        pd.DataFrame(rows).to_csv(OUT / f'r05_sens_{ep}.csv', index=False)


def imp(ep):
    c = engine(ep); cv = c.cv; T = c.T; folds = cv.make_folds('cluster', 11); rows = []
    M, W = ('RF', 'n') if ep == 'chlorophyll' else ('RF', 'ivw_re')
    raw = list(dict.fromkeys(c.cat + c.num))
    for f in range(cv.N_OUTER):
        tr = T[T.study_id.map(folds) != f].reset_index(drop=True); te = T[T.study_id.map(folds) == f].reset_index(drop=True)
        tau2 = cv.fit_mr(tr, te, 'MR0', 'biomass')[3].sigma2.sum(); c.r5.V3Featurizer.TE, c.r5.V3Featurizer.TFIDF = [], False
        _, _, _, hp, (m, cols) = cv.fit_predict_ml(M, tr, te, c.cat, c.num, W, tau2, 'cluster', 11 + f)
        fz = cv.Featurizer(c.cat, c.num).fit(tr); _, kind = cv.make_model(M, json.loads(hp), 11 + f)
        pr = lambda z: m.predict(fz.transform(z, kind)[0]); b = np.sqrt(np.mean((pr(te) - te.target) ** 2)); rng = np.random.default_rng(f)
        for col in raw:
            inc = []
            for _ in range(3):
                z = te.copy(); z[col] = z[col].values[rng.permutation(len(z))]; inc.append(np.sqrt(np.mean((pr(z) - te.target) ** 2)) - b)
            rows.append(dict(endpoint=ep, model=M, fold=f, feature=col, dRMSE=np.mean(inc)))
        print(ep, 'imp', f, flush=True)
    g = pd.DataFrame(rows).groupby(['endpoint', 'model', 'feature']).dRMSE.agg(['mean', 'std']).reset_index().sort_values('mean', ascending=False)
    g.to_csv(OUT / f'r05_importance_{ep}.csv', index=False); print(g.head(12).round(4).to_string())


if __name__ == '__main__':
    a = sys.argv[1:]
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
    if a[0] in ('sens', 'imp'):
        globals()[a[0]](a[1])
    else:
        for z in a:
            globals()[z]()
