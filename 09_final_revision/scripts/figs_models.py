"""Final figures: model selection, uncertainty, TEST, learning curves, applicability, selective prediction, sensitivity, choice, simulation."""
import sys
from fstyle import *
from matplotlib.colors import LinearSegmentedColormap
RM = pd.read_csv(OUT / 'r02_metrics.csv')


def selection():
    O1 = ['BASELINE_mean', 'MR0', 'RIDGE_REF', 'RF_REF', 'RIDGE_V3TE', 'RF_V3TETF', 'STACK_A_REF', 'STACK_A_V3', 'LSTACK_A', 'MR2mt', 'STACK_B_MR0', 'STACK_B_REF', 'STACK_B_V3', 'LSTACK_B']
    O2 = ['BASELINE_mean', 'MR0', 'RIDGE_REF_wivw_re', 'RIDGE_REF_wnone', 'RIDGE_REF_wn', 'RF_REF_wivw_re', 'RF_REF_wn']
    fig = plt.figure(figsize=(W, 5.6)); gs = fig.add_gridspec(2, 2, hspace=0.32, wspace=0.95, height_ratios=[1.45, 1]); ax = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 0])]
    for q, e in enumerate(EPS):
        a = ax[q]; P = cv_oof(e) if e in EPS[:2] else pd.read_parquet(C8R / f'c09_oof_{e}.parquet'); G = boot_gain(P); H = boot_gain(P, weight='study'); om = O1 if q < 2 else O2; n = len(om)
        AG = boot_gain(pd.read_parquet(C8R / f'c09_oof_{e}_authorgroup.parquet')) if q >= 2 else None
        r2 = lambda m: (lambda g: np.mean([1 - ((x.y - x.pred) ** 2).sum() / ((x.y - x.y.mean()) ** 2).sum() for _, x in g.groupby('seed' if 'seed' in g else 'fold')]))(P[P.model == m])
        for i, m in enumerate(om):
            y = n - 1 - i; r, d, lo, hi = G[m]; cond = m in O1[9:]; off = 0.0 if q < 2 else 0.2
            clip_arrow(a, lo, hi, y + off, -38, 22, EC[e], 1.2); a.plot(d, y + off, 'D' if cond else 'o', color=EC[e], mfc='white' if cond else EC[e], ms=4, zorder=4); a.plot(np.clip(H[m][1], -38, 22), y + off, '|', color=INK, ms=6, mew=1.0, zorder=5)
            if AG is not None:
                r_, d_, l_, h_ = AG[m]; clip_arrow(a, l_, h_, y - 0.22, -38, 22, '#8a929a', 1); a.plot(d_, y - 0.22, 's', color='#8a929a', ms=3.2, zorder=4)
            a.text(1.02, y, f'{r:.3f}   {r2(m):+.2f}', transform=a.get_yaxis_transform(), fontsize=5.3, va='center')
        sel = SEL[e]; a.set_yticks(range(n)); a.set_yticklabels([(MODEL[m] + (' ◀' if m in sel else '')) for m in om[::-1]], fontsize=5.6); a.axvline(0, color=INK, lw=0.6, ls='--'); a.set_xlim(-38, 22) if q >= 2 else a.set_xlim(-22, 18)
        a.text(1.02, n - 0.35, 'RMSE    R²', transform=a.get_yaxis_transform(), fontsize=5.3, color=MUTED, va='bottom'); a.set_ylim(-0.7, n - 0.4); a.set_xlabel('CV RMSE vs mean, %'); panel(a, 'abcd'[q], EL[e], x=-0.45)
    fig.legend(handles=[Line2D([], [], marker='o', color='#555', ms=4, lw=1.2, label='a priori'), Line2D([], [], marker='D', mfc='white', color='#555', ms=4, lw=1.2, label='conditional'), Line2D([], [], marker='|', color=INK, ms=6, ls='', label='equal weight per study'), Line2D([], [], marker='s', color='#8a929a', ms=3.2, lw=1, label='folds by research group')], ncol=1, loc='lower center', bbox_to_anchor=(0.72, 0.17))
    save(fig, 'F19_selection')


def uncertainty():
    fig, ax = plt.subplots(1, 3, figsize=(W, 2.5), gridspec_kw=dict(wspace=0.3))
    for q, e in enumerate(EPS):
        a = ax[q]
        if q < 2:
            s = pd.read_csv(V5R / 'v5_cv_summary.csv'); s = s[s.endpoint == e].assign(hw=lambda d: d.PI_width / 2).rename(columns={'coverage95': 'cov'})
        else:
            s = pd.read_csv(C8R / f'c15_uncertainty_{e}.csv').rename(columns={'coverage95': 'cov', 'half_width': 'hw'})
        for r in s.itertuples():
            cond = r.model in ('MR2mt', 'STACK_B_MR0', 'STACK_B_REF', 'STACK_B_V3', 'LSTACK_B'); sel = r.model in SEL[e]
            a.scatter(r.hw, r.cov, s=30 if sel else 13, marker='D' if cond else 'o', facecolor=GREY if r.model == 'BASELINE_mean' and not sel else ('white' if cond else EC[e]), edgecolor=INK if sel else EC[e], lw=1 if sel else 0.7, alpha=1 if sel or r.model in ('BASELINE_mean', 'MR0') else 0.6, zorder=4 if sel else 3)
            if r.model in ('BASELINE_mean', 'MR0') or sel:
                t = {'BASELINE_mean': 'mean', 'MR0': 'MR0', 'RIDGE_REF': 'Ridge', 'STACK_B_REF': 'Ridge+MR2', 'STACK_B_MR0': 'MR0+MR2', 'RF_REF_wn': 'RF', 'RF_REF_wivw_re': 'RF'}[r.model]; a.annotate(t, (r.hw, r.cov), fontsize=5, xytext=(3, 3), textcoords='offset points')
        a.axhline(0.95, color=INK, ls='--', lw=0.6); a.set_ylim(0.91, 0.97); a.set_xlabel('Mean half-width (lnRR)'); a.set_ylabel('CV coverage' if q == 0 else ''); panel(a, 'abcd'[q], ES[e]); a.margins(x=0.22)
    save(fig, 'F20_uncertainty')


