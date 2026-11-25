"""Methods schematics (final wording, no version labels)."""
from fstyle import *
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
B, G, O, P, Y, N = ('#eef4fb', '#2166ac'), ('#eef7f1', '#1b8a5a'), ('#fdf2e9', '#c8641b'), ('#f5eef8', '#7b3294'), ('#fbf8e6', '#a8880f'), ('#f3f4f6', '#6b7280')


def box(ax, x, y, w, h, title, body, c, tf=7.2, bf=6.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.0,rounding_size=0.012', fc=c[0], ec=c[1], lw=1.0))
    ax.text(x + 0.014, y + h - 0.02, title, fontsize=tf, fontweight='bold', color=INK, va='top'); ax.text(x + 0.014, y + h - 0.062, body, fontsize=bf, color=INK, va='top', linespacing=1.4)


def arrow(ax, a, b, col='#6b7280'):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='-|>', mutation_scale=9, lw=1.0, color=col, shrinkA=0, shrinkB=0))


def workflow():
    fig, ax = plt.subplots(figsize=(W, 6.3)); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
    box(ax, 0.0, 0.84, 0.485, 0.15, '1  Literature search and screening', 'Crossref, Europe PMC, OpenAlex\n42,977 records → 12,141 unique → 766 full texts\nclass A (tomato + stress + biostimulant): 399 studies', B)
    box(ax, 0.515, 0.84, 0.485, 0.15, '1b  Temporal test corpus', 'publications first online 2024–2026\nsame screening protocol, collected separately\n108 records → 80 full texts → 58 processed', O)
    box(ax, 0.0, 0.635, 1.0, 0.165, '2  Extraction and verification (relational databases)', 'document extraction → two independent extraction passes → reconciliation and adjudication → author review\nevery value linked to its page, table or figure (source receipts)\ntwo databases frozen separately: TRAIN (≤ 2023, 13 Nov 2026) and TEST (2024–2026, 18 Nov 2026)', G)
    box(ax, 0.0, 0.43, 1.0, 0.165, '3  Analysis tables (identical rules for TRAIN and TEST)', 'verified corrections → lnRR and variance → missing variances from the TRAIN mean CV → shared controls, dependency clusters\nTRAIN contrasts / studies: yield 831 / 76 · dry biomass 1,452 / 172 · leaf chlorophyll 607 / 94\nTEST: yield 117 / 16 · dry biomass 378 / 31 · leaf chlorophyll 63 / 15', Y, bf=5.8)
    box(ax, 0.0, 0.165, 0.485, 0.225, '4a  Meta-analysis (average effects)', 'three-level random-effects model\npooled effects and prediction intervals\nsubgroups and meta-regression\nstress gradient, S×B and A×B interactions\npublication bias and influence', P)
    box(ax, 0.515, 0.165, 0.485, 0.225, '4b  Prediction (new studies)', 'mean baselines, Ridge, Random Forest, stacks\nnested cross-validation grouped by dependency cluster\npre-specified selection rule\nmodel freeze → one evaluation on TEST', P)
    box(ax, 0.0, 0.0, 1.0, 0.125, '5  Robustness and additional checks', 'equal weight per study · selection nested in the inner loop · re-analysis of corrected tables · risk-of-bias and variance sensitivity\nlearning curves · applicability domain · selective prediction · choice between biostimulants · simulation with known truth', B, bf=5.8)
    for x in (0.24, 0.76):
        arrow(ax, (x, 0.84), (x, 0.80)); arrow(ax, (x, 0.43), (x, 0.39)); arrow(ax, (x, 0.165), (x, 0.125))
    arrow(ax, (0.5, 0.635), (0.5, 0.595)); save(fig, 'F01_workflow')


def schema():
    fig, ax = plt.subplots(figsize=(W, 3.7)); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off'); k = dict(tf=7, bf=5.9)
    def b(x, y, t, s, c):
        ax.add_patch(FancyBboxPatch((x, y), 0.28, 0.2, boxstyle='round,pad=0,rounding_size=0.015', fc=c[0], ec=c[1], lw=1)); ax.text(x + 0.015, y + 0.165, t, fontsize=7, fontweight='bold', va='top'); ax.text(x + 0.015, y + 0.105, s, fontsize=5.9, va='top', linespacing=1.35)
    b(0.0, 0.76, 'Identity / corpus', 'studies · files · screening\nsource receipts', B); b(0.36, 0.76, 'Experimental design', 'experiments · context\nstudy relations', G); b(0.72, 0.76, 'Intervention', 'arms · components\nstress factors · application', Y)
    b(0.18, 0.43, 'Observations', 'measurements · raw observations\noutcome dictionary', O); b(0.54, 0.43, 'Data assets', 'raw files and matrices\n(registered only)', P); b(0.18, 0.1, 'Quality control', 'provenance · risk of bias\nverification status', N); b(0.54, 0.1, 'Effects / dependence', 'contrasts · covariance\nshared controls · clusters', B)
    for p, q in (((0.28, 0.86), (0.36, 0.86)), ((0.64, 0.86), (0.72, 0.86)), ((0.46, 0.76), (0.34, 0.63)), ((0.8, 0.76), (0.7, 0.63)), ((0.32, 0.43), (0.32, 0.3)), ((0.68, 0.43), (0.68, 0.3)), ((0.46, 0.2), (0.54, 0.2)), ((0.46, 0.43), (0.58, 0.3))):
        arrow(ax, p, q)
    ax.text(0.5, 0.02, 'Source values are never overwritten; units, SDs, categories and contrasts are derived layers.', ha='center', fontsize=6, color=MUTED); save(fig, 'F02_schema')


