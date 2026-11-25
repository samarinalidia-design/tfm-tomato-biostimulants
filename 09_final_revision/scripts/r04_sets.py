"""r04: long table of analysis subsets for the generic three-level pooling (r04_pool.R)."""
import pathlib, numpy as np, pandas as pd, sqlite3
from scipy.stats import spearmanr
R = pathlib.Path(__file__).resolve().parents[2]; OUT = R / 'TFM_FINAL_REVISION/results'; C8 = R / 'TFM_GITHUB_REPO/08_chlorophyll_target/data'
DB = R / 'TFM_A399_Agent_System_v2_2_2026-10-19/TFM_AGENT_SYSTEM_v2_2/exports/DATA_FREEZE_20261113T112939135807Z/TFM_DATABASE_CLASS_A_FINAL.sqlite'
con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
rob = pd.read_sql('select study_id,experiment_key,domain,judgement from risk_of_bias', con); rob['study_id'] = rob.study_id.astype(str)
L = []


def add(x, ep, name, v='var_lnrr_imp', covc=None):
    x = x[np.isfinite(x.effect) & (x[v] > 0)]
    L.append(pd.DataFrame(dict(endpoint=ep, set=name, contrast_id=x.contrast_id.astype(str), study_id=x.study_id.astype(str), yi=x.effect, vi=x[v],
                               sc=x['sc'].astype(str), covc=(x.cv_used_c ** 2 / x.n_imp_c) if covc is None else x[covc])))


for ep, f in (('yield', 'yield'), ('biomass', 'dry_biomass')):
    d = pd.read_parquet(R / f'TFM_TRAIN_EXPANSION/v5/data/train_{f}.parquet'); d = d[d.in_default == 1].copy(); d['study_id'] = d.study_id.astype(str)
    d['sc'] = d.shared_control_id.fillna(d.contrast_id)
    add(d, ep, 'TRAIN_primary'); add(d[d.contrast_type == 'SB_vs_S'], ep, 'SB_vs_S'); add(d[d.contrast_type == 'B_vs_C'], ep, 'B_vs_C')
    key = list(zip(d.study_id, d.experiment_key.astype(str).str.replace(r'_20\d\d$', '', regex=True)))

    def judged(dom, js):
        h = set(map(tuple, rob[rob.domain.isin(dom) & rob.judgement.isin(js)][['study_id', 'experiment_key']].values))
        return np.array([z in h for z in key])
    doms = {'experimental unit': ['experimental_unit'], 'pseudoreplication': ['pseudoreplication'], 'unit of analysis': ['unit_of_analysis'],
            'co-interventions': ['co_interventions'], 'selective reporting': ['selective_reporting']}
    for n, dm in doms.items():
        add(d[~judged(dm, ['high'])], ep, 'RoB: no high risk, ' + n)
    add(d[~judged(['experimental_unit', 'pseudoreplication', 'unit_of_analysis', 'co_interventions'], ['high'])], ep, 'RoB: no high risk in any of the four domains')
    add(d[judged(['experimental_unit'], ['low', 'some_concerns'])], ep, 'RoB: experimental unit judged (low/some concerns)')
    add(d[judged(['pseudoreplication'], ['low', 'some_concerns'])], ep, 'RoB: replication judged (low/some concerns)')
    pr = d.cv_source_t.isin(['STUDY_PRINTED_CV_PCT', 'STUDY_PRINTED_LSD']) | d.cv_source_c.isin(['STUDY_PRINTED_CV_PCT', 'STUDY_PRINTED_LSD'])
    add(d[~pr], ep, 'VAR: printed ANOVA CV / LSD excluded')
    alt = d.copy()      # the printed CV read as the CV of every arm (the reading that Table 6 must exclude)
    for s in ('t', 'c'):
        m = alt['cv_source_' + s] == 'STUDY_PRINTED_CV_PCT'
        val = alt['dispersion_type_reported_raw_' + s].astype(str).str.extract(r'CV[^0-9]*([0-9]+(?:\.[0-9]+)?)')[0].astype(float) / 100
        alt.loc[m, 'cv_used_' + s] = val[m]
    alt['va'] = alt.cv_used_t ** 2 / alt.n_imp_t + alt.cv_used_c ** 2 / alt.n_imp_c; add(alt, ep, 'VAR: printed CV read as arm CV', v='va')
    add(d[(d.n_imputed_t == 0) & (d.n_imputed_c == 0)], ep, 'VAR: reported n only'); add(d[d.variance_from_author_sd == 1], ep, 'VAR: author SD/SE and n only')
    if ep == 'yield':
        o = d.copy(); m = (o.study_id == '112'); o.loc[m, 'contrast_type'] = 'SB_vs_S'
        add(o[o.contrast_type == 'SB_vs_S'], ep, '112 as salinity: SB_vs_S'); add(o[o.contrast_type == 'B_vs_C'], ep, '112 as salinity: B_vs_C')
        add(d[d.study_id != '112'], ep, 'study 112 excluded'); add(o[(o.h_stress_class == 'SALINITY') | m], ep, '112 as salinity: salinity')
        add(d[d.h_stress_class == 'SALINITY'], ep, '112 as unstressed: salinity')
    add(d[d.h_stress_class == 'BIOTIC'], ep, 'biotic'); add(d[d.h_stress_class != 'BIOTIC'], ep, 'without biotic stress')
    x = pd.read_parquet(R / f'TFM_GITHUB_REPO/06_database_corrections_v6/data/train_{f}_V6.parquet'); x['sc'] = x.shared_control_id.fillna(x.contrast_id)
    add(x[x.in_quality_core_v6 == 1], ep, 'CORR: quality core')
    sb = x[x.contrast_type == 'SB_vs_S']; add(sb[sb.in_default_v6 == 1], ep, 'CORR: SB_vs_S'); add(x[(x.contrast_type == 'B_vs_C') & (x.in_default_v6 == 1)], ep, 'CORR: B_vs_C')