def test_contrasts():
    M = {'yield': 'RIDGE_REF', 'biomass': 'BASELINE_mean', 'chlorophyll': 'RF_REF_wn', 'chl_index': 'RF_REF_wivw_re'}; L = {'yield': 'Ridge (selected)', 'biomass': 'mean (selected)', 'chlorophyll': 'RF (secondary)', 'chl_index': 'RF (primary)'}
    fig, ax = plt.subplots(3, 1, figsize=(W, 6.4), gridspec_kw=dict(hspace=0.5)); ax = ax.ravel(); rng = np.random.default_rng(0)
    for q, e in enumerate(EPS):
        a = ax[q]; d = test_pred(e); d = d[d.model == M[e]].copy(); st = d.groupby('study_id').y.median().sort_values().index.tolist(); pos = {s: i for i, s in enumerate(st)}; x = d.study_id.map(pos).values + rng.uniform(-.28, .28, len(d)); out = ((d.y < d.lo) | (d.y > d.hi)).values
        hw = (d.hi - d.lo).mean() / 2
        for s in st:
            z = d[d.study_id == s]; a.fill_between([pos[s] - .42, pos[s] + .42], z.lo.mean(), z.hi.mean(), color=ELT[e], alpha=0.45, lw=0); a.hlines(z.pred.mean(), pos[s] - .42, pos[s] + .42, color=EC[e], lw=1.1)
        a.scatter(x[~out], d.y[~out], s=7, color=EC[e], alpha=0.75, lw=0, zorder=3); a.scatter(x[out], d.y[out], s=13, marker='D', facecolor=RED, edgecolor='white', lw=0.4, zorder=4); a.axhline(0, color=INK, lw=0.5); yl_ = a.get_ylim(); a.set_ylim(yl_[0], yl_[1] + 0.16 * (yl_[1] - yl_[0]))
        a.set_xticks(range(len(st))); a.set_xticklabels(st, rotation=90, fontsize=4.6 if len(st) < 20 else 4); a.set_ylabel('Observed lnRR'); a.set_xlim(-0.7, len(st) - 0.3); panel(a, 'abcd'[q], f'{EL[e]}: {L[e]}, ±{hw:.2f}')
        a.text(0.01, 0.97, f'{len(st)} studies, {len(d)} contrasts; outside interval: {out.sum()} in {d[out].study_id.nunique()} studies', transform=a.transAxes, fontsize=5.2, va='top', color=MUTED)
    save(fig, 'F21_test_contrasts')


def test_rmse():
    tm = pd.read_csv(V5R / 'test/v5_test_metrics_POST_HOC_TEST_REUSE.csv'); cm = pd.read_csv(C8R / 'c12_test_metrics.csv')
    o = {'yield': ['BASELINE_mean', 'MR0', 'RIDGE_REF', 'RF_REF', 'RF_V3TETF', 'LSTACK_A', 'MR2mt', 'STACK_B_MR0', 'STACK_B_REF', 'LSTACK_B'], 'chlorophyll': ['BASELINE_mean', 'MR0', 'RIDGE_REF_wivw_re', 'RIDGE_REF_wnone', 'RIDGE_REF_wn', 'RF_REF_wivw_re', 'RF_REF_wn']}; o['biomass'] = o['yield']; o['chl_index'] = o['chlorophyll']
    fig = plt.figure(figsize=(W, 5.0)); gs = fig.add_gridspec(2, 2, hspace=0.36, wspace=0.95, height_ratios=[1.35, 1]); ax = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 0])]
    for q, e in enumerate(EPS):
        a = ax[q]; t = (tm[tm.endpoint == e] if q < 2 else cm[cm.endpoint == ('CHL_CONTENT' if e == 'chlorophyll' else 'CHL_INDEX')]).set_index('model'); ms = [m for m in o[e] if m in t.index]; y = np.arange(len(ms))[::-1]
        for y_, m in zip(y, ms):
            r = t.loc[m]; a.hlines(y_ - 0.14, r.RMSE_ci_lo, r.RMSE_ci_hi, color=EC[e], lw=0.9); a.plot(r.RMSE, y_ - 0.14, 'o', color=EC[e], ms=4.2); a.plot(r.RMSE_CV, y_ + 0.17, 'o', mfc='white', color=EC[e], ms=3.8); a.text(1.02, y_, f'{r.RMSE:.3f}  {r.coverage95:.3f}', transform=a.get_yaxis_transform(), fontsize=5.3, va='center', color=RED if r.coverage95 < 0.9 else INK)
        a.axvline(t.loc['BASELINE_mean'].RMSE, color=INK, lw=0.6, ls='--'); a.set_yticks(y); a.set_yticklabels([MODEL[m] + (' ◀' if m in SEL[e] else '') for m in ms], fontsize=5.6); a.text(1.02, len(ms) - 0.4, 'TEST\nRMSE   cover.', transform=a.get_yaxis_transform(), fontsize=5, color=MUTED, va='bottom'); a.set_xlabel('RMSE (lnRR)'); a.set_ylim(-0.7, len(ms) - 0.4); panel(a, 'abcd'[q], EL[e], x=-0.45)
    fig.legend(handles=[Line2D([], [], marker='o', mfc='white', color='#555', ls='', ms=4, label='TRAIN cross-validation'), Line2D([], [], marker='o', color='#555', lw=0.9, ms=4, label='TEST, 95% cluster-bootstrap CI'), Line2D([], [], color=INK, ls='--', lw=0.6, label='mean on TEST')], ncol=1, loc='lower center', bbox_to_anchor=(0.72, 0.2))
    save(fig, 'F22_test_rmse')


