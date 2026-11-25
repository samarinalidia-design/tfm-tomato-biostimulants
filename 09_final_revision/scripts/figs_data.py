"""Final figures: data, meta-analysis, moderators, stress, interactions (endpoint order fixed in fstyle)."""
import sqlite3, sys
from scipy import stats
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap
from fstyle import *

POOL, SUB, MAT, FOR, LOO, BIAS, MODR = [meta(f) for f in ('pooled_effects.csv', 'subgroups_CR2.csv', 'class_x_stress_matrix.csv', 'forest_studies.csv',
                                                         'leave_one_study_out.csv', 'publication_bias.csv', 'moderator_metaregression.csv')]
prim = {e: POOL[(POOL.endpoint == e) & (POOL.set == 'TRAIN_primary')].iloc[0] for e in EPS}
TR = {e: train(e) for e in EPS}; TE = {e: train(e, 'test') for e in EPS}


def box(a, x, y, w, h, t, fc='#f4f4f4', ec='#888', fs=6, **k):
    a.add_patch(plt.Rectangle((x, y), w, h, fc=fc, ec=ec, lw=0.8)); a.text(x + w / 2, y + h / 2, t, ha='center', va='center', fontsize=fs, linespacing=1.35, color=INK, **k)


def arr(a, x1, y1, x2, y2):
    a.annotate('', (x2, y2), (x1, y1), arrowprops=dict(arrowstyle='-|>', lw=0.7, color='#555', shrinkA=0, shrinkB=0))


def flow():
    fig, a = plt.subplots(figsize=(W, 6.3)); a.set_xlim(0, 100); a.set_ylim(0, 100); a.axis('off')
    a.text(17, 99, 'Development corpus (TRAIN, ≤ 2023)', ha='center', fontsize=7.2, fontweight='bold'); a.text(83, 99, 'Temporal corpus (TEST, 2024–2026)', ha='center', fontsize=7.2, fontweight='bold')
    L = ['Records identified: 42,977 (first pass 19,910;\nexpansion 19,717; citations 3,350)', 'Unique records: 12,141', 'Screened by rule on title and abstract: 7,331\n(published ≤ 2023)', 'Advanced by the rule: 1,732', 'Full-text candidates: 1,192', 'Full-text corpus: 766 articles\n(636 candidates + 130 by other routes)', 'Class A: 399\n(tomato + stress + biostimulant)', '278 studies with extracted data\n8,322 candidate contrasts']
    Y = [90, 80, 70, 60, 50, 40, 30, 20]
    for y, t in zip(Y, L):
        hl = y in (30, 20); box(a, 0.2, y, 33.6, 6.6, t, fc='#eef3f8' if hl else '#f4f4f4', ec=EC['yield'] if hl else '#888', fs=5.7)
    for y in Y[:-1]:
        arr(a, 17, y, 17, y - 3.4)
    for y, t in zip((88.3, 78.3, 68.3, 58.3, 48.3, 38.3, 28.3), ('30,836 duplicates removed', '4,801 records ≥ 2024 and 9 without year,\noutside the development window', '5,599 excluded: no drought, salinity or\nheat term 2,365; no tomato 1,762;\nno biostimulant 635; not primary 837', '540 not retained: no term for tomato 301,\nstress 122 or biostimulant 85; not primary 4;\nduplicates 22; first published ≥ 2024 6', '554 full texts not obtained: no open route 402;\nroute not usable 152', '367: other classes (B 142, C 32, D 54,\nE 44, X 92); 3 duplicate versions', '104 without eligible target value;\n17 out of scope on full reading')):
        a.plot([17, 35], [y, y], color='#aaa', lw=0.6); a.text(35.6, y, t, fontsize=5.0, va='center', color=MUTED, linespacing=1.2)
    R_ = {90: 'Records in the separate registry: 108', 70: 'Full texts obtained and screened: 80', 40: 'Studies processed: 58', 20: '57 studies with computable contrasts\n2,001 candidate contrasts'}
    for y, t in R_.items():
        hl = y == 20; box(a, 67, y, 32.5, 6.6, t, fc='#eef3f8' if hl else '#f4f4f4', ec=EC['yield'] if hl else '#888', fs=5.7)
    arr(a, 83, 90, 83, 76.6); arr(a, 83, 70, 83, 46.6); arr(a, 83, 40, 83, 26.6)
    a.text(84.2, 83.3, '28 full texts not obtained', fontsize=5.0, color=MUTED, va='center'); a.text(84.2, 58.3, '6 out of scope;\n16 without eligible target value', fontsize=5.0, color=MUTED, va='center'); a.text(84.2, 33.3, '1 without computable contrast', fontsize=5.0, color=MUTED, va='center')
    T = {'yield': ('831 / 76', '117 / 16'), 'biomass': ('1,452 / 172', '378 / 31'), 'chlorophyll': ('607 / 94', '63 / 15')}
    for i, e in enumerate(EPS):
        nm = {'yield': 'Fruit yield', 'biomass': 'Dry biomass', 'chlorophyll': 'Leaf\nchlorophyll'}[e]
        box(a, 0.5 + i * 15.2, 4.5, 14, 10.5, f'{nm}\n{T[e][0]}', fc='white', ec=EC[e], fs=5.3); arr(a, 17, 20, 7.5 + i * 15.2, 15)
        box(a, 54.5 + i * 15.2, 4.5, 14, 10.5, f'{nm}\n{T[e][1]}', fc='white', ec=EC[e], fs=5.3); arr(a, 83, 20, 61.5 + i * 15.2, 15)
    a.text(50, 1.2, 'Bottom row: contrasts / independent studies. Chlorophyll was read in all class A full texts with candidate data. No overlap TRAIN–TEST.', ha='center', fontsize=5.5, color=MUTED)
    save(fig, 'F06_flow')


