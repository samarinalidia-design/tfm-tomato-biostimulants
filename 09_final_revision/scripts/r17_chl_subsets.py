"""r17: stressed chlorophyll contrasts by biostimulant class, fitted separately with the main three-level model (r04_pool.R), and Table D1
from the same class x stress matrix as Figures 10-11 (one calculation for text, figures and annex)."""
import json, subprocess
from fstyle import *
T = OUT / 'r17'; T.mkdir(exist_ok=True)
d = train('chlorophyll'); d = d[d.contrast_type == 'SB_vs_S'].reset_index(drop=True); d['sc'] = d.study_id + '|' + d.experiment_key.astype(str) + '|' + d.arm_key_c.astype(str)
d['contrast_id'] = d.contrast_id.astype(str) if 'contrast_id' in d else [str(i) for i in range(len(d))]
mk = lambda x, n: pd.DataFrame(dict(endpoint='chlorophyll', set=n, contrast_id=x.contrast_id, study_id=x.study_id, yi=x.effect, vi=x.var_lnrr_imp, sc=x.sc, covc=x.var_lnrr_imp / 2))
L = [mk(d, 'ALL')] + [mk(g, 'class ' + k) for k, g in d.groupby('h2_dujardin')] + [mk(g, 'stress ' + k) for k, g in d.groupby('h_stress_class')]
pd.concat(L).to_csv(T / 'r04_sets.csv', index=False); subprocess.run([r'C:\Program Files\R\R-4.5.0\bin\Rscript.exe', 'r04_pool.R', str(T)], check=True)
p = pd.read_csv(T / 'r04_pooled.csv'); p[['mu', 'lo', 'hi', 'pi_lo', 'pi_hi']] = pct(p[['mu', 'lo', 'hi', 'pi_lo', 'pi_hi']]); print(p[['set', 'k', 'studies', 'mu', 'lo', 'hi', 'pi_lo', 'pi_hi']].round(1).to_string())
m = meta('class_x_stress_matrix.csv'); m = m[(m.endpoint == 'chlorophyll') & (m.stress != 'NONE') & (m.studies >= 3) & m.mu.notna()].sort_values(['studies', 'k'], ascending=False)
NM = {'DJ_BENEFICIAL_BACTERIA': 'bacteria (PGPR)', 'DJ_PROTEIN_N': 'protein hydrolysates', 'DJ_BENEFICIAL_FUNGI': 'fungi (AMF, Trichoderma)', 'DJ_OTHER_NON_DUJARDIN': 'other (non-du Jardin)', 'DJ_INORGANIC': 'inorganic (Si, Se, nano)',
      'DJ_SEAWEED_BOTANICAL': 'seaweed / botanical', 'DJ_CHITOSAN_BIOPOLYMER': 'chitosan / biopolymers', 'DJ_MIXTURE': 'mixtures'}
s = lambda v: f'{v:+.0f}'.replace('-', '−')
rows = [['Stress × biostimulant class', 'Studies', 'Mean effect, % [95% CI]', '95% PI, new contrast in a new study, %', 'Contrasts']]
for r in m.itertuples():
    rows.append([f'{STRESS[r.stress]} × {NM.get(r.biostimulant_class, r.biostimulant_class)}', int(r.studies), f'{s(pct(r.mu))} [{s(pct(r.ci_lo))}, {s(pct(r.ci_hi))}]' + (' *' if r.studies < 5 else ''), f'{s(pct(r.pi_lo))} to {s(pct(r.pi_hi))}', int(r.k)])
(OUT / 'tableD1.json').write_text(json.dumps(rows, ensure_ascii=False), encoding='utf8')
for r in rows:
    print(r)