def test_gain():
    L = pd.read_csv(OUT / 'r02_test_loo.csv'); S = pd.read_csv(OUT / 'r02_study_errors.csv')
    M = {'yield': ['MR0', 'RIDGE_REF', 'STACK_B_REF'], 'biomass': ['MR0', 'RIDGE_REF', 'STACK_B_MR0'], 'chlorophyll': ['MR0', 'RF_REF_wn'], 'chl_index': ['MR0', 'RF_REF_wivw_re']}; KEY = {'yield': 'RIDGE_REF', 'biomass': 'STACK_B_MR0', 'chlorophyll': 'RF_REF_wn', 'chl_index': 'RF_REF_wivw_re'}
    fig, ax = plt.subplots(3, 3, figsize=(W, 5.6), gridspec_kw=dict(hspace=0.55, wspace=0.42, height_ratios=[1.05, 0.8, 1]))
    for q, e in enumerate(EPS):
        a = ax[0, q]; yt = []; yl = []
        for i, m in enumerate(M[e]):
            r = RM[(RM.endpoint == e) & (RM.role == 'TEST') & (RM.model == m)].iloc[0]; y = -i
            for k, o, mk, mf in (('contrast', 0.14, 'o', EC[e]), ('study', -0.14, 's', 'white')):
                clip_arrow(a, r[f'd_RMSE_{k}_lo'], r[f'd_RMSE_{k}_hi'], y + o, -32, 36, EC[e], 1.1); a.plot(r[f'd_RMSE_{k}_pct'], y + o, mk, color=EC[e], mfc=mf, ms=4, zorder=4)
            yt.append(y); yl.append({'MR0': 'MR0', 'RIDGE_REF': 'Ridge', 'STACK_B_REF': 'Ridge+MR2\n(cond.)', 'STACK_B_MR0': 'MR0+MR2\n(cond.)', 'RF_REF_wn': 'RF', 'RF_REF_wivw_re': 'RF'}[m])
        a.set_yticks(yt); a.set_yticklabels(yl, fontsize=5.4); a.axvline(0, color=INK, lw=0.6, ls='--'); a.set_xlim(-32, 36); a.set_ylim(-2.6, 0.6); a.set_xlabel('TEST RMSE vs mean, %'); panel(a, 'abcd'[q], ES[e], x=-0.05)
        a = ax[1, q]; l = L[(L.endpoint == e) & (L.model == KEY[e])].sort_values('d_pct'); a.vlines(range(len(l)), 0, l.d_pct, color=EC[e], lw=1.2); a.plot(range(len(l)), l.d_pct, 'o', color=EC[e], ms=2.4); a.axhline(l.full.iloc[0], color=INK, lw=0.7, ls=':'); a.axhline(0, color=INK, lw=0.6); a.set_xticks([]); a.set_xlabel(f'TEST study left out ({len(l)})'); a.set_ylabel('RMSE vs mean, %' if q == 0 else ''); panel(a, 'def'[q], {'yield': 'Ridge', 'biomass': 'MR0+MR2 (cond.)', 'chlorophyll': 'RF', 'chl_index': 'RF'}[e])
        a = ax[2, q]; s = S[(S.endpoint == e) & (S.role == 'TEST')]; b = s[s.model == 'BASELINE_mean'].set_index('study_id'); m = s[s.model == KEY[e]].set_index('study_id').reindex(b.index); a.scatter(np.sqrt(b.e2), np.sqrt(m.e2), s=np.clip(b.n * 2, 6, 50), color=EC[e], alpha=0.6, lw=0); lim = [0, max(np.sqrt(b.e2).max(), np.sqrt(m.e2).max()) * 1.08]; a.plot(lim, lim, color=INK, lw=0.6, ls=':'); a.set_xlim(lim); a.set_ylim(lim); a.set_xlabel('Study RMSE, mean'); a.set_ylabel('Study RMSE, model' if q == 0 else ''); a.text(0.04, 0.95, f'better in {int((m.e2 < b.e2 - 1e-12).sum())}/{len(b)}', transform=a.transAxes, fontsize=5.4, va='top', color=MUTED); panel(a, 'ghi'[q], 'Per study')
    fig.legend(handles=[Line2D([], [], marker='o', color='#555', ms=4, lw=1.1, label='all contrasts'), Line2D([], [], marker='s', mfc='white', color='#555', ms=4, lw=1.1, label='equal weight per study')], ncol=2, loc='lower center', bbox_to_anchor=(0.5, 0.0))
    save(fig, 'F23_test_gain')


