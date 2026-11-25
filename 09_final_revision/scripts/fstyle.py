"""Common style of the final figure set: fixed endpoint order and colours in every figure
(fruit yield -> dry biomass -> leaf chlorophyll)."""
import pathlib, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

R = pathlib.Path(__file__).resolve().parents[2]
V5 = R / 'TFM_TRAIN_EXPANSION/v5'; V5R = V5 / 'results'; C8 = R / 'TFM_GITHUB_REPO/08_chlorophyll_target'; C8R = C8 / 'results'
FR = R / 'TFM_FINAL_REVISION'; OUT = FR / 'results'; FIG = FR / 'figures'; FIG.mkdir(exist_ok=True)
W = 7.0
EPS = ['yield', 'biomass', 'chlorophyll']
EL = {'yield': 'Fruit yield', 'biomass': 'Dry biomass', 'chlorophyll': 'Leaf chlorophyll', 'chl_index': 'Chlorophyll index (SPAD)'}
ES = {'yield': 'Fruit yield', 'biomass': 'Dry biomass', 'chlorophyll': 'Leaf chlorophyll', 'chl_index': 'Chl index (SPAD)'}
EC = {'yield': '#2166ac', 'biomass': '#1b8a5a', 'chlorophyll': '#c8641b', 'chl_index': '#7b3294'}
ELT = {'yield': '#a9c8e6', 'biomass': '#a6dcc2', 'chlorophyll': '#f2c59f', 'chl_index': '#d3b5df'}
INK, MUTED, GRID, GREY, RED = '#222222', '#666666', '#e3e3e3', '#9aa5b1', '#b2182b'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7, 'axes.titlesize': 8, 'axes.labelsize': 7, 'xtick.labelsize': 6.3, 'ytick.labelsize': 6.3,
                     'legend.fontsize': 6.2, 'legend.frameon': False, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#555555',
                     'axes.linewidth': 0.6, 'xtick.major.width': 0.5, 'ytick.major.width': 0.5, 'xtick.major.size': 2.5, 'ytick.major.size': 2.5, 'axes.grid': False, 'svg.fonttype': 'none'})
STRESS = {'SALINITY': 'Salinity', 'DROUGHT': 'Drought', 'HEAT': 'Heat', 'COLD': 'Cold', 'NUTRIENT': 'Nutrient', 'BIOTIC': 'Biotic', 'COMBINED': 'Combined',
          'HEAVY_METAL': 'Heavy metal', 'CHEMICAL_TOXICITY': 'Chemical tox.', 'NONE': 'No stress (B vs C)', 'ALKALINITY_CALCAREOUS': 'Alkalinity', 'FLOOD_HYPOXIA': 'Flooding',
          'OTHER_MANAGEMENT': 'Other (management)', 'OTHER': 'Other', 'LIGHT_UV_OZONE': 'Light/UV', 'other': 'Other'}
CLASS = {'DJ_BENEFICIAL_FUNGI': 'Fungi (AMF, Trichoderma)', 'DJ_BENEFICIAL_BACTERIA': 'Bacteria (PGPR)', 'DJ_SEAWEED_BOTANICAL': 'Seaweed / botanical', 'DJ_INORGANIC': 'Inorganic (Si, Se, nano)',
         'DJ_PROTEIN_N': 'Protein / amino acids', 'DJ_HUMIC_FULVIC': 'Humic / fulvic', 'DJ_CHITOSAN_BIOPOLYMER': 'Chitosan / biopolymers', 'DJ_MIXTURE': 'Mixtures',
         'DJ_OTHER_NON_DUJARDIN': 'Other (non-du Jardin)', 'DJ_MICROBIAL_DERIVED_NONLIVING': 'Microbial, non-living', 'DJ_MICROBIAL_UNSPECIFIED': 'Microbial, unspecified', 'DJ_UNCLASSIFIED': 'Unclassified', 'other': 'Other'}