def development():
    C = FR / 'corrected_chain/v5/results'
    fig, ax = plt.subplots(1, 3, figsize=(W + 0.8, 2.9), gridspec_kw=dict(width_ratios=[1.2, 1.0, 0.9], wspace=1.05))
    a = ax[0]
    st = ['strict\ndefinitions', 'labelled\ndefinitions', 'verified,\nfrozen', 'corrected\nre-analysis']
    y = [404, 857, 831, 694]; b = [766, 1452, 1452, 1312]; ys = [69, 76, 76, 76]; bs = [153, 172, 172, 172]
    for v, s, e, dy in ((y, ys, 'yield', 60), (b, bs, 'biomass', 60)):
        a.plot(range(4), v, 'o-', color=EC[e], ms=4, lw=1.4, label=EL[e])
        for i in range(4):
            a.text(i, v[i] + dy, f'{v[i]:,}\n({s[i]})', ha='center', fontsize=5, color=INK)
    a.set_xticks(range(4)); a.set_xticklabels(st, fontsize=4.4); a.set_ylim(0, 1800); a.set_xlim(-0.4, 3.4); a.set_ylabel('TRAIN contrasts (studies)'); a.legend(loc='lower right', fontsize=5.4); panel(a, 'a', 'Analysis tables')
    a = ax[1]
    lab = ['first models', 'harmonised descriptors', 'expanded tables', 'multi-task, stacking', 'recoded text, encoding', 'block selection', 'frozen pipeline', 'corrected re-analysis']
    cs = pd.read_csv(C / 'v5_cv_summary.csv') if (C / 'v5_cv_summary.csv').exists() else None
    g = lambda ep, cat: cs[(cs.endpoint == ep) & (cs.category == cat) & ~cs.model.isin(['BASELINE_mean', 'MR0'])].d_vs_mean_pct.min() if cs is not None else np.nan
    A = {'yield': [0.36, 0.13, -3.47, -4.54, 2.70, 0.26, -4.52, g('yield', 'A')], 'biomass': [-2.70, np.nan, 5.8, 0.10, 1.83, np.nan, 0.3, g('biomass', 'A')]}
    B = {'yield': [np.nan] * 2 + [-0.4, -7.75, -2.44, -4.59, -7.50, g('yield', 'B')], 'biomass': [np.nan] * 2 + [3.1, -3.7, -3.17, np.nan, -3.81, g('biomass', 'B')]}
    yy = np.arange(len(lab))[::-1]
    for e, o in (('yield', 0.12), ('biomass', -0.12)):
        a.scatter(A[e], yy + o, color=EC[e], s=16, marker='o', zorder=3); a.scatter(B[e], yy + o, facecolor='white', edgecolor=EC[e], s=16, marker='D', zorder=3, lw=0.9)
    a.axvline(0, color=INK, lw=0.6, ls='--'); a.set_yticks(yy); a.set_yticklabels(lab, fontsize=5.3); a.set_xlabel('Best model vs mean, % error change'); a.set_xlim(-9.5, 7.5)
    a.legend(handles=[Line2D([], [], marker='o', ls='', color=MUTED, ms=4, label='a priori'), Line2D([], [], marker='D', ls='', mfc='white', color=MUTED, ms=4, label='conditional')], loc='upper center', bbox_to_anchor=(0.45, -0.2), ncol=2, fontsize=5.4)
    panel(a, 'b', 'Modelling rounds', x=-0.7)
    a = ax[2]
    k = [('unknown hybrid status\nset to missing', 42, 'first'), ('stress class recoded', 11, 'first'), ('year / season', 3, 'first'), ('size fractions summed', 2, 'first'), ('unripe fraction excluded', 1, 'first'),
         ('descriptors corrected\nfrom full text', 10, 'second'), ('duplicate pair definitions', None, 'second'), ('not a biostimulant', 3, 'second')]
    dup = 0
    for f in ('yield', 'dry_biomass'):
        x = pd.read_parquet(R / f'TFM_GITHUB_REPO/06_database_corrections_v6/data/train_{f}_V6.parquet'); z = x[(x.in_default == 1) & (x.in_default_v6 == 0)]; dup = max(dup, 0); DUPS.setdefault(f, (len(z), z.study_id.nunique()))
    ids = set()
    for f in ('yield', 'dry_biomass'):
        x = pd.read_parquet(R / f'TFM_GITHUB_REPO/06_database_corrections_v6/data/train_{f}_V6.parquet'); z = x[(x.in_default == 1) & (x.in_default_v6 == 0) & x.v6_excluded_reason.fillna('').eq('')]; ids |= set(z.study_id.astype(str))
    k = [(l, len(ids) if v is None else v, s) for l, v, s in k]
    yy = np.arange(len(k))[::-1]; a.barh(yy, [v for _, v, _ in k], color=[GREY if s == 'first' else '#5b6770' for *_, s in k], height=0.65)
    for i, (l, v, s) in enumerate(k):
        a.text(v + 0.8, yy[i], v, va='center', fontsize=5.4)
    a.set_yticks(yy); a.set_yticklabels([l for l, *_ in k], fontsize=5.2); a.set_xlabel('TRAIN studies affected'); a.set_xlim(0, max(v for _, v, _ in k) * 1.18)
    a.legend(handles=[Patch(color=GREY, label='audit before the freeze'), Patch(color='#5b6770', label='audit after the freeze')], loc='upper center', bbox_to_anchor=(0.3, -0.2), ncol=1, fontsize=5.2); panel(a, 'c', 'Corrections', x=-0.8)
    save(fig, 'F07_development'); print('dups', DUPS, len(ids))


DUPS = {}


def evidence_base():
    fig, ax = plt.subplots(3, 3, figsize=(W, 6.0), gridspec_kw=dict(hspace=0.5, wspace=0.14, height_ratios=[1.15, 1.25, 0.9]))
    order = ['NONE', 'SALINITY', 'DROUGHT', 'HEAT', 'COLD', 'BIOTIC', 'COMBINED', 'NUTRIENT', 'HEAVY_METAL', 'OTHER']
    feats = {'Cultivar': 'f_cultivar', 'Route': 'f_route', 'Application stage': 'f_application_stage', 'Dose': 'f_dose', 'Country': 'f_country', 'Season': 'f_season', 'Stress onset stage': 'f_stress_onset_stage',
             'N applications': 'h3_n_applications', 'Soil texture': 'f_soil_texture', 'Hybrid status': 'h_hybrid', 'Plant density': 'h2_plant_density_m2', 'Printed coordinates': 'f_latitude'}
    for j, e in enumerate(EPS):
        d, t = TR[e], TE[e]; a = ax[0, j]
        g = lambda x: x.assign(s=x.h_stress_class.where(x.h_stress_class.isin(order), 'OTHER')).groupby('s').study_id.nunique().reindex(order).fillna(0)
        v, w = g(d), g(t); yy = np.arange(len(order))[::-1]
        a.barh(yy, v, color=EC[e], height=0.65); a.barh(yy, w, left=v, color=ELT[e], height=0.65)
        for y_, q, z in zip(yy, v, w):
            if q + z:
                a.text(q + z + (v + w).max() * 0.03, y_, f'{int(q)}' + (f'+{int(z)}' if z else ''), fontsize=5, va='center')
        a.set_xlim(0, (v + w).max() * 1.28); a.set_yticks(yy); a.set_yticklabels([STRESS[o] for o in order] if j == 0 else []); panel(a, 'abcd'[j], ES[e]); a.set_xlabel('Studies (TRAIN + TEST)', fontsize=6)
        a = ax[1, j]; n = d.study_id.nunique(); rep = []
        for l, c in feats.items():
            if c not in d:
                rep.append(np.nan); continue
            q = d[c].astype(str).str.strip().str.lower(); rep.append(100 * d[~q.isin(['', 'nan', 'none', 'unspecified', 'not reported', 'null'])].study_id.nunique() / n)
        yy = np.arange(len(feats))[::-1]; a.barh(yy, rep, color=EC[e], height=0.65); a.axvline(20, color=RED, lw=0.7, ls=':')
        for y_, r in zip(yy, rep):
            a.text((r if r == r else 0) + 2, y_, f'{r:.0f}' if r == r else 'n/a', fontsize=5, va='center')
        a.set_xlim(0, 119); a.set_xticks([0, 50, 100]); a.set_yticks(yy); a.set_yticklabels(list(feats) if j == 0 else []); a.set_xlabel('% of TRAIN studies reporting', fontsize=6); panel(a, 'def'[j], 'Descriptors')
        a = ax[2, j]; b = np.arange(2003, 2028)
        yr = lambda x: pd.to_numeric(x.groupby('study_id').year.first(), errors='coerce').dropna()
        yt, ye = yr(d), yr(t)
        if len(ye) < t.study_id.nunique():       # TEST years from the registry
            reg = pd.read_csv(R / 'TFM_TEST_2024_2026_Agent_System/manifests/scope_TEST.csv').set_index('study_id').registry_year; ye = pd.to_numeric(pd.Series(t.study_id.unique()).map(reg)).dropna()
        a.hist([yt, ye], bins=b, stacked=True, color=[EC[e], ELT[e]]); a.set_xlabel('Publication year', fontsize=6); panel(a, 'ghi'[j], 'Years')
        if j == 0:
            a.set_ylabel('Studies')
    fig.legend(handles=[Patch(color='#555', label='TRAIN (full colour)'), Patch(color='#ccc', label='TEST (light tint)')], loc='lower center', ncol=2, bbox_to_anchor=(0.5, 0.02), fontsize=6)
    save(fig, 'F09_evidence_base')