def learning():
    S = pd.concat([pd.read_csv(V5R / 'extra/learning_curves_summary.csv')] + [pd.read_csv(C8R / f'c15_learning_{e}.csv').rename(columns={'target': 'endpoint'}) for e in EPS[2:]])
    fig, ax = plt.subplots(1, 3, figsize=(W, 2.4), gridspec_kw=dict(wspace=0.32))
    for q, e in enumerate(EPS):
        a = ax[q]; d = S[S.endpoint == e]
        for m, g in d.groupby('model'):
            g = g.sort_values('n_train_studies'); ml = m not in ('BASELINE_mean', 'MR0'); c = EC[e] if ml else (GREY if m == 'BASELINE_mean' else INK); ls = '-' if ml else ('-' if m == 'BASELINE_mean' else ':')
            a.plot(g.n_train_studies, g.RMSE, marker='o' if ml else None, ms=3, color=c, ls=ls, lw=1.4 if ml else 1.1)
            if ml:
                a.fill_between(g.n_train_studies, g.RMSE - 1.96 * g.RMSE_se, g.RMSE + 1.96 * g.RMSE_se, color=ELT[e], alpha=0.4, lw=0)
        a.set_xlabel('Training studies'); a.set_ylabel('Outer-fold RMSE' if q == 0 else ''); panel(a, 'abcd'[q], ES[e]); a.set_xlim(left=0)
        a.text(0.97, 0.97, {'yield': 'Ridge', 'biomass': 'Ridge', 'chlorophyll': 'RF, equal st. weight', 'chl_index': 'RF, inverse variance'}[e], transform=a.transAxes, ha='right', va='top', fontsize=5.3, color=EC[e])
    fig.legend(handles=[Line2D([], [], color='#555', marker='o', ms=3, label='machine-learning model (band: ±1.96 SE)'), Line2D([], [], color=GREY, label='mean'), Line2D([], [], color=INK, ls=':', label='three-level mean')], ncol=3, loc='lower center', bbox_to_anchor=(0.5, -0.13))
    save(fig, 'F24_learning')


def ad():
    A = pd.concat([pd.read_csv(V5R / 'extra/applicability_domain_rows.csv')] + [pd.read_csv(C8R / f'c15_ad_rows_{e}.csv').rename(columns={'target': 'endpoint'}) for e in EPS[2:]]); A['cv'] = ~A.role.eq('TEST')
    fig, ax = plt.subplots(3, 3, figsize=(W, 5.2), gridspec_kw=dict(hspace=0.58, wspace=0.3))
    for q, e in enumerate(EPS):
        d = A[A.endpoint == e]; a = ax[0, q]; b = np.linspace(0, 2, 26)
        a.hist(d[d.cv].dist.clip(0, 2), bins=b, density=True, color=EC[e], alpha=0.7); a.hist(d[~d.cv].dist.clip(0, 2), bins=b, density=True, histtype='step', color=INK, lw=0.9); a.axvline(1, color=RED, lw=0.8); a.set_xlabel('Distance / threshold'); a.set_yticks([]); panel(a, 'abcd'[q], ES[e])
        a = ax[1, q]; c = d[d.cv].copy(); c['o'] = pd.qcut(c.dist.rank(method='first'), 8, labels=False); g = c.groupby('o').abs_err.agg(['mean', 'sem']); a.errorbar(g.index + 1, g['mean'], yerr=1.96 * g['sem'], fmt='o-', color=EC[e], ms=3, lw=1.1, elinewidth=0.8); a.set_xlabel('Distance octile (CV)'); a.set_ylabel('MAE' if q == 0 else ''); a.set_ylim(0, None); a.set_xticks([1, 4, 8]); panel(a, 'def'[q], 'Error vs distance')
        a = ax[2, q]; t = []
        for lab, s in (('CV in', d[d.cv & (d.ood == 0)]), ('CV out', d[d.cv & (d.ood == 1)]), ('TEST in', d[~d.cv & (d.ood == 0)]), ('TEST out', d[~d.cv & (d.ood == 1)])):
            t.append((lab, len(s), s.abs_err.mean() if len(s) else np.nan, s.covered.mean() if len(s) else np.nan))
        y = np.arange(4)[::-1]; a.barh(y, [x[2] for x in t], color=[EC[e], ELT[e]] * 2, height=0.62)
        for y_, x in zip(y, t):
            a.text((x[2] if x[2] == x[2] else 0) + 0.02, y_, f'n={x[1]}, cov. {x[3]:.2f}' if x[1] else 'none', fontsize=4.9, va='center')
        a.set_yticks(y); a.set_yticklabels([x[0] for x in t] if q == 0 else []); a.set_xlim(0, 1.45 if e == 'yield' else 0.75); a.set_xlabel('MAE (lnRR)'); panel(a, 'ghi'[q], 'In / out of domain')
    save(fig, 'F24b_domain')