MODEL = {'BASELINE_mean': 'Mean (baseline)', 'MR0': 'Three-level mean (MR0)', 'RIDGE_REF': 'Ridge, design', 'RF_REF': 'RF, design', 'RIDGE_V3TE': 'Ridge, recoded + TE',
         'RF_V3TETF': 'RF, recoded + TE + text', 'STACK_A_REF': 'Stack Ridge + RF, design', 'STACK_A_V3': 'Stack Ridge + RF, recoded', 'LSTACK_A': 'Learned stack A', 'MR2mt': 'MR2 (cond.)',
         'STACK_B_MR0': 'MR0 + MR2 (cond.)', 'STACK_B_REF': 'Ridge + MR2 (cond.)', 'STACK_B_V3': 'Ridge recoded + MR2 (cond.)', 'LSTACK_B': 'Learned stack B (cond.)',
         'RIDGE_REF_wivw_re': 'Ridge, inverse-variance', 'RIDGE_REF_wnone': 'Ridge, unweighted', 'RIDGE_REF_wn': 'Ridge, equal study weight', 'RF_REF_wivw_re': 'RF, inverse-variance', 'RF_REF_wn': 'RF, equal study weight'}
SEL = {'yield': ('RIDGE_REF', 'STACK_B_REF'), 'biomass': ('BASELINE_mean', 'STACK_B_MR0'), 'chlorophyll': ('MR0', 'RF_REF_wn'), 'chl_index': ('RF_REF_wivw_re', None)}
pct = lambda x: 100 * (np.exp(x) - 1)


def panel(ax, letter, title, x=0.0):
    ax.set_title(f'{letter}  {title}', loc='left', fontsize=7.8, fontweight='bold', color=INK, x=x)


def save(fig, name, pad=0.03):
    fig.savefig(FIG / f'{name}.png', dpi=300, bbox_inches='tight', pad_inches=pad, facecolor='white')
    fig.savefig(FIG / f'{name}.pdf', bbox_inches='tight', pad_inches=pad)
    plt.close(fig); print('saved', name, flush=True)


def clip_arrow(ax, x0, x1, y, lo, hi, color, lw, z=2):
    """horizontal interval with an explicit arrow where it leaves the axis"""
    a, b = max(x0, lo), min(x1, hi); ax.hlines(y, a, b, color=color, lw=lw, zorder=z)
    if x1 > hi:
        ax.plot(hi, y, marker='>', color=color, ms=2.8, clip_on=False, zorder=z)
    if x0 < lo:
        ax.plot(lo, y, marker='<', color=color, ms=2.8, clip_on=False, zorder=z)


def meta(name):
    return pd.concat([pd.read_csv(V5R / 'meta' / name), pd.read_csv(C8 / 'v8_meta/results/meta' / name)], ignore_index=True)


def train(ep, role='train'):
    f = V5 / f'data/{role}_{"yield" if ep == "yield" else "dry_biomass"}.parquet' if ep in ('yield', 'biomass') else C8 / f'data/{role}_{ep}_V8.parquet'
    d = pd.read_parquet(f); d = d[d.in_default == 1].copy(); d['study_id'] = d.study_id.astype(str); return d


def cv_oof(ep):
    if ep in ('yield', 'biomass'):
        return pd.concat([pd.read_parquet(V5R / f'v5_cv_oof_{ep}_{s}.parquet') for s in (11, 22, 33)])
    return pd.read_parquet(C8R / f'c15_uncertainty_oof_{ep}.parquet')


def test_pred(ep):
    if ep in ('yield', 'biomass'):
        P = pd.read_csv(V5R / 'test/v5_test_predictions_POST_HOC_TEST_REUSE.csv'); return P[P.endpoint == ep]
    P = pd.read_csv(C8R / 'c12_test_predictions.csv'); return P[P.endpoint == ('CHL_CONTENT' if ep == 'chlorophyll' else 'CHL_INDEX')]


def boot_gain(P, base='BASELINE_mean', weight='contrast', B=2000, seed=1):
    """% change of RMSE vs the mean with study-bootstrap CI for every model of a prediction table"""
    P = P.assign(e2=(P.y - P.pred) ** 2, study_id=P.study_id.astype(str)); rng = np.random.default_rng(seed); out = {}
    T = {m: g.groupby('study_id').e2.agg(['sum', 'size', 'mean']) for m, g in P.groupby('model')}
    st = T[base].index; ix = rng.integers(0, len(st), (B, len(st)))
    f = (lambda t, i=slice(None): np.sqrt(t['sum'].values[i].sum(-1) / t['size'].values[i].sum(-1))) if weight == 'contrast' else (lambda t, i=slice(None): np.sqrt(t['mean'].values[i].mean(-1)))
    for m, t in T.items():
        t = t.reindex(st); d = 100 * (f(t, ix) / f(T[base], ix) - 1)
        out[m] = (float(f(t)), 100 * (float(f(t)) / float(f(T[base])) - 1), *np.quantile(d, [.025, .975]))
    return out