def database():
    q = lambda f, t: sqlite3.connect(f'file:{f}?mode=ro', uri=True).execute(f'select count(*) from {t}').fetchone()[0]
    A = R / 'TFM_A399_Agent_System_v2_2_2026-10-19/TFM_AGENT_SYSTEM_v2_2/exports/DATA_FREEZE_20261113T112939135807Z/TFM_DATABASE_CLASS_A_FINAL.sqlite'
    B = R / 'TFM_TEST_2024_2026_Agent_System/exports/DATA_FREEZE_20261118T105532769144Z/TFM_DATABASE_CLASS_A_FINAL.sqlite'
    tabs = ['files', 'studies', 'experiments', 'arms', 'measurements', 'contrast_candidates', 'moderators', 'risk_of_bias', 'wf_source_receipts']
    lab = ['source files', 'studies', 'experiments', 'treatment arms', 'verified measurements', 'candidate contrasts', 'moderator facts', 'risk-of-bias judgements', 'source receipts']
    fig, ax = plt.subplots(1, 3, figsize=(W, 2.9), gridspec_kw=dict(wspace=0.95, width_ratios=[1, 0.95, 1]))
    a = ax[0]; yy = np.arange(len(tabs))[::-1]; va = [q(A, t) for t in tabs]; vb = [q(B, t) for t in tabs]
    a.barh(yy + 0.19, va, 0.36, color='#4a5560', label='TRAIN'); a.barh(yy - 0.19, vb, 0.36, color='#b9c1c9', label='TEST'); a.set_xscale('log'); a.set_xlim(30, 4e5)
    for y_, p, r in zip(yy, va, vb):
        a.text(p * 1.15, y_ + 0.19, f'{p:,}', fontsize=5, va='center'); a.text(r * 1.15, y_ - 0.19, f'{r:,}', fontsize=5, va='center')
    a.set_yticks(yy); a.set_yticklabels(lab, fontsize=5.6); a.set_xlabel('Rows (log scale)'); a.legend(loc='upper right', bbox_to_anchor=(1.08, 1.02), fontsize=5.4); panel(a, 'a', 'Relational databases', x=-0.4)
    cc = pd.read_sql("select endpoint,contrast_type,study_id from contrast_candidates", sqlite3.connect(f'file:{A}?mode=ro', uri=True)); a = ax[1]
    ep = ['FRUIT_YIELD', 'DRY_BIOMASS', 'CHL_CONTENT']; ct = ['SB_vs_S', 'B_vs_C', 'S_vs_C', 'SxB', 'AxB']
    M = np.zeros((3, 5)); ch = pd.read_csv(C8 / 'data/all_contrasts.csv', low_memory=False); sxb = pd.read_csv(OUT / 'r05_chl_SxB_pooled.csv')
    for i, e in enumerate(ep):
        for j, c in enumerate(ct):
            if i < 2:
                M[i, j] = cc[(cc.endpoint == e) & (cc.contrast_type == c)].study_id.nunique()
            elif c in ('SxB',):
                M[i, j] = sxb[(sxb.endpoint == ['chlorophyll', 'chl_index'][i - 2]) & (sxb.role == 'train')].studies.iloc[0]
            elif c == 'AxB':
                M[i, j] = np.nan
            else:
                M[i, j] = ch[(ch.endpoint == e) & (ch.contrast_type == c)].study_id.nunique()
    a.imshow(np.ma.masked_invalid(M), cmap=LinearSegmentedColormap.from_list('g', ['#f5f6f7', '#4a5560']), aspect='auto')
    for i in range(3):
        for j in range(5):
            a.text(j, i, '–' if np.isnan(M[i, j]) else int(M[i, j]), ha='center', va='center', fontsize=6, color='white' if M[i, j] > 110 else INK)
    a.set_xticks(range(5)); a.set_xticklabels(['SB vs S', 'B vs C', 'S vs C', 'S×B', 'A×B'], fontsize=5.4, rotation=40, ha='right'); a.set_yticks(range(3)); a.set_yticklabels([ES[e].replace(' chl', '\nchl') for e in EPS], fontsize=5.6); panel(a, 'b', 'Studies per contrast', x=-0.3)
    r = pd.read_sql('select domain,judgement from risk_of_bias', sqlite3.connect(f'file:{A}?mode=ro', uri=True)); a = ax[2]
    t = r.pivot_table(index='domain', columns='judgement', aggfunc='size').fillna(0); t = 100 * t.div(t.sum(axis=1), axis=0); t = t.sort_values('high'); left = np.zeros(len(t)); yy = np.arange(len(t))
    for k, c, l in (('low', '#4393c3', 'low'), ('some_concerns', '#fddbc7', 'some concerns'), ('high', RED, 'high'), ('unclear', '#d9d9d9', 'unclear')):
        a.barh(yy, t[k], left=left, color=c, label=l, height=0.7, edgecolor='white', lw=0.4); left += t[k].values
    a.set_yticks(yy); a.set_yticklabels([d.replace('_', ' ') for d in t.index], fontsize=5.6); a.set_xlabel('% of experiments'); a.legend(ncol=2, loc='upper center', bbox_to_anchor=(0.35, -0.19), fontsize=5.4, columnspacing=0.8); panel(a, 'c', 'Risk of bias (TRAIN)', x=-0.35)
    save(fig, 'F08_database')


def matrix():
    S = ['NONE', 'SALINITY', 'DROUGHT', 'HEAT', 'COLD', 'BIOTIC', 'COMBINED', 'NUTRIENT', 'HEAVY_METAL']; K = ['DJ_BENEFICIAL_FUNGI', 'DJ_BENEFICIAL_BACTERIA', 'DJ_SEAWEED_BOTANICAL', 'DJ_PROTEIN_N', 'DJ_INORGANIC', 'DJ_HUMIC_FULVIC', 'DJ_CHITOSAN_BIOPOLYMER', 'DJ_MIXTURE', 'DJ_OTHER_NON_DUJARDIN', 'DJ_MICROBIAL_DERIVED_NONLIVING']
    fig, ax = plt.subplots(3, 1, figsize=(W * 0.82, 8.2), gridspec_kw=dict(hspace=0.2)); ax = ax.ravel(); im = None
    for q, e in enumerate(EPS):
        a = ax[q]; m = MAT[MAT.endpoint == e].set_index(['biostimulant_class', 'stress']); Z = np.full((len(K), len(S)), np.nan)
        for i, c in enumerate(K):
            for j, s in enumerate(S):
                if (c, s) in m.index:
                    r = m.loc[(c, s)]; mu = r.mu if np.isfinite(r.mu) else r.median_study_mean; Z[i, j] = pct(mu)
                    solid = r.studies >= 3 and np.isfinite(r.mu); cl = 'white' if Z[i, j] > 75 else INK
                    a.text(j, i - 0.13, f'{pct(mu):+.0f}', ha='center', va='center', fontsize=5.3, fontweight='bold' if solid else 'normal', fontstyle='normal' if solid else 'italic', color=cl)
                    a.text(j, i + 0.27, f'n={int(r.studies)}', ha='center', va='center', fontsize=3.9, color=cl)
        im = a.imshow(Z, cmap='RdBu', norm=TwoSlopeNorm(vmin=-60, vcenter=0, vmax=120), aspect='auto')
        for i, c in enumerate(K):
            for j, s in enumerate(S):
                if (c, s) in m.index and m.loc[(c, s)].studies >= 3:
                    a.add_patch(plt.Rectangle((j - .48, i - .48), .96, .96, fill=False, ec='#333', lw=0.7))
        a.set_xticks(range(len(S))); a.set_xticklabels([STRESS[s].replace(' (B vs C)', '') for s in S] if q > 1 else [STRESS[s].replace(' (B vs C)', '') for s in S], rotation=0 if q == 2 else 0, ha='center', fontsize=5.4)
        a.set_xticklabels(a.get_xticklabels() if q == 2 else [])
        a.set_yticks(range(len(K))); a.set_yticklabels([CLASS[c] for c in K], fontsize=5.6); panel(a, 'abcd'[q], EL[e]); a.tick_params(length=0)
        for s in a.spines.values():
            s.set_visible(False)
    cb = fig.colorbar(im, ax=list(ax), orientation='horizontal', fraction=0.02, pad=0.05, aspect=45, extend='max'); cb.set_label('Mean effect of the biostimulant, %', fontsize=6.2); cb.ax.tick_params(labelsize=5.6); cb.outline.set_visible(False)
    save(fig, 'F10_matrix')