CH = {}
for ep in ('chlorophyll', 'chl_index'):
    for role in ('train', 'test'):
        d = pd.read_parquet(C8 / f'{role}_{ep}_V8.parquet'); d = d[d.in_default == 1].copy(); d['study_id'] = d.study_id.astype(str)
        d['sc'] = d.study_id + '|' + d.experiment_key.astype(str) + '|' + d.arm_key_c.astype(str); d['covc'] = d.var_lnrr_imp / 2
        if 'contrast_id' not in d:
            d['contrast_id'] = [f'{ep}{role}{i}' for i in range(len(d))]
        CH[ep, role] = d
        a = lambda x, n: add(x, ep, n, covc='covc')
        if role == 'test':
            a(d, 'TEST'); a(d[d.contrast_type == 'SB_vs_S'], 'TEST SB_vs_S'); a(d[d.contrast_type == 'B_vs_C'], 'TEST B_vs_C')
            continue
        a(d, 'TRAIN_primary'); a(d[d.contrast_type == 'SB_vs_S'], 'SB_vs_S'); a(d[d.contrast_type == 'B_vs_C'], 'B_vs_C')
        vs = d.variance_status.astype(str)
        a(d[~vs.str.contains('IMPUTED')], 'VAR: author SD/SE incl. assumed SE'); a(d[~vs.str.contains('IMPUTED|ASSUMED')], 'VAR: author SD/SE and n only')
        a(d[~vs.str.contains('ASSUMED')], 'VAR: unlabelled error bars excluded')
        if ep == 'chlorophyll':
            a(d[d.is_computed_total == 1], 'KIND: a + b computed'); a(d[d.is_computed_total == 0], 'KIND: printed total')
            for b in ('FRESH_MASS', 'DRY_MASS'):
                a(d[d.chl_basis == b], 'BASIS: ' + b)
            a(d[d.chl_basis.isin(['UNSPECIFIED', 'EXTRACT_VOLUME'])], 'BASIS: unspecified / extract volume')
        else:
            a(d[d.chl_measure_kind == 'SPAD'], 'METER: SPAD'); a(d[d.chl_measure_kind != 'SPAD'], 'METER: other optical index')
V = pd.read_csv(C8 / 'all_values_with_roles.csv', low_memory=False); V['study_id'] = V.study_id.astype(str)


def order(z):
    try:
        return float(z)
    except ValueError:
        return -1