def selective():
    Y = pd.read_csv(V5R / 'selective/selective_summary.csv').rename(columns={'RMSE_ridge': 'RMSE_ml', 'd_ridge_vs_mean': 'd', 'd_ridge_vs_mean_ci_lo': 'lo', 'd_ridge_vs_mean_ci_hi': 'hi', 'coverage_ridge': 'cov'})
    C = pd.concat([pd.read_csv(C8R / f'c15_selective_{e}.csv').rename(columns={'target': 'endpoint', 'd_ml_vs_mean': 'd', 'd_ml_vs_mean_ci_lo': 'lo', 'd_ml_vs_mean_ci_hi': 'hi', 'coverage_ml': 'cov'}) for e in EPS[2:]]); A = pd.concat([Y, C]); print(A.groupby('endpoint').score.unique())
    ren = lambda s: 'local' if 'local' in s.lower() else 'dist' if 'dist' in s.lower() or s.lower().startswith('ad') else 'rand' if 'rand' in s.lower() else 'dis'
    A['s'] = A.score.map(ren); ST = {'local': ('-', 'o', 'local error'), 'dist': ('--', 's', 'distance'), 'dis': ('-.', '^', 'disagreement'), 'rand': (':', 'x', 'random')}
    fig, ax = plt.subplots(3, 3, figsize=(W, 5.2), gridspec_kw=dict(hspace=0.45, wspace=0.32), sharex=True)
    for q, e in enumerate(EPS):
        d = A[A.endpoint == e]
        for k, (ls, mk, _) in ST.items():
            g = d[d.s == k].sort_values('retained_frac')
            if not len(g):
                continue
            c = EC[e] if k == 'local' else ('#9aa5b1' if k == 'rand' else '#5b6770'); x = 100 * g.retained_frac
            ax[0, q].plot(x, g.RMSE_ml, ls=ls, marker=mk, ms=2.8, color=c, lw=1.1); ax[1, q].plot(x, g.d, ls=ls, marker=mk, ms=2.8, color=c, lw=1.1); ax[2, q].plot(x, g['cov'], ls=ls, marker=mk, ms=2.8, color=c, lw=1.1)
            if k == 'local':
                ax[0, q].plot(x, g.RMSE_mean, ls='-', marker='o', mfc='white', ms=2.8, color=INK, lw=0.9); ax[1, q].fill_between(x, g.lo, g.hi, color=ELT[e], alpha=0.45, lw=0)
        ax[1, q].axhline(0, color=INK, lw=0.6); ax[2, q].axhline(0.95, color=INK, lw=0.6, ls='--'); panel(ax[0, q], 'abcd'[q], ES[e]); panel(ax[1, q], 'def'[q], 'Model − mean'); panel(ax[2, q], 'ghi'[q], 'Coverage'); ax[2, q].set_xlabel('Contrasts predicted, %'); ax[2, q].set_ylim(0.92, 1.0)
        if q == 0:
            ax[0, 0].set_ylabel('RMSE'); ax[1, 0].set_ylabel('ΔRMSE'); ax[2, 0].set_ylabel('95% coverage')
    fig.legend(handles=[Line2D([], [], color='#333' if k == 'local' else ('#9aa5b1' if k == 'rand' else '#5b6770'), ls=v[0], marker=v[1], ms=3, label=v[2]) for k, v in ST.items()] + [Line2D([], [], color=INK, marker='o', mfc='white', ms=3, lw=0.9, label='mean on the same rows')], ncol=5, loc='lower center', bbox_to_anchor=(0.5, -0.01), columnspacing=1)
    save(fig, 'F24c_selective')


def sensitivity():
    Y = pd.read_csv(V5R / 'sensitivity/sensitivity_summary.csv'); Y['model'] = Y.model.replace({'RIDGE_REF': 'ML'}); C = pd.concat([pd.read_csv(OUT / f'r05_sens_{e}.csv') for e in EPS[2:] if (OUT / f'r05_sens_{e}.csv').exists()]); A = pd.concat([Y, C])
    O = ['MAIN', 'VAR_CVBAR_ALL', 'VAR_IMPUTED_x0.5', 'VAR_IMPUTED_x1.5', 'N_IMPUTED_3', 'SC_NO_COVARIANCE', 'SC_ONE_PER_CONTROL', 'AUTHOR_SD_ONLY', 'DEF_KNOWN', 'DEF_NO_UNSPECIFIED', 'WITH_BOXPLOTS']; LB = ['main analysis', 'mean CV for all groups', 'imputed CV × 0.5', 'imputed CV × 1.5', 'missing n = 3', 'no shared-control covariance', 'one contrast per control', 'author SD only', 'known definition ¹', 'alternative definition ²', 'box-plot centres included']
    fig, ax = plt.subplots(3, 3, figsize=(W, 6.4), gridspec_kw=dict(hspace=0.58, wspace=0.12)); y = np.arange(len(O))[::-1]
    for q, e in enumerate(EPS):
        d = A[A.endpoint == e]; m0 = d[d.scenario == 'MAIN']
        for y_, s in zip(y, O):
            t = d[d.scenario == s]
            if not len(t):
                ax[0, q].text(0.5, y_, 'n/a', transform=ax[0, q].get_yaxis_transform(), fontsize=4.8, color='#aaa', va='center', ha='center'); continue
            r = t.iloc[0]; clip_arrow(ax[0, q], pct(r.ci_lo), pct(r.ci_hi), y_, 5, 85, EC[e], 1.2); ax[0, q].plot(pct(r.mu), y_, 'o', color=EC[e], ms=3.4)
            ml = t[t.model == 'ML']
            if len(ml):
                ax[1, q].plot(np.clip(ml.ridge_gain_pct.iloc[0], -14, 18), y_, 'o', color=EC[e], ms=3.6); ax[2, q].plot(ml.coverage95.iloc[0], y_, 'o', color=EC[e], ms=3.6)
            z = t[t.model == 'MR0']
            if len(z):
                ax[2, q].plot(z.coverage95.iloc[0], y_, '|', color=INK, ms=6, mew=1)
        ax[0, q].axvline(pct(m0.mu.iloc[0]), color=EC[e], lw=0.6, ls=':'); ax[1, q].axvline(0, color=INK, lw=0.6, ls='--'); ax[2, q].axvline(0.95, color=INK, lw=0.6, ls='--'); ax[0, q].set_xlim(5, 85); ax[1, q].set_xlim(-14, 18); ax[2, q].set_xlim(0.9, 1.0); ax[2, q].set_xticks([0.92, 0.95, 0.98])
        panel(ax[0, q], 'abcd'[q], ES[e]); panel(ax[1, q], 'def'[q], 'ML gain'); panel(ax[2, q], 'ghi'[q], 'Coverage')
        for k, xl in enumerate(('Pooled effect, %', 'ML RMSE vs mean, %', '95% coverage')):
            ax[k, q].set_yticks(y); ax[k, q].set_yticklabels(LB if q == 0 else [], fontsize=5.4); ax[k, q].set_xlabel(xl, fontsize=6.2); ax[k, q].set_ylim(-0.7, len(O) - 0.3)
    save(fig, 'F26_sensitivity')