def cells():
    oofm = {'yield': 'RIDGE_REF', 'biomass': 'BASELINE_mean', 'chlorophyll': 'RF_REF_wn', 'chl_index': 'RF_REF_wivw_re'}
    fig, ax = plt.subplots(1, 3, figsize=(W + 2.2, 3.8), gridspec_kw=dict(wspace=1.15)); ax = ax.ravel()
    for q, e in enumerate(EPS):
        a = ax[q]; m = MAT[(MAT.endpoint == e) & (MAT.studies >= 5) & MAT.mu.notna()].sort_values(['studies'], ascending=False).head(16).sort_values('mu').reset_index(drop=True)
        d = TR[e].copy(); d['cid'] = d.contrast_id.astype(str).values if 'contrast_id' in d else np.arange(len(d)).astype(str); o = cv_oof(e).reset_index(drop=True); o = o[o.model == oofm[e]]; o = o.assign(c=o.contrast_id.astype(str)).groupby('c').pred.mean()
        d['p'] = d.cid.map(o); cm = d.groupby(['h2_dujardin', 'h_stress_class']).p.mean()
        for i, r in m.iterrows():
            clip_arrow(a, pct(r.pi_lo), pct(r.pi_hi), i, -80, 300, '#c9ced6', 3); clip_arrow(a, pct(r.ci_lo), pct(r.ci_hi), i, -80, 300, EC[e], 1.6, 3); a.plot(pct(r.mu), i, 'o', color=EC[e], ms=3.4, zorder=4)
            if (r.biostimulant_class, r.stress) in cm.index:
                a.plot(pct(cm[(r.biostimulant_class, r.stress)]), i, 'x', color=INK, ms=4, mew=0.9, zorder=5)
        a.set_yticks(range(len(m))); a.set_yticklabels([f'{STRESS[r.stress].replace(" (B vs C)", "")} × {CLASS[r.biostimulant_class].split(" (")[0]} ({r.studies})' for r in m.itertuples()], fontsize=5.1)
        a.axvline(0, color=RED, lw=0.6); a.set_xlim(-80, 300); a.set_ylim(-0.7, len(m) - 0.3); a.set_xlabel('Effect, %'); panel(a, 'abcd'[q], EL[e], x=-0.35)
    fig.legend(handles=[Line2D([], [], color='#c9ced6', lw=3, label='95% prediction interval'), Line2D([], [], color='#555', lw=1.6, marker='o', ms=3.4, label='pooled mean, 95% CI'), Line2D([], [], color=INK, marker='x', ls='', ms=4, label='mean out-of-fold model prediction')], ncol=3, loc='lower center', bbox_to_anchor=(0.5, -0.07))
    save(fig, 'F11_cells')


SETS = [('TRAIN_primary', 'TRAIN, all'), ('TRAIN_STRICT', 'TRAIN, strict definition'), ('TRAIN_SB_vs_S_only', 'TRAIN, stressed only'), ('TRAIN_author_SD_only', 'TRAIN, author SD only'), ('TRAIN_all_timepoints', 'TRAIN, all time points'), ('TEST', 'TEST 2024–2026'), ('TRAIN_plus_TEST', 'TRAIN + TEST')]


def pooled():
    fig, ax = plt.subplots(3, 1, figsize=(W * 0.72, 5.0), gridspec_kw=dict(hspace=0.45)); ax = ax.ravel()
    for q, e in enumerate(EPS):
        a = ax[q]; P = POOL[POOL.endpoint == e].set_index('set'); rows = [(k, l) for k, l in SETS if k in P.index and np.isfinite(P.loc[k, 'mu'])]
        for i, (k, l) in enumerate(rows):
            r = P.loc[k]; y = -i; c = EC[e]
            clip_arrow(a, pct(r.pi_lo), pct(r.pi_hi), y, -60, 260, c, 0.7); clip_arrow(a, pct(r.ci_lo), pct(r.ci_hi), y, -60, 260, c, 2.4); a.plot(pct(r.mu), y, 'D' if k == 'TRAIN_primary' else 'o', color=c, ms=4.2, mfc='white' if k.startswith('TEST') else c, zorder=4)
            a.text(1.04, y, f'{pct(r.mu):+.0f} [{pct(r.ci_lo):+.0f}, {pct(r.ci_hi):+.0f}]', transform=a.get_yaxis_transform(), fontsize=5.4, va='center')
        a.set_yticks([-i for i in range(len(rows))]); a.set_yticklabels([f'{l} ({int(P.loc[k, "studies"])})' for k, l in rows], fontsize=5.6); a.axvline(0, color=RED, lw=0.6); a.set_xlim(-60, 260); a.set_xlabel('Effect, %'); panel(a, 'abcd'[q], EL[e], x=-0.35)
    fig.text(0.5, 0.03, 'Thick line: 95% CI of the mean (CR2); thin line: 95% prediction interval for a new contrast in a new study (arrowhead: continues beyond the axis); open symbol: TEST.', ha='center', fontsize=5.2, color=MUTED)
    save(fig, 'F12_pooled')