def extraction():
    fig, ax = plt.subplots(figsize=(W, 2.5)); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
    S = [('1 Corpus', 'manifest of full texts\nand supplements', B), ('2 Documents', 'Docling, PyMuPDF,\nOCR if needed,\ntables and figures', G), ('3 Two passes', 'A: semantic extraction\nB: blind verification\nfigures: two calibrated\nreadings', O), ('4 Reconciliation', 'agreement accepted;\nconflicts and one-pass\nvalues adjudicated\nagainst the page', P), ('5 Author review', 'unresolved cases,\ndesign questions,\nsource-linked check of\ncontrasts', Y)]
    for i, (t, b, c) in enumerate(S):
        x = i * 0.2045; ax.add_patch(FancyBboxPatch((x, 0.25), 0.182, 0.7, boxstyle='round,pad=0,rounding_size=0.015', fc=c[0], ec=c[1], lw=1)); ax.text(x + 0.012, 0.88, t, fontsize=6.9, fontweight='bold', va='top'); ax.text(x + 0.009, 0.72, b, fontsize=5.4, va='top', linespacing=1.4)
        if i < 4:
            arrow(ax, (x + 0.182, 0.4), (x + 0.2045, 0.4))
    ax.text(0.5, 0.1, 'Source priority: machine-readable supplement > supplementary table > main-text table > value in text > calibrated figure digitisation.', ha='center', fontsize=6, color=MUTED); save(fig, 'F03_extraction')


def contrasts():
    fig, ax = plt.subplots(figsize=(W, 3.3)); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
    for (x, y, t, c) in ((0.02, 0.7, 'C\nno stress, untreated', N), (0.02, 0.18, 'B\nbiostimulant only', G), (0.36, 0.7, 'S\nstress, untreated', O), (0.36, 0.18, 'SB\nstress + biostimulant', B)):
        ax.add_patch(FancyBboxPatch((x, y), 0.2, 0.18, boxstyle='round,pad=0,rounding_size=0.02', fc=c[0], ec=c[1], lw=1)); ax.text(x + 0.1, y + 0.09, t, ha='center', va='center', fontsize=6.8, linespacing=1.4)
    for a, b, t, p in (((0.22, 0.79), (0.36, 0.79), 'ln(S/C)\nstress damage D', (0.29, 0.94)), ((0.46, 0.7), (0.46, 0.36), 'ln(SB/S)\neffect under stress', (0.56, 0.53)), ((0.12, 0.7), (0.12, 0.36), 'ln(B/C)\neffect without stress', (0.23, 0.53))):
        arrow(ax, a, b, INK); ax.text(*p, t, ha='center', va='center', fontsize=6.4, color=INK)
    ax.text(0.29, 0.05, 'S×B interaction = ln(SB/S) − ln(B/C)', ha='center', fontsize=6.8)
    ax.text(0.68, 0.93, 'Effect size', fontsize=7.4, fontweight='bold', va='top'); ax.text(0.68, 0.85, 'lnRR = ln(mean treated / mean reference)\neffect (%) = 100 × (exp lnRR − 1)\nsampling variance v = CV²/n (treated)\n      + CV²/n (reference)', fontsize=6.2, va='top', linespacing=1.5)
    ax.text(0.68, 0.45, 'Two biostimulants A and B', fontsize=7.4, fontweight='bold', va='top'); ax.text(0.68, 0.37, 'A×B = ln(AB) − ln(A) − ln(B) + ln(C)\n0 = multiplicative reference\nCI > 0: above; CI < 0: below;\nCI includes 0: compatible with it', fontsize=6.2, va='top', linespacing=1.5); save(fig, 'F04_contrasts')


def validation():
    fig, ax = plt.subplots(figsize=(W, 2.9)); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off'); ax.text(0.0, 0.97, 'Outer loop: 5 folds of dependency clusters × 3 seeds', fontsize=7, fontweight='bold', va='top')
    for r in range(5):
        for c in range(5):
            ax.add_patch(plt.Rectangle((0.0 + c * 0.085, 0.75 - r * 0.125), 0.08, 0.1, fc='#c8641b' if c == r else '#c9dbee', ec='white'))
        ax.text(0.435, 0.80 - r * 0.125, f'fold {r + 1}', fontsize=6, color=MUTED, va='center')
    ax.text(0.0, 0.17, 'orange: validation studies, never seen in training\nblue: training studies', fontsize=6, color=MUTED, va='top', linespacing=1.4)
    def b(y, t, s, c):
        ax.add_patch(FancyBboxPatch((0.56, y), 0.44, 0.44, boxstyle='round,pad=0,rounding_size=0.015', fc=c[0], ec=c[1], lw=1)); ax.text(0.575, y + 0.4, t, fontsize=7, fontweight='bold', va='top'); ax.text(0.575, y + 0.31, s, fontsize=6, va='top', linespacing=1.45)
    b(0.54, 'Inside each training part', '3 inner folds by cluster: hyper-parameters, encoders,\nstack weights and residual-based interval width.\nNo information from the validation studies.', P)
    b(0.0, 'Selection, freeze, test', 'lowest mean outer RMSE, simpler model within 1%;\nrefit on all TRAIN, frozen with SHA-256;\nTEST 2024–2026 predicted once.\nCheck: selection repeated in the inner loop.', O)
    arrow(ax, (0.49, 0.6), (0.56, 0.74)); arrow(ax, (0.78, 0.54), (0.78, 0.44)); save(fig, 'F05_validation')


if __name__ == '__main__':
    workflow(); schema(); extraction(); contrasts(); validation()