def rob():
    P = pd.read_csv(OUT / 'r04_pooled.csv'); rows = [('TRAIN_primary', 'all contrasts'), ('RoB: no high risk, experimental unit', 'no high risk: experimental unit'), ('RoB: no high risk, pseudoreplication', 'no high risk: pseudoreplication'), ('RoB: no high risk, unit of analysis', 'no high risk: unit of analysis'), ('RoB: no high risk, co-interventions', 'no high risk: co-interventions'), ('RoB: no high risk in any of the four domains', 'no high risk in all four'), ('RoB: experimental unit judged (low/some concerns)', 'experimental unit judgeable'), ('RoB: replication judged (low/some concerns)', 'replication judgeable'),
            ('VAR: reported n only', 'reported n only'), ('VAR: printed ANOVA CV / LSD excluded', 'printed ANOVA CV / LSD excluded'), ('VAR: printed CV read as arm CV', 'printed CV read as arm CV'), ('VAR: author SD/SE and n only', 'author SD/SE and n only'), ('without biotic stress', 'without biotic stress'), ('study 112 excluded', 'disputed study excluded'), ('CORR: quality core', 'corrected tables, reliability-flagged\nstudies excluded')]
    fig, ax = plt.subplots(1, 2, figsize=(W, 3.3), gridspec_kw=dict(wspace=0.5)); n = len(rows)
    for q, e in enumerate(EPS[:2]):
        a = ax[q]; p = P[P.endpoint == e].set_index('set')
        for i, (k, l) in enumerate(rows):
            y = n - 1 - i
            if k not in p.index:
                a.text(0.5, y, 'not applicable', transform=a.get_yaxis_transform(), fontsize=4.8, color='#aaa', va='center', ha='center'); continue
            r = p.loc[k]; clip_arrow(a, pct(r.lo), pct(r.hi), y, 10, 90, EC[e], 1.3); a.plot(pct(r.mu), y, 'o', color=EC[e], ms=3.8); a.text(1.02, y, f'{pct(r.mu):+.0f} [{pct(r.lo):+.0f}, {pct(r.hi):+.0f}]; {int(r.studies)}', transform=a.get_yaxis_transform(), fontsize=5.1, va='center')
        a.set_yticks(range(n)); a.set_yticklabels([l for _, l in rows[::-1]] if q == 0 else [], fontsize=5.5); a.axvline(pct(p.loc['TRAIN_primary'].mu), color=EC[e], lw=0.7, ls=':'); a.set_xlim(10, 90); a.set_xlabel('Pooled effect, %'); panel(a, 'ab'[q], EL[e])
    save(fig, 'F27_rob_variance')


def limits():
    D = R / 'TFM_GITHUB_REPO/07_train_improvement_v7/results'; A = pd.read_csv(D / 'figV7_panel_a.csv'); B = pd.read_csv(D / 'figV7_panel_b.csv'); Cc = pd.read_csv(D / 'figV7_panel_c.csv')
    A['label'] = A.label.replace({'V5 tables': 'frozen tables', 'V6 corrected': 'corrected tables', '+ 9 recovered studies': '+ 9 recovered studies', 'flagged rows untrained': 'flagged contrasts not trained', 'weights 1/(v+τ²) (V5)': 'inverse-variance weights'})
    fig, ax = plt.subplots(2, 2, figsize=(W, 4.4), gridspec_kw=dict(hspace=0.5, wspace=0.75, height_ratios=[0.75, 1.15])); ax = ax.ravel()
    for a, e, l in ((ax[0], 'yield', 'a'), (ax[1], 'biomass', 'b')):
        d = A[A.endpoint == e].reset_index(drop=True); y = np.arange(len(d))[::-1]; a.hlines(y, d.lo, d.hi, color=EC[e], lw=1.2); a.plot(d.est, y, 'o', color=EC[e], ms=4); a.axvline(0, color=INK, lw=0.6, ls='--'); a.set_yticks(y); a.set_yticklabels(d.label, fontsize=5.7); a.set_xlabel('Ridge RMSE vs mean, %'); panel(a, l, f'{EL[e]}: data and preparation', x=-0.35)
    a = ax[2]; y = np.arange(len(B))[::-1]; sg = (B.d_vs_REF_lo > 0) | (B.d_vs_REF_hi < 0); a.hlines(y, 1e3 * B.d_vs_REF_lo, 1e3 * B.d_vs_REF_hi, color=EC['yield'], lw=1.1)
    a.scatter(1e3 * B.d_vs_REF, y, s=15, facecolor=[EC['yield'] if z else 'white' for z in sg], edgecolor=EC['yield'], lw=0.9, zorder=3); a.axvline(0, color=INK, lw=0.6, ls='--'); a.set_yticks(y); a.set_yticklabels(B.label, fontsize=5.5); a.set_xlabel('ΔRMSE × 10⁻³ when the group is removed'); panel(a, 'c', 'Fruit yield: descriptor groups', x=-0.35)
    a = ax[3]; y = np.arange(len(Cc))[::-1]; a.hlines(y, Cc.lo, Cc.hi, color=EC['yield'], lw=1.2); a.plot(Cc.est, y, 'o', color=EC['yield'], ms=4); a.axvline(0, color=INK, lw=0.6, ls='--'); a.set_yticks(y); a.set_yticklabels(Cc.label, fontsize=5.7); a.set_xlabel('Ridge RMSE vs mean, %'); panel(a, 'd', 'Fruit yield: environmental descriptors', x=-0.35)
    save(fig, 'F28_limits')