def heterogeneity():
    fig, ax = plt.subplots(1, 3, figsize=(W, 2.5), gridspec_kw=dict(wspace=1.12, width_ratios=[1.05, 1.1, 0.95])); a = ax[0]; out = []
    for i, e in enumerate(EPS):
        r = prim[e]; mv = TR[e].var_lnrr_imp.median(); p = np.array([r.tau2_study, r.tau2_within, mv]); p = 100 * p / p.sum(); left = 0
        out.append((e, *p, np.sqrt(r.tau2_study + r.tau2_within), r.I2, mv, r.typical_vi))
        for v, al in zip(p, (1, 0.55, 0.2)):
            a.barh(-i, v, left=left, color=EC[e], alpha=al, height=0.62, edgecolor='white', lw=0.5); a.text(left + v / 2, -i, f'{v:.0f}', ha='center', va='center', fontsize=5.6, color='white' if al == 1 else INK); left += v
        a.text(103, -i, f'τ {np.sqrt(r.tau2_study + r.tau2_within):.2f}\nI² {r.I2:.0f}%', fontsize=5.3, va='center')
    a.set_yticks([-i for i in range(3)]); a.set_yticklabels([ES[e].replace(' chl', '\nchl') for e in EPS]); a.set_xlim(0, 100); a.set_xlabel('% of the variance of a typical contrast')
    a.legend(handles=[Patch(color='#333', alpha=al, label=l) for al, l in ((1, 'between'), (0.55, 'within'), (0.2, 'sampling'))], ncol=3, loc='upper center', bbox_to_anchor=(0.4, -0.22), columnspacing=0.8, handlelength=1, fontsize=5.6); panel(a, 'a', 'Variance partition', x=-0.3)
    a = ax[1]; mods = ['h_stress_class', 'h2_dujardin', 'h_route', 'h_system']; ml = ['Stress class', 'Biostimulant class', 'Route', 'Cultivation system']; g = SUB.groupby(['endpoint', 'moderator']).agg(R2=('pseudoR2_tau', 'first'), p=('p_HTZ', 'first'))
    for k, m in enumerate(mods):
        for i, e in enumerate(EPS):
            if (e, m) in g.index:
                r = g.loc[(e, m)]; v = 100 * (0 if np.isnan(r.R2) else r.R2); y = -k + 0.24 - i * 0.24; a.barh(y, v, 0.21, color=EC[e]); a.text(v + 0.2, y, f'p={r.p:.3f}' if r.p < 0.01 else f'p={r.p:.2f}', fontsize=4.6, va='center')
    a.set_yticks([-k for k in range(4)]); a.set_yticklabels(ml, fontsize=5.8); a.set_xlabel('Pseudo-R² of τ², %'); a.set_xlim(0, a.get_xlim()[1] * 1.22); panel(a, 'b', 'Explained by moderators', x=-0.5)
    a = ax[2]; gains = [0, 10, 25, 50]; mk = dict(zip(EPS, 'osD^'))
    for e in EPS:
        r = prim[e]; sd = np.sqrt(r.tau2_study + r.tau2_within + r.se_CR2 ** 2); pr = [100 * (1 - stats.norm.cdf((np.log(1 + x / 100) - r.mu) / sd)) for x in gains]; a.plot(gains, pr, marker=mk[e], color=EC[e], ms=3.8, lw=1.3, label=ES[e]); out.append((e, 'P', *np.round(pr, 1)))
    a.set_ylim(0, 100); a.set_xlabel('Gain threshold, %'); a.set_ylabel('P(new contrast exceeds), %'); a.legend(loc='upper center', bbox_to_anchor=(0.4, -0.22), ncol=2, columnspacing=0.8, handlelength=1.4, fontsize=5.4); panel(a, 'c', 'Chance of a gain', x=-0.15)
    save(fig, 'F13_heterogeneity')
    for o in out:
        print(o)


def forest():
    fig, ax = plt.subplots(1, 3, figsize=(W * 0.9, 5.4), gridspec_kw=dict(wspace=0.14))
    for j, e in enumerate(EPS):
        a = ax[j]; f = FOR[FOR.endpoint == e].sort_values('yi').reset_index(drop=True); n = len(f); yy = np.arange(n) / max(n - 1, 1); lo, hi = f.yi - 1.96 * np.sqrt(f.vi), f.yi + 1.96 * np.sqrt(f.vi); r = prim[e]
        sig = np.where(lo > 0, EC[e], np.where(hi < 0, RED, '#a0a6ad'))
        for y_, l, h, c in zip(yy, lo, hi, sig):
            clip_arrow(a, l, h, y_, -0.8, 1.6, c, 0.6)
        a.scatter(f.yi.clip(-0.8, 1.6), yy, s=3 + 26 * f.weight_pct / f.weight_pct.max(), marker='s', color=sig, zorder=3, lw=0)
        a.axvspan(r.ci_lo, r.ci_hi, color=EC[e], alpha=0.18, lw=0); a.axvline(r.mu, color=EC[e], lw=0.9); a.axvline(0, color=INK, lw=0.6); a.set_xlim(-0.8, 1.6); a.set_ylim(-0.02, 1.02); a.set_yticks([]); a.spines['left'].set_visible(False)
        a.set_xlabel('lnRR, study aggregate'); panel(a, 'abcd'[j], ES[e]); k = [(lo > 0).sum(), ((lo <= 0) & (hi >= 0)).sum(), (hi < 0).sum()]
        a.text(0.98, 0.015, f'{n} studies\nCI > 0: {k[0]}\nCI includes 0: {k[1]}\nCI < 0: {k[2]}', transform=a.transAxes, ha='right', va='bottom', fontsize=5.4, color=MUTED); print(e, n, k, f.yi.median(), f.yi.quantile([.25, .75]).values, (f.yi < 0).sum(), (f.yi > np.log(2)).sum(), f.yi.min(), f.yi.max(), f.weight_pct.max(), f.weight_pct.nlargest(5).sum())
    save(fig, 'F14_study_effects')


def subgroups():
    fig, ax = plt.subplots(2, 3, figsize=(W, 5.2), gridspec_kw=dict(wspace=0.12, hspace=0.22, height_ratios=[1.15, 1]))
    L1 = [('h_stress_class', ['NONE', 'SALINITY', 'DROUGHT', 'HEAT', 'COLD', 'BIOTIC', 'COMBINED', 'HEAVY_METAL']), ('h_route', ['FOLIAR', 'SEED', 'SOIL_SUBSTRATE', 'FERTIGATION', 'ROOT_DIP']), ]
    L2 = [('h2_dujardin', ['DJ_BENEFICIAL_FUNGI', 'DJ_BENEFICIAL_BACTERIA', 'DJ_SEAWEED_BOTANICAL', 'DJ_PROTEIN_N', 'DJ_INORGANIC', 'DJ_HUMIC_FULVIC', 'DJ_CHITOSAN_BIOPOLYMER', 'DJ_MIXTURE', 'DJ_OTHER_NON_DUJARDIN']), ('h_system', ['GREENHOUSE', 'FIELD', 'CHAMBER', 'SOILLESS'])]
    nm = {'h_stress_class': 'Stress class', 'h2_dujardin': 'Biostimulant class', 'h_route': 'Application route', 'h_system': 'Cultivation system'}
    for row, LL in enumerate((L1, L2)):
        for j, e in enumerate(EPS):
            a = ax[row, j]; y = 0; yt, yl = [], []; s = SUB[SUB.endpoint == e]
            for m, lev in LL:
                g = s[s.moderator == m].set_index('level'); p = g.p_HTZ.iloc[0] if len(g) else np.nan
                a.text(1.0, y, f'p = {p:.3f}' if p < 0.01 else f'p = {p:.2f}', transform=a.get_yaxis_transform(), fontsize=5.2, color=INK, va='center', ha='right'); yt.append(y); yl.append(nm[m]); y -= 1
                for l in lev:
                    yt.append(y); yl.append((STRESS.get(l) or CLASS.get(l) or l.replace('_', ' ').capitalize()).replace(' (B vs C)', '').split(' (')[0])
                    if l in g.index:
                        r = g.loc[l]; clip_arrow(a, pct(r.ci_lo), pct(r.ci_hi), y, -30, 140, EC[e], 1.1); a.plot(np.clip(pct(r.mu), -30, 140), y, 'o', color=EC[e], ms=3.2); a.text(1.0, y, f'{int(r.studies)}', transform=a.get_yaxis_transform(), fontsize=4.8, color=MUTED, va='center', ha='right')
                    else:
                        a.text(1.0, y, '<4', transform=a.get_yaxis_transform(), fontsize=4.8, color='#aaa', va='center', ha='right')
                    y -= 1
                y -= 0.4
            a.axvline(0, color=INK, lw=0.6); a.axvline(pct(prim[e].mu), color=EC[e], lw=0.7, ls='--'); a.set_xlim(-30, 150); a.set_ylim(y + 0.5, 0.8); a.set_yticks(yt)
            a.set_yticklabels(yl if j == 0 else []); a.tick_params(axis='y', length=0)
            if j == 0:
                for t in a.get_yticklabels():
                    if t.get_text() in nm.values():
                        t.set_fontweight('bold')
            if row == 1:
                a.set_xlabel('Effect, %')
            panel(a, 'abcdef'[row * 3 + j], ES[e])
    save(fig, 'F15_subgroups')


