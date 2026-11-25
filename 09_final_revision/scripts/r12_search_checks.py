"""r12: (a) additional query ledgers (coverage search and broad expansion); (b) pooled effects by route of discovery;
(c) upper bound of the records excluded by the screening rule that contain terms of the final (wider) scope;
(d) tables for Annex A (results/search/annexA.json)."""
import ast, json, os, pathlib, subprocess, sys
import numpy as np, pandas as pd
R = pathlib.Path(__file__).resolve().parents[2]; OUT = R / 'TFM_FINAL_REVISION/results'; S = OUT / 'search'; T = OUT / 'r11'
L = pathlib.Path(os.environ.get('SEARCH_LEDGER', pathlib.Path.home() / 'Documents/github/SynerPlant-TFM/literature'))
J = {}
# (a)
c = pd.read_csv(L / 'coverage_remediation_query_ledger.csv'); c = c[['route', 'query_id', 'query', 'retrieved_at_utc', 'max_records', 'records_returned', 'upstream_total', 'truncated']]; c.to_csv(S / 'S1b_coverage_search_queries.csv', index=False)
e = pd.read_csv(L / 'expansion_20260911/gate2r_20260911/query_manifest.csv'); e.drop(columns=['family_vocabulary_manifest', 'outcome_fields_requested']).to_csv(S / 'S1c_broad_expansion_queries.csv', index=False)
J['coverage'] = dict(runs=len(c), records=int(c.records_returned.sum())); J['expansion_queries'] = len(e)
# (b)
K = pd.read_csv(S / 'S5_fulltexts_766.csv', dtype=str); lst = set(K[K.route == 'CANDIDATE_LIST'].study_id)
X = pd.read_csv(OUT / 'r04_sets.csv', dtype={'study_id': str, 'contrast_id': str, 'sc': str}); X = X[X.endpoint.isin(['yield', 'biomass', 'chlorophyll']) & (X.set == 'TRAIN_primary')]
pd.concat([X, X[X.study_id.isin(lst)].assign(set='candidate list'), X[~X.study_id.isin(lst)].assign(set='other routes')]).to_csv(T / 'r04_sets.csv', index=False)
subprocess.run([r'C:\Program Files\R\R-4.5.0\bin\Rscript.exe', str(R / 'TFM_FINAL_REVISION/scripts/r04_pool.R'), str(T)], check=True)
P = pd.read_csv(T / 'r04_pooled.csv'); P[['mu', 'lo', 'hi']] = 100 * (np.exp(P[['mu', 'lo', 'hi']]) - 1); J['pooled'] = P[['endpoint', 'set', 'k', 'studies', 'mu', 'lo', 'hi']].round(1).to_dict('records')
# (c)
for n in ast.parse((L.parent / 'scripts/stage3_systematic_search.py').read_text(encoding='utf8')).body:
    if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') in ('STRESS_PATTERNS', 'TREATMENT_PATTERNS'):
        globals()[n.targets[0].id] = ast.literal_eval(n.value)
s = pd.read_csv(L / 'screening.csv', dtype=str); ab = pd.read_csv(L / 'development_abstracts.csv', dtype=str).set_index('record_key').abstract
s = s[(s.screening_decision == 'EXCLUDE') & s.exclusion_or_advance_reason.isin(['WRONG_STRESS', 'WRONG_OR_NO_BIOSTIMULANT'])].copy(); s['txt'] = (s.title.fillna('') + ' ' + s.record_key.map(ab).fillna('')).str.lower()
st = [x for v in STRESS_PATTERNS.values() for x in v] + ['cold', 'chilling', 'low temperature', 'low-temperature', 'fusarium', 'botrytis', 'ralstonia', 'phytophthora', 'rhizoctonia', 'alternaria', 'pathogen', 'disease', 'wilt', 'nematode',
      'virus', 'heavy metal', 'cadmium', 'arsenic', 'nickel', 'nutrient defici', 'phosphorus defici', 'nitrogen defici', 'low phosph', 'low nitrogen', 'alkalin', 'calcareous', 'flood', 'waterlog', 'hypox', 'biotic stress', 'abiotic stress']
tr = [x for v in TREATMENT_PATTERNS.values() for x in v] + ['melatonin', 'salicylic', 'jasmon', 'brassinost', 'spermi', 'putrescine', 'betaine', 'gaba', 'aminobutyric', 'ascorbic', 'trehalose', 'glutathione', 'extract', 'nano']
h = lambda l: s.txt.map(lambda t: any(x in t for x in l))
tom = r'tomato|solanum lycopersicum|lycopersicon'; f = s[s.txt.str.contains(tom) & h(st) & h(tr)]; f = f[~f.doi.str.lower().isin(K.doi.dropna())]
J['rule_upper_bound'] = dict(any_mention=len(f), tomato_in_title=int(f.title.str.lower().str.contains(tom).sum()))
# (d)
q = pd.read_csv(S / 'S1_search_queries.csv'); fp, pr = q[q.search_pass == 'first pass'], q[q.search_pass != 'first pass']
n = lambda d, r, i: int(d[(d.route == r) & (d.query_id == i)].records_returned.iloc[0])
A1 = [['Query', 'Boolean string (Europe PMC)', 'First pass CR / EP / OA', 'Expansion EP / OA']]
for i in fp.query_id.drop_duplicates():
    A1.append([i.replace('_', ' '), fp[(fp.route == 'europe_pmc') & (fp.query_id == i)]['query'].iloc[0], f"{n(fp, 'crossref', i)} / {n(fp, 'europe_pmc', i)} / {n(fp, 'openalex', i)}",
               f"{n(pr, 'europe_pmc_precision', i):,} / {n(pr, 'openalex_precision', i):,}"])
NM = {'yield': 'Fruit yield', 'biomass': 'Dry biomass', 'chlorophyll': 'Leaf chlorophyll'}
cell = lambda ep, z: (lambda r: f'+{r.mu:.0f} [{r.lo:.0f}, {r.hi:.0f}] ({int(r.k):,} / {int(r.studies)})')(P[(P.endpoint == ep) & (P.set == z)].iloc[0])
A2 = [['Endpoint', 'All TRAIN studies', 'Found through the candidate list', 'Found by other routes']] + [[NM[ep], cell(ep, 'TRAIN_primary'), cell(ep, 'candidate list'), cell(ep, 'other routes')] for ep in NM]
J['A1'], J['A2'] = A1, A2
(S / 'annexA.json').write_text(json.dumps(J, indent=1, ensure_ascii=False, default=int), encoding='utf8'); print({k: v for k, v in J.items() if k != 'A1'}); print(len(A1))