def choice():
    Y = pd.read_csv(V5R / 'choice/choice_summary.csv'); C = pd.read_csv(OUT / 'r05_chl_choice.csv')
    fig, ax = plt.subplots(2, 3, figsize=(W, 3.8), gridspec_kw=dict(hspace=0.55, wspace=0.12))
    MY = [('CLASS_PRIOR', 'Class mean'), ('RIDGE_REF', 'Ridge'), ('RF_V3TETF', 'Random Forest'), ('LSTACK_A', 'Stack / RF eq. weight'), ('MR2mt', 'MR2 (cond.)')]; MC = [('CLASS_PRIOR', ''), ('RIDGE_REF_wivw_re', ''), ('RF_REF_wivw_re', ''), ('RF_REF_wn', '')]
    for q, e in enumerate(EPS):
        d = (Y if q < 2 else C); d = d[d.endpoint == e]; M = MY if q < 2 else MC
        for k, (sub, mk, o) in enumerate((('all pairs', 'o', 0.15), ('different class', 's', -0.15))):
            for i, (m, _) in enumerate(M):
                r = d[(d.model == m) & (d.subset == sub) & (d.metric == 'correct')]
                if len(r):
                    r = r.iloc[0]; a = ax[0, q]; a.hlines(-i + o, 100 * r.ci_lo, 100 * r.ci_hi, color=EC[e], lw=1.1); a.plot(100 * r.value, -i + o, mk, color=EC[e], mfc=EC[e] if k == 0 else 'white', ms=3.8)
        for k, (sub, mk, o) in enumerate((('all sets', 'o', 0.15), ('multi-class sets', 's', -0.15))):
            for i, (m, _) in enumerate(M):
                r = d[(d.model == m) & (d.subset == sub) & (d.metric == 'regret_minus_random')]
                if len(r):
                    r = r.iloc[0]; a = ax[1, q]; clip_arrow(a, 100 * r.ci_lo, 100 * r.ci_hi, -i + o, -28, 16, EC[e], 1.1); a.plot(100 * r.value, -i + o, mk, color=EC[e], mfc=EC[e] if k == 0 else 'white', ms=3.8)
        for k, (x0, xl) in enumerate(((50, 'Correct choices, %'), (0, 'Loss vs random choice, %'))):
            a = ax[k, q]; a.axvline(x0, color=INK, lw=0.6, ls='--'); a.set_yticks([-i for i in range(5)]); a.set_yticklabels([l for _, l in MY] if q == 0 else [], fontsize=5.6); a.set_ylim(-4.5, 0.5); a.set_xlabel(xl, fontsize=6); panel(a, 'abcdef'[k * 3 + q], ES[e] if k == 0 else 'Loss')
        ax[0, q].set_xlim(18, 95); ax[1, q].set_xlim(-28, 16)
    fig.legend(handles=[Line2D([], [], marker='o', color='#555', ms=4, lw=1.1, label='all pairs / sets'), Line2D([], [], marker='s', mfc='white', color='#555', ms=4, lw=1.1, label='arms of different biostimulant classes')], ncol=2, loc='lower center', bbox_to_anchor=(0.5, -0.07))
    save(fig, 'F29_choice')


def simulation():
    S = pd.read_csv(V5R / 'simulation/simulation_summary_pooled.csv'); N = pd.read_csv(V5R / 'simulation/simulation_summary_prediction.csv'); print(S.method.unique(), N.method.unique(), S.mech.unique())
    ST = {0: ('#b2182b', 'o'), 1: ('#2166ac', 's'), 2: ('#7b3294', '^'), 3: ('#8a929a', 'D')}
    nm = list(S.method.unique()); fig, ax = plt.subplots(1, 3, figsize=(W, 2.4), gridspec_kw=dict(wspace=0.42))
    lab = lambda m: {'CC': 'complete case', 'V5': 'procedure used (mean CV + covariance)', 'V5_DIAG': 'mean CV, no covariance', 'UNW': 'unweighted study means'}[m]
    o = sorted(nm, key=lambda m: ['complete case', 'procedure used (mean CV + covariance)', 'mean CV, no covariance', 'unweighted study means'].index(lab(m)))
    for i, m in enumerate(o):
        for mech, ls in (('MNAR', '-'), ('MCAR', ':')):
            g = S[(S.method == m) & ((S.mech == mech) | (S.p_miss == 0)) & (S.tau_b == 0.3)].sort_values('p_miss').drop_duplicates('p_miss'); c, mk = ST[i]
            ax[0].plot(100 * g.p_miss, g.bias, ls=ls, marker=mk, ms=3, color=c, lw=1.1); ax[1].plot(100 * g.p_miss, g.coverage, ls=ls, marker=mk, ms=3, color=c, lw=1.1)
    ax[0].axhline(0, color=INK, lw=0.5); ax[1].axhline(0.95, color=INK, lw=0.5, ls='--'); ax[0].set_ylabel('Bias of pooled lnRR'); ax[1].set_ylabel('95% CI coverage'); panel(ax[0], 'a', 'Bias'); panel(ax[1], 'b', 'CI coverage')
    for a in ax[:2]:
        a.set_xlabel('Studies without SD, %')
    g = N.groupby(['tau_b', 'method']).rmse_new.mean().unstack(); x = np.arange(len(g)); c = ['#8a929a', '#1b8a5a']
    for i, m in enumerate(g.columns):
        ax[2].bar(x + (i - 0.5) * 0.36, g[m], 0.34, color=c[i], label='pooled mean' if 'pooled' in m else 'with the true moderator')
        for x_, v in zip(x, g[m]):
            ax[2].text(x_ + (i - 0.5) * 0.36, v + 0.008, f'{v:.2f}', ha='center', fontsize=5)
    ax[2].set_xticks(x); ax[2].set_xticklabels([f'τ = {t}' for t in g.index]); ax[2].set_ylabel('RMSE, new-study contrasts'); ax[2].set_ylim(0, 0.85); ax[2].legend(loc='upper left', fontsize=5.4); panel(ax[2], 'c', 'Prediction')
    fig.legend(handles=[Line2D([], [], color=ST[i][0], marker=ST[i][1], ms=3.2, label=lab(m)) for i, m in enumerate(o)] + [Line2D([], [], color=INK, ls='-', label='SD missing with large effects'), Line2D([], [], color=INK, ls=':', label='SD missing at random')], ncol=3, loc='lower center', bbox_to_anchor=(0.45, -0.22), columnspacing=1)
    save(fig, 'F31_simulation')