def moderators():
    imp = pd.read_csv(V5R / 'extra/permutation_importance.csv')
    for e in ('chlorophyll',):
        f = OUT / f'r05_importance_{e}.csv'
        if f.exists():
            imp = pd.concat([imp, pd.read_csv(f)])
    nice = lambda s: {'h_log10_dose': 'dose (log)', 'h_nacl_equiv_mm': 'NaCl equivalent', 'f_days_application_before_stress': 'days applic. before stress', 'f_soil_ph': 'soil pH', 'h2_n_components': 'n components', 'f_pot_volume_l': 'pot volume', 'f_latitude': 'latitude',
                      'f_nacl_mm': 'NaCl (mM)', 'h_hybrid': 'hybrid status', 'h_crop_group': 'fruit type', 'h_system': 'cultivation system', 'f_organic_matter': 'organic matter', 'is_B_vs_C': 'no stress (B vs C)', 'h_stress_class': 'stress class', 'h2_dujardin': 'biostimulant class', 'h_dujardin': 'biostimulant class',
                      'h_dose_rel_study': 'relative dose in study', 'h_stress_intensity': 'stress intensity', 'h_stress_rank_study': 'stress rank in study', 'timepoint_days': 'time point', 'f_photoperiod_h': 'photoperiod', 'f_temperature_day_c': 'day temperature', 'h2_live_microorganism': 'live microorganism', 'h2_nonliving_microbial_product': 'non-living microbial',
                      'h_potted': 'potted', 'h3_route_foliar': 'foliar application', 'h3_route_seed': 'seed application', 'h3_route_soil_drench': 'soil application', 'h3_abs_latitude': 'absolute latitude', 'h3_log_n_applications': 'n applications (log)', 'f_country': 'country', 'f_ppfd': 'light (PPFD)', 'chl_measure_kind': 'kind of chlorophyll', 'f_biostimulant_class': 'biostimulant (text)'}.get(s, s.replace('h_dj_dj_', '').replace('h2_', '').replace('h3_', '').replace('h_', '').replace('f_', '').replace('_', ' '))
    fig, ax = plt.subplots(3, 2, figsize=(W, 6.2), gridspec_kw=dict(hspace=0.55, wspace=0.62, width_ratios=[0.8, 1]))
    for i, e in enumerate(EPS):
        a = ax[i, 0]; d = imp[(imp.endpoint == e)].sort_values('mean', ascending=False).head(8)[::-1]
        if len(d):
            a.barh(range(len(d)), 1e3 * d['mean'], xerr=1e3 * d['std'], color=EC[e], height=0.62, error_kw=dict(lw=0.5, ecolor='#777')); a.set_yticks(range(len(d))); a.set_yticklabels([nice(s) for s in d.feature], fontsize=5.5)
            print(e, list(zip(d.feature[::-1], (1e3 * d['mean'][::-1]).round(1), (1e3 * d['std'][::-1]).round(1))))
        a.axvline(0, color=INK, lw=0.6); a.set_xlabel('ΔRMSE × 10⁻³ when permuted'); panel(a, 'aceg'[i], f'{ES[e]}: importance', x=-0.45)
        a = ax[i, 1]; m = MODR[MODR.endpoint == e].sort_values('beta').reset_index(drop=True)
        for k, r in m.iterrows():
            lo, hi = r.beta - stats.t.ppf(.975, r.df) * r.se, r.beta + stats.t.ppf(.975, r.df) * r.se; c = EC[e] if r.p_holm < 0.05 else ('#6f7a85' if r.p < 0.05 else '#bcc3ca'); clip_arrow(a, lo, hi, k, -0.6, 0.6, c, 1.4); a.plot(np.clip(r.beta, -0.6, 0.6), k, 'o', color=c, ms=3.2)
            a.text(1.02, k, ('p<0.001' if r.p < 0.001 else f'p={r.p:.3f}') + f' (Holm {r.p_holm:.3f}); {int(r.studies)}', transform=a.get_yaxis_transform(), fontsize=4.9, va='center', color=MUTED)
        a.set_yticks(range(len(m))); a.set_yticklabels([nice(s) for s in m.moderator], fontsize=5.5); a.axvline(0, color=INK, lw=0.6); a.set_xlim(-0.6, 0.6); a.set_xlabel('β (lnRR), 95% CI'); panel(a, 'bdfh'[i], f'{ES[e]}: meta-regression', x=-0.35)
    save(fig, 'F16_moderators')


def gradient():
    sm = pd.concat([pd.read_csv(V5R / 'extra/stress_gradient_study_means.csv'), pd.read_csv(OUT / 'r05_chl_gradient_studies.csv')]); gr = pd.concat([pd.read_csv(V5R / 'extra/stress_gradient.csv'), pd.read_csv(OUT / 'r05_chl_gradient.csv')])
    fig, ax = plt.subplots(2, 3, figsize=(W, 4.6), gridspec_kw=dict(hspace=0.5, wspace=0.28))
    for j, e in enumerate(EPS):
        a = ax[0, j]; txt = []
        for role, mk in (('TRAIN', 'o'), ('TEST', 'D')):
            s = sm[(sm.endpoint == e) & (sm.role == role)]; c = EC[e] if role == 'TRAIN' else INK
            a.scatter(s.D, s.R, s=np.clip(s.k * 2, 4, 26), marker=mk, facecolor=EC[e] if role == 'TRAIN' else 'white', edgecolor='none' if role == 'TRAIN' else INK, lw=0.6, alpha=0.55 if role == 'TRAIN' else 0.95, zorder=2 if role == 'TRAIN' else 3)
            g = gr[(gr.endpoint == e) & (gr.role == role)]
            if len(g) and len(s) > 7:
                g = g.iloc[0]; xs = np.array([s.D.min(), s.D.max()]); a.plot(xs, g.intercept + g.slope * xs, color=c, lw=1.2, ls='-' if role == 'TRAIN' else '--'); txt.append(f'{role} ({len(s)}): {g.slope:.2f} [{g.slope_ci_lo:.2f}, {g.slope_ci_hi:.2f}]\nartefact ≈ {g.null_artefact_slope_approx:.2f}')
        a.text(0.02, 0.0, '\n'.join(txt), transform=a.transAxes, fontsize=5, va='bottom', color=MUTED, linespacing=1.25); a.axhline(0, color='#999', lw=0.5); a.axvline(0, color='#999', lw=0.5); lo, hi = a.get_ylim(); a.set_ylim(lo - 0.45 * (hi - lo), hi)
        a.set_xlabel('Damage D = ln(S/C)'); panel(a, 'abcd'[j], ES[e])
        a.set_ylabel('Effect ln(SB/S)' if j == 0 else '')
        a = ax[1, j]; b = np.linspace(-1, 2.5, 19); s = sm[(sm.endpoint == e) & (sm.D < -0.05)]
        for role in ('TRAIN', 'TEST'):
            z = s[s.role == role]; rr = (z.R / -z.D).clip(-1, 2.5)
            a.hist(rr, bins=b, color=EC[e], alpha=0.75, edgecolor='white', lw=0.4) if role == 'TRAIN' else a.hist(rr, bins=b, histtype='step', color=INK, lw=0.9)
        md = (s[s.role == 'TRAIN'].R / -s[s.role == 'TRAIN'].D).median(); a.axvline(md, color=EC[e], ls='--', lw=1); a.axvline(1, color=INK, lw=0.6); a.text(0.98, 0.93, f'TRAIN median {md:.2f}', transform=a.transAxes, ha='right', fontsize=5.2, color=MUTED)
        a.set_xlabel('Recovered share of the loss'); panel(a, 'def'[j], 'Recovery'); a.set_ylabel('Studies' if j == 0 else '')
    fig.legend(handles=[Line2D([], [], marker='o', ls='-', color='#555', ms=4, label='TRAIN'), Line2D([], [], marker='D', ls='--', mfc='white', color=INK, ms=4, label='TEST')], ncol=2, loc='lower center', bbox_to_anchor=(0.5, -0.04))
    save(fig, 'F17_gradient')