def pairs(V, meas):
    out = []
    for (s, e, u, b), g in V[V.measure == meas].groupby(['study_id', 'experiment_key', 'unit_raw', 'basis'], dropna=False):
        for ct, rt, rc in (('SB_vs_S', 'SB', 'S'), ('B_vs_C', 'B', 'C')):
            for _, t in g[g.role == rt].drop_duplicates('arm_key').iterrows():
                cs = g[g.role == rc]
                if rt == 'SB':
                    cs = cs[cs.stress_code.astype(str) == str(t.stress_code)]
                for _, c in cs.drop_duplicates('arm_key').iterrows():
                    tt, cc = g[g.arm_key == t.arm_key], g[g.arm_key == c.arm_key]
                    com = sorted(set(tt.tp.astype(str)) & set(cc.tp.astype(str)))
                    if ct == 'SB_vs_S':
                        ok = [z for z in com if not (tt[tt.tp.astype(str) == z].during_stress == False).all()]; com = ok or com
                    if not com:
                        continue
                    z = sorted(com, key=order)[-1]
                    a1, a2 = tt[tt.tp.astype(str) == z].iloc[0], cc[cc.tp.astype(str) == z].iloc[0]
                    if a1['mean'] > 0 and a2['mean'] > 0:
                        out.append(dict(study_id=s, experiment_key=e, contrast_type=ct, arm_key_t=t.arm_key, arm_key_c=c.arm_key,
                                        effect=np.log(a1['mean'] / a2['mean']), cvt=a1.sd / a1['mean'], cvc=a2.sd / a2['mean'], nt=a1.n, nc=a2.n))
    return pd.DataFrame(out)


P = {}
for meas in ('CHL_A', 'CHL_B'):
    p = pairs(V, meas).drop_duplicates(['study_id', 'experiment_key', 'arm_key_t', 'arm_key_c']).reset_index(drop=True)
    n = p[['nt', 'nc']].stack().median(); cv = pd.concat([p.cvt, p.cvc]); cv = cv[(cv > 0) & (cv < 1)].mean()
    for s in 'tc':
        p['cv' + s] = p['cv' + s].where((p['cv' + s] > 0) & (p['cv' + s] < 1), cv); p['n' + s] = p['n' + s].fillna(n)
    p['va'] = p.cvt ** 2 / p.nt + p.cvc ** 2 / p.nc; p['covc'] = p.cvc ** 2 / p.nc; p['sc'] = p.study_id + '|' + p.experiment_key + '|' + p.arm_key_c
    p['contrast_id'] = [f'{meas}{i}' for i in range(len(p))]; P[meas] = p
same = set(P['CHL_A'].study_id) & set(P['CHL_B'].study_id)
for m in P:
    add(P[m][P[m].study_id.isin(same)], 'chlorophyll', f'PIGMENT: chlorophyll {m[-1].lower()}', v='va', covc='covc')
Y = {}
for ep, f in (('yield', 'yield'), ('biomass', 'dry_biomass')):
    d = pd.read_parquet(R / f'TFM_TRAIN_EXPANSION/v5/data/train_{f}.parquet').query('in_default==1').copy()
    d['study_id'] = d.study_id.astype(str); d['sc'] = d.shared_control_id.fillna(d.contrast_id); d['covc'] = d.cv_used_c ** 2 / d.n_imp_c; Y[ep] = d
E = {**Y, 'chlorophyll': CH['chlorophyll', 'train'], 'chl_index': CH['chl_index', 'train']}
rows = []; names = list(E); k = ['study_id', 'experiment_key', 'arm_key_t', 'arm_key_c']
sp = lambda q: spearmanr(q.a, q.b) if len(q) > 3 else (np.nan, np.nan)
for i in range(4):
    for j in range(i + 1, 4):
        a, b = E[names[i]], E[names[j]]; st = set(a.study_id) & set(b.study_id)
        m = pd.concat([a.groupby(k).effect.mean(), b.groupby(k).effect.mean()], axis=1, keys=['a', 'b'], join='inner')
        z = pd.concat([x[x.study_id.isin(st)].groupby('study_id').effect.mean() for x in (a, b)], axis=1, keys=['a', 'b'])
        ms = m.groupby(level=0).mean()
        rows.append(dict(a=names[i], b=names[j], common_studies=len(st), matched_pairs=len(m), matched_studies=len(ms), sd_a_common=z.a.std(), sd_b_common=z.b.std(),
                         mean_a=z.a.mean(), mean_b=z.b.mean(), rho_common=sp(z)[0], p_common=sp(z)[1], sd_a_matched=ms.a.std(), sd_b_matched=ms.b.std(),
                         mean_a_matched=ms.a.mean(), mean_b_matched=ms.b.mean(), rho_matched=sp(ms)[0], p_matched=sp(ms)[1]))
        add(a[a.study_id.isin(st)], names[i], f'COMMON with {names[j]}', covc='covc'); add(b[b.study_id.isin(st)], names[j], f'COMMON with {names[i]}', covc='covc')
I = pd.DataFrame(rows); I.to_csv(OUT / 'r04_intersections.csv', index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40); print(I.round(3).to_string())
X = pd.concat(L); X.to_csv(OUT / 'r04_sets.csv', index=False)
print(X.groupby(['endpoint', 'set']).agg(k=('yi', 'size'), s=('study_id', 'nunique')).to_string())
