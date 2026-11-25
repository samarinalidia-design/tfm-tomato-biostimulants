"""Figures 35 and 36: error decomposition with type-specific baselines; training weights, damage prediction and availability (yield)."""
import sys
from fstyle import *
X = OUT / 'r13'
MOD = {'yield': 'RIDGE_REF', 'biomass': 'RIDGE_REF', 'chlorophyll': 'RF_REF_wn'}; MN = {'yield': 'Ridge', 'biomass': 'Ridge', 'chlorophyll': 'Random Forest'}


def decomposition():
    D = pd.read_csv(X / 'r14_decomposition.csv'); S = pd.read_csv(X / 'r14_subsets.csv')
    fig, ax = plt.subplots(2, 3, figsize=(W, 4.9), gridspec_kw=dict(hspace=0.55, wspace=0.42, height_ratios=[1, 1.15]))
    for q, e in enumerate(EPS):
        a = ax[0, q]; y, yt, yl = 0, [], []
        for role in ('CV', 'TEST'):
            for m, l in (('BASELINE_mean', 'mean'), ('TYPE_study', 'means by type'), (MOD[e], 'model')):
                r = D[(D.endpoint == e) & (D.role == role) & (D.model == m)].iloc[0]; x = 0
                for c, al in (('A', 1.0), ('T', 0.55), ('W', 0.25)):
                    v = r[f'{c}_study']; a.barh(y, v, left=x, color=EC[e], alpha=al, height=0.72, edgecolor='white', lw=0.6); x += v
                a.text(x + 0.004, y, f'{x:.3f}', va='center', fontsize=5.2); yt.append(y); yl.append(f'{l}, {"CV" if role == "CV" else "TEST"}'); y -= 1
            y -= 0.5
        a.set_yticks(yt); a.set_yticklabels(yl if q == 0 else [], fontsize=5.4); a.set_xlim(0, 0.31 if e == 'yield' else 0.185); a.set_xlabel('Mean squared error (lnRR²)'); panel(a, 'abc'[q], f'{EL[e]}: {MN[e]}', x=0)
        a = ax[1, q]; y, yt, yl = 0, [], []
        for sub, sl in (('ALL', 'all'), ('SB_vs_S', 'stressed'), ('B_vs_C', 'unstressed')):
            for bs, bl in (('BASELINE_mean', 'vs mean'), ('TYPE_study', 'vs means by type'), ('TYPE_STRESS_shrunk', 'vs type × stress')):
                for role, off in (('CV', 0.17), ('TEST', -0.17)):
                    r = S[(S.endpoint == e) & (S.role == role) & (S.subset == sub) & (S.base == bs) & (S.model == MOD[e])].iloc[0]
                    clip_arrow(a, r.d_study_lo, r.d_study_hi, y + off, -42, 32, EC[e] if role == 'CV' else ELT[e], 1.2)
                    a.plot(np.clip(r.d_study, -42, 32), y + off, 'o', color=EC[e], mfc=EC[e] if role == 'CV' else 'white', ms=3.4, zorder=4)
                yt.append(y); yl.append(f'{sl}: {bl}'); y -= 1
            y -= 0.35
        a.axvline(0, color=INK, lw=0.6, ls='--'); a.set_yticks(yt); a.set_yticklabels(yl if q == 0 else [], fontsize=5.2); a.set_xlim(-42, 32); a.set_xlabel('Change of RMSE, %\n(equal weight per study)'); panel(a, 'def'[q], f'{ES[e]}: {MN[e]}', x=0)
    fig.legend(handles=[Patch(fc='#555', alpha=1, label='study mean'), Patch(fc='#555', alpha=0.55, label='difference between contrast types within a study'), Patch(fc='#555', alpha=0.25, label='rest within type and study'),
                        Line2D([], [], marker='o', color='#555', ms=3.4, lw=1.2, label='CV'), Line2D([], [], marker='o', mfc='white', color='#555', ms=3.4, lw=1.2, label='TEST')], ncol=5, loc='lower center', bbox_to_anchor=(0.5, -0.045), columnspacing=1.0, handlelength=1.4)
    fig.subplots_adjust(left=0.17, right=0.99, wspace=0.13)
    save(fig, 'F35_decomposition')