def salinity_inter():
    sal = pd.read_csv(V5R / 'extra/salinity_expected_vs_realised.csv'); ip = pd.read_csv(V5R / 'meta/interactions_pooled.csv'); ipc = pd.read_csv(OUT / 'r05_chl_SxB_pooled.csv'); cs = pd.read_csv(OUT / 'r05_chl_SxB_studies.csv')
    fig = plt.figure(figsize=(W, 4.6)); gs = fig.add_gridspec(2, 12, hspace=0.62, wspace=0.3); a = fig.add_subplot(gs[0, 0:6]); y = 0; yt, yl = [], []; rng = np.random.default_rng(0)
    for e in EPS:
        for role in ('train', 'test'):
            if e in ('yield', 'biomass'):
                k = 'yield' if e == 'yield' else 'dry_biomass'; s = pd.read_csv(V5R / f'meta/interaction_by_study_{k}_{role}_SxB.csv'); r = ip[(ip.endpoint == k) & (ip.role == role) & (ip.type == 'SxB')].iloc[0]
            else:
                s = cs[(cs.endpoint == e) & (cs.role == role)]; r = ipc[(ipc.endpoint == e) & (ipc.role == role)].iloc[0]
            a.scatter(s.effect.clip(-1.1, 1.6), y + rng.uniform(-.2, .2, len(s)), s=6, color=EC[e] if role == 'train' else ELT[e], alpha=0.65, lw=0); clip_arrow(a, r.ci_lo, r.ci_hi, y, -1.1, 1.6, INK, 1.4, 4); a.plot(r.mean_of_study_means, y, 'D', color=INK, ms=4, zorder=5)
            a.text(1.01, y, f'{pct(r.mean_of_study_means):+.0f}% [{pct(r.ci_lo):+.0f}, {pct(r.ci_hi):+.0f}]', transform=a.get_yaxis_transform(), fontsize=5.4, va='center'); yt.append(y); yl.append(f'{ES[e]}, {role.upper()} ({int(r.studies)})'); y -= 1
        y -= 0.3
    a.set_yticks(yt); a.set_yticklabels(yl, fontsize=5.6); a.axvline(0, color=RED, lw=0.6); a.set_xlim(-1.1, 1.6); a.set_xlabel('S×B = ln(SB/S) − ln(B/C), study means'); panel(a, 'a', 'Stress × biostimulant interaction', x=-0.3)
    a = fig.add_subplot(gs[0, 9:12])
    for role, mk, f in (('TRAIN', 'o', EC['yield']), ('TEST', 'D', 'white')):
        s = sal[sal.role == role]; a.scatter(100 * s.expected_loss, 100 * s.realised_loss, s=14, marker=mk, facecolor=f, edgecolor=EC['yield'] if role == 'TRAIN' else INK, lw=0.7, label=f'{role} ({len(s)})')
    s = sal[sal.role == 'TRAIN']; rho = stats.spearmanr(s.expected_loss, s.realised_loss); a.plot([0, 100], [0, 100], color='#888', lw=0.6, ls=':'); a.set_xlabel('Expected loss (%)'); a.set_ylabel('Observed loss (%)'); a.text(0.03, 0.99, f'ρ = {rho.correlation:.2f} (p = {rho.pvalue:.2f})', transform=a.transAxes, fontsize=5.4, va='top'); a.legend(loc='lower right', fontsize=5.2, handletextpad=0.1); panel(a, 'b', 'Yield: salinity', x=-0.3)
    for j, (e, k) in enumerate((('yield', 'yield'), ('biomass', 'dry_biomass'))):
        a = fig.add_subplot(gs[1, 0:3] if j == 0 else gs[1, 4:7]); x = pd.read_parquet(V5 / f'data/train_{k}_interactions.parquet'); z = x[x.contrast_type == 'AxB']; s = pd.read_csv(V5R / f'meta/interaction_by_study_{k}_train_AxB.csv').sort_values('effect'); r = ip[(ip.endpoint == k) & (ip.role == 'train') & (ip.type == 'AxB')].iloc[0]
        a.scatter(s.effect, range(len(s)), s=14, color=EC[e]); a.axvspan(r.ci_lo, r.ci_hi, color=EC[e], alpha=0.15, lw=0); a.axvline(r.mean_of_study_means, color=EC[e], lw=1); a.axvline(0, color=INK, lw=0.6); a.set_yticks([]); a.set_xlabel('A×B interaction (lnRR), study means'); panel(a, 'cd'[j], f'{ES[e]}: A×B ({len(s)})')
        a.text(0.03, 0.97, f'{pct(r.mean_of_study_means):+.0f}% [{pct(r.ci_lo):+.0f}, {pct(r.ci_hi):+.0f}]', transform=a.transAxes, fontsize=5.6, va='top')
    a = fig.add_subplot(gs[1, 9:12]); lev = ['no variance', 'below reference', 'compatible', 'above reference']; col = ['#eeeeee', RED, '#c9ced6', '#1b8a5a']; bot = np.zeros(2); M = np.zeros((4, 2))
    for j, k in enumerate(('yield', 'dry_biomass')):
        x = pd.read_parquet(V5 / f'data/train_{k}_interactions.parquet'); z = x[x.contrast_type == 'AxB']; se = np.sqrt(pd.to_numeric(z.var_effect, errors='coerce')); lo, hi = z.effect - 1.96 * se, z.effect + 1.96 * se; c = np.where(se.isna(), 0, np.where(hi < 0, 1, np.where(lo > 0, 3, 2)))
        for q in range(4):
            M[q, j] = (c == q).sum()
    for q in range(4):
        a.bar([0, 1], M[q], bottom=bot, color=col[q], width=0.6, label=lev[q], edgecolor='#888', lw=0.4); bot += M[q]
        for j in range(2):
            if M[q, j] > 1:
                a.text(j, bot[j] - M[q, j] / 2, int(M[q, j]), ha='center', va='center', fontsize=5.4, color='white' if q == 1 else INK)
    a.set_xticks([0, 1]); a.set_xticklabels(['Fruit yield', 'Dry biomass']); a.set_ylabel('A×B contrasts'); a.legend(loc='upper center', bbox_to_anchor=(0.45, -0.18), ncol=2, fontsize=5.2, columnspacing=0.8, handlelength=1); panel(a, 'e', 'Against the reference', x=-0.25)
    save(fig, 'F18_interactions')