def corrected():
    C = FR / 'corrected_chain/v5/results'; a0 = pd.read_csv(V5R / 'meta/pooled_effects.csv'); a1 = pd.read_csv(C / 'meta/pooled_effects.csv'); c0 = pd.read_csv(V5R / 'v5_cv_summary.csv'); c1 = pd.read_csv(C / 'v5_cv_summary.csv'); t0 = pd.read_csv(V5R / 'test/v5_test_metrics_POST_HOC_TEST_REUSE.csv'); t1 = pd.read_csv(C / 'test/v5_test_metrics_POST_HOC_TEST_REUSE.csv')
    fig, ax = plt.subplots(3, 2, figsize=(W, 6.0), gridspec_kw=dict(hspace=0.45, wspace=0.75, height_ratios=[0.8, 1.35, 1.0]))
    SS = [('TRAIN_primary', 'TRAIN, all'), ('TRAIN_SB_vs_S_only', 'TRAIN, stressed only'), ('TRAIN_author_SD_only', 'TRAIN, author SD only'), ('TEST', 'TEST'), ('TRAIN_plus_TEST', 'TRAIN + TEST')]
    for q, e in enumerate(EPS[:2]):
        a = ax[0, q]
        for i, (s, l) in enumerate(SS):
            for d, o, mf in ((a0, 0.16, EC[e]), (a1, -0.16, 'white')):
                r = d[(d.endpoint == e) & (d.set == s)].iloc[0]; clip_arrow(a, pct(r.pi_lo), pct(r.pi_hi), -i + o, -60, 260, EC[e], 0.5); a.hlines(-i + o, pct(r.ci_lo), pct(r.ci_hi), color=EC[e], lw=1.8); a.plot(pct(r.mu), -i + o, 'o', color=EC[e], mfc=mf, ms=3.8, zorder=4)
        a.set_yticks([-i for i in range(5)]); a.set_yticklabels([l for _, l in SS], fontsize=5.7); a.axvline(0, color=INK, lw=0.5); a.set_xlim(-60, 260); a.set_xlabel('Pooled effect, %'); panel(a, 'ab'[q], f'{EL[e]}: meta-analysis', x=-0.3)
        a = ax[1, q]; om = ['BASELINE_mean', 'MR0', 'RIDGE_REF', 'RF_REF', 'RIDGE_V3TE', 'RF_V3TETF', 'STACK_A_REF', 'STACK_A_V3', 'LSTACK_A', 'MR2mt', 'STACK_B_MR0', 'STACK_B_REF', 'STACK_B_V3', 'LSTACK_B']; n = len(om)
        for i, m in enumerate(om):
            y = n - 1 - i; v0 = c0[(c0.endpoint == e) & (c0.model == m)].d_vs_mean_pct.iloc[0]; v1 = c1[(c1.endpoint == e) & (c1.model == m)].d_vs_mean_pct.iloc[0]; a.plot([v0, v1], [y, y], color=EC[e], lw=0.8); a.plot(v0, y, 'o', color=EC[e], ms=3.8); a.plot(v1, y, 'o', color=EC[e], mfc='white', ms=3.8, zorder=4)
        a.set_yticks(range(n)); a.set_yticklabels([MODEL[m] for m in om[::-1]], fontsize=5.4); a.axvline(0, color=INK, lw=0.6, ls='--'); a.set_xlabel('CV RMSE vs mean, %'); panel(a, 'cd'[q], f'{EL[e]}: cross-validation', x=-0.3)
        a = ax[2, q]; tm = ['MR0', 'RIDGE_REF', 'RF_V3TETF', 'LSTACK_A', 'MR2mt', 'STACK_B_MR0', 'STACK_B_REF']; n = len(tm)
        for i, m in enumerate(tm):
            y = n - 1 - i
            for d, o, mf in ((t0, 0.16, EC[e]), (t1, -0.16, 'white')):
                z = d[d.endpoint == e].set_index('model'); b = z.loc['BASELINE_mean'].RMSE; r = z.loc[m]; clip_arrow(a, 100 * r.dRMSE_vs_mean_ci_lo / b, 100 * r.dRMSE_vs_mean_ci_hi / b, y + o, -30, 25, EC[e], 0.9); a.plot(100 * (r.RMSE / b - 1), y + o, 'o', color=EC[e], mfc=mf, ms=3.6, zorder=4)
        a.set_yticks(range(n)); a.set_yticklabels([MODEL[m] for m in tm[::-1]], fontsize=5.4); a.axvline(0, color=INK, lw=0.6, ls='--'); a.set_xlim(-30, 25); a.set_xlabel('TEST RMSE vs mean, %'); panel(a, 'ef'[q], f'{EL[e]}: temporal test', x=-0.3)
    fig.legend(handles=[Line2D([], [], marker='o', color='#555', ms=4, lw=1, label='frozen tables (main analysis)'), Line2D([], [], marker='o', mfc='white', color='#555', ms=4, lw=1, label='corrected tables (complete re-analysis)')], ncol=2, loc='lower center', bbox_to_anchor=(0.5, 0.01))
    save(fig, 'F27b_corrected')


if __name__ == '__main__':
    for n in sys.argv[1:]:
        globals()[n]()