def yieldchecks():
    Q = pd.read_csv(X / 'r13_summary_corrected.csv').set_index('model'); F = pd.read_csv(X / 'r13_summary_frozen.csv').set_index('model'); C = pd.read_csv(X / 'r13_constants_corrected.csv'); CF = pd.read_csv(X / 'r13_constants_frozen.csv')
    A = pd.read_csv(X / 'r15_availability.csv'); H = pd.read_csv(X / 'r16_dhat.csv'); Z = pd.read_csv(X / 'r16_summary.csv')
    fig = plt.figure(figsize=(W, 6.0)); gs = fig.add_gridspec(2, 2, hspace=0.52, wspace=0.75, width_ratios=[1.05, 1]); a = fig.add_subplot(gs[0, 0])
    WL = {'ivw_global': 'inverse variance (published)', 'ivw_fold': 'inverse variance, constants per fold', 'none': 'equal per contrast', 'study': 'equal per study'}; y, yt, yl = 0, [], []
    for m, ml in (('RIDGE', 'Ridge'), ('RF', 'RF')):
        for w in WL:
            r = Q.loc[f'{m}|{w}']; f = F.loc[f'{m}|{w}']; clip_arrow(a, r.d_study_lo, r.d_study_hi, y, -16, 12, EC['yield'], 1.3); a.plot(r.d_study, y, 'o', color=EC['yield'], ms=4, zorder=4); a.plot(r.d_contrast, y, '|', color=INK, ms=7, mew=1.1, zorder=5); a.plot(f.d_study, y - 0.28, 's', color=GREY, ms=2.8)
            yt.append(y); yl.append(f'{ml}: {WL[w]}'); y -= 1
        y -= 0.3
    for k, l in (('RIDGE|study+timing', 'Ridge, equal per study + timing'), ('PROCEDURE_study', 'nested choice (study metric)'), ('PROCEDURE_contrast', 'nested choice (contrast metric)')):
        r = Q.loc[k]; f = F.loc[k]; clip_arrow(a, r.d_study_lo, r.d_study_hi, y, -16, 12, EC['yield'], 1.3); a.plot(r.d_study, y, 'o', color=EC['yield'], ms=4, zorder=4); a.plot(r.d_contrast, y, '|', color=INK, ms=7, mew=1.1, zorder=5); a.plot(f.d_study, y - 0.28, 's', color=GREY, ms=2.8); yt.append(y); yl.append(l); y -= 1
    a.axvline(0, color=INK, lw=0.6, ls='--'); a.set_yticks(yt); a.set_yticklabels(yl, fontsize=5.2); a.set_xlim(-16, 12); a.set_xlabel('CV RMSE vs mean, %'); panel(a, 'a', 'Training weights', x=-0.55)
    a.legend(handles=[Line2D([], [], marker='o', color=EC['yield'], ms=4, lw=1.3, label='equal weight per study (primary)'), Line2D([], [], marker='|', color=INK, ms=7, ls='', label='over contrasts'), Line2D([], [], marker='s', color=GREY, ms=2.8, ls='', label='frozen tables, per study')], loc='lower center', bbox_to_anchor=(0.1, -0.36), ncol=3, fontsize=5.2, columnspacing=0.9, handlelength=1.2)
    a = fig.add_subplot(gs[0, 1]); s = H.groupby('study_id')[['y', 'dhat']].mean(); a.scatter(s.dhat, s.y, s=13, color=EC['yield'], alpha=0.75, lw=0); lim = (-2.5, 0.5); a.plot(lim, lim, color=INK, lw=0.6, ls='--'); a.set_xlim(-1.4, 0.2); a.set_ylim(-2.6, 0.55)
    import json; I = json.loads((X / 'r16_info.json').read_text()); a.text(0.03, 0.97, f"{I['studies']} studies\nr = {I['r_study_means']:.2f}, R² = {I['R2_study_weight']:.2f}", transform=a.transAxes, va='top', fontsize=5.8); a.set_xlabel('Predicted stress damage D̂'); a.set_ylabel('Observed D = ln(S/C)'); panel(a, 'b', 'Stress damage before the experiment', x=-0.12)
    a = fig.add_subplot(gs[1, 0]); A = A.iloc[::-1].reset_index(drop=True); bc = {b: c for b, c in zip(dict.fromkeys(A.block[::-1]), ['#0b3c6f', '#2166ac', '#4f8fc7', '#86b4dc', '#b3bec9', '#7d8894'])}
    for i, r in A.iterrows():
        a.barh(i, r.share, color=bc[r.block], height=0.7); a.text(r.share + 1.5, i, f'{int(r.reported)}/{int(r.applicable)}', va='center', fontsize=4.8)
    a.axvline(50, color=INK, lw=0.6, ls=':'); a.set_yticks(range(len(A))); a.set_yticklabels(A.descriptor, fontsize=4.8); a.set_xlim(0, 118); a.set_xticks([0, 25, 50, 75, 100]); a.set_xlabel('Studies reporting a usable value, %'); panel(a, 'c', 'Availability of descriptors', x=-0.55)
    a = fig.add_subplot(gs[1, 1]); y, yt, yl = 0, [], []
    for w, m, l in (('yield vs mean', 'RIDGE_study', 'Ridge'), ('yield vs mean', 'RIDGE_study+Dhat', 'Ridge + predicted damage'), ('yield vs mean', 'RIDGE_study+Dobs', 'Ridge + observed damage'), ('stage 1: D', 'dhat', 'damage D̂ itself')):
        r = Z[(Z.what == w) & (Z.model == m)].iloc[0]; mk = 'D' if 'Dobs' in m else 'o'; clip_arrow(a, r.d_study_lo, r.d_study_hi, y, -24, 16, EC['yield'], 1.3); a.plot(np.clip(r.d_study, -24, 16), y, mk, color=EC['yield'], mfc='white' if mk == 'D' else EC['yield'], ms=4, zorder=4); a.plot(np.clip(r.d_contrast, -24, 16), y, '|', color=INK, ms=7, mew=1.1, zorder=5); yt.append(y); yl.append(l); y -= 1
    a.axvline(0, color=INK, lw=0.6, ls='--'); a.set_yticks(yt); a.set_yticklabels(yl, fontsize=5.4); a.set_ylim(-3.6, 0.6); a.set_xlim(-24, 16); a.set_xlabel('CV RMSE vs the corresponding mean, %'); panel(a, 'd', 'Two-stage prediction', x=-0.3)
    save(fig, 'F36_yieldchecks')


if __name__ == '__main__':
    for n in sys.argv[1:]:
        globals()[n]()