def influence_bias():
    fig, ax = plt.subplots(3, 3, figsize=(W, 5.8), gridspec_kw=dict(hspace=0.6, wspace=0.28, height_ratios=[0.85, 1, 0.95]))
    for j, e in enumerate(EPS):
        a = ax[0, j]; l = LOO[LOO.endpoint == e].sort_values('mu').reset_index(drop=True); r = prim[e]; x = np.arange(len(l)) / len(l)
        a.fill_between(x, pct(l.ci_lo), pct(l.ci_hi), color=ELT[e], alpha=0.5, lw=0); a.plot(x, pct(l.mu), color=EC[e], lw=1.3); a.axhline(pct(r.mu), color=INK, ls='--', lw=0.6); a.set_xticks([]); a.set_xlabel('Study left out (sorted)'); panel(a, 'abcd'[j], ES[e])
        a.text(0.98, 0.03, f'{pct(l.mu.min()):+.0f} to {pct(l.mu.max()):+.0f}%', transform=a.transAxes, fontsize=5.4, ha='right', color=MUTED); a.set_ylabel('Pooled effect, %' if j == 0 else '')
        a = ax[1, j]; nm = {'yield': V5R / 'meta/funnel_yield.csv', 'biomass': V5R / 'meta/funnel_biomass.csv'}.get(e, C8 / f'v8_meta/results/meta/funnel_{e}.csv'); f = pd.read_csv(nm); b = BIAS[BIAS.endpoint == e].iloc[0]; se = np.linspace(0, f.sei.max() * 1.05, 40)
        a.fill_betweenx(se, b.REML_study_level_mu - 1.96 * se, b.REML_study_level_mu + 1.96 * se, color='#eeeeee', lw=0); a.scatter(f.yi, f.sei, s=6, color=EC[e], alpha=0.7, lw=0); a.axvline(b.REML_study_level_mu, color=INK, lw=0.6); a.invert_yaxis(); a.set_xlabel('Study lnRR'); a.set_ylabel('SE' if j == 0 else ''); panel(a, 'def'[j], 'Funnel')
        fp = lambda p: '<0.001' if p < 0.001 else f'{p:.3f}' if p < 0.01 else f'{p:.2f}'
        a.text(0.99, 0.98, f'Begg p {fp(b.begg_ranktest_p)}\nEgger p {fp(b.egger_regtest_p)}\nmultilevel p {fp(b.ml_egger_p)}', transform=a.transAxes, ha='right', va='top', fontsize=4.8, color=MUTED)
        a = ax[2, j]; v = [('Three-level', r.mu), ('Study-level', b.REML_study_level_mu), ('PET', b.PET_mu), ('PEESE', b.PEESE_mu), ('Trim-and-fill', b.trimfill_mu)]
        a.hlines(range(5), 0, [pct(q[1]) for q in v], color=ELT[e], lw=1.6); a.plot([pct(q[1]) for q in v], range(5), 'o', color=EC[e], ms=4)
        for k, q in enumerate(v):
            a.text(pct(q[1]) + 2.5, k, f'{pct(q[1]):+.0f}', fontsize=5.2, va='center')
        a.set_yticks(range(5)); a.set_yticklabels([q[0] for q in v] if j == 0 else []); a.invert_yaxis(); a.set_xlim(0, 60); a.set_xlabel('Pooled effect, %'); panel(a, 'ghi'[j], 'Bias-adjusted')
    save(fig, 'F25_influence_bias')


def chl_measures():
    P = pd.read_csv(OUT / 'r04_pooled.csv'); I = pd.read_csv(OUT / 'r04_intersections.csv')
    fig, ax = plt.subplots(1, 2, figsize=(W, 2.9), gridspec_kw=dict(wspace=0.95, width_ratios=[1, 1.1])); ax = [ax[0], None, ax[1]]
    rows = [('TRAIN_primary', 'all'), ('KIND: printed total', 'printed total'), ('KIND: a + b computed', 'a + b computed'), ('PIGMENT: chlorophyll a', 'chlorophyll a'), ('PIGMENT: chlorophyll b', 'chlorophyll b'), ('BASIS: FRESH_MASS', 'fresh-mass basis'), ('BASIS: DRY_MASS', 'dry-mass basis'), ('BASIS: unspecified / extract volume', 'basis unspecified')]
    for a, e, rr, l in ((ax[0], 'chlorophyll', rows + [('VAR: unlabelled error bars excluded', 'unlabelled bars excluded'), ('VAR: author SD/SE and n only', 'author SD only')], 'a'),):
        p = P[P.endpoint == e].set_index('set')
        for i, (k, n) in enumerate(rr):
            if k not in p.index:
                continue
            r = p.loc[k]; clip_arrow(a, pct(r.pi_lo), pct(r.pi_hi), -i, -60, 160, ELT[e], 2.6); clip_arrow(a, pct(r.lo), pct(r.hi), -i, -60, 160, EC[e], 1.6, 3); a.plot(pct(r.mu), -i, 'o', color=EC[e], ms=3.8, zorder=4); a.text(1.02, -i, f'{pct(r.mu):+.0f} [{pct(r.lo):+.0f}, {pct(r.hi):+.0f}]', transform=a.get_yaxis_transform(), fontsize=5, va='center')
        a.set_yticks([-i for i in range(len(rr))]); a.set_yticklabels([f'{n} ({int(p.loc[k].studies)})' if k in p.index else n for k, n in rr], fontsize=5.4); a.axvline(0, color=INK, lw=0.6); a.set_xlim(-60, 160); a.set_xlabel('Effect, %'); panel(a, l, 'Leaf chlorophyll by measurement', x=-0.5)
    a = ax[2]; I = I[(I.matched_studies >= 10) & (I.a != 'chl_index') & (I.b != 'chl_index')].reset_index(drop=True); y = 0; yt, yl = [], []
    for r in I.itertuples():
        for e, v in ((r.a, r.sd_a_matched), (r.b, r.sd_b_matched)):
            a.barh(y, v, color=EC[e], height=0.8); a.text(v + 0.01, y, f'{v:.2f}', fontsize=5, va='center'); yt.append(y); yl.append(ES[e]); y -= 1
        a.text(1.0, y + 1.5, f'{r.matched_studies} studies\nρ = {r.rho_matched:.2f}', transform=a.get_yaxis_transform(), ha='right', va='center', fontsize=4.9, color=MUTED); y -= 0.6
    a.set_yticks(yt); a.set_yticklabels(yl, fontsize=5.2); a.set_xlim(0, 0.95); a.set_xlabel('SD of study means (lnRR),\nidentical arm pairs'); panel(a, 'b', 'Same experiments', x=-0.3)
    save(fig, 'F30_chl_measures')


if __name__ == '__main__':
    for n in sys.argv[1:]:
        globals()[n]()
