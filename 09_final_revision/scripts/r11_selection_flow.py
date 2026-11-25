"""r11: record-level reconstruction of the search and selection of the TRAIN corpus from the working ledger of the search.
Input: SEARCH_LEDGER (literature/ folder of the search project), class table of the 766 full texts, frozen TRAIN database.
Output: results/search/S1-S6 (bibliographic metadata and decisions only; no abstracts) and results/search/summary.json."""
import os, re, json, hashlib, sqlite3, unicodedata, pathlib, sys
import pandas as pd
R = pathlib.Path(__file__).resolve().parents[2]; O = R / 'TFM_FINAL_REVISION/results/search'; O.mkdir(exist_ok=True); T = R / 'TFM_FINAL_REVISION/results/r11'
L = pathlib.Path(os.environ.get('SEARCH_LEDGER', pathlib.Path.home() / 'Documents/github/SynerPlant-TFM/literature'))
DB = R / 'TFM_A399_Agent_System_v2_2_2026-10-19/TFM_AGENT_SYSTEM_v2_2/exports/DATA_FREEZE_20261113T112939135807Z/TFM_DATABASE_CLASS_A_FINAL.sqlite'
rd = lambda p: pd.read_csv(p, dtype=str); J = {}


def nt(s):
    if pd.isna(s):
        return None
    s = unicodedata.normalize('NFKD', re.sub('<[^>]+>', '', str(s))).encode('ascii', 'ignore').decode()
    s = re.sub(r'[^a-z0-9]', '', s.lower())
    return s if len(s) > 12 else None


def nd(s):
    return re.sub(r'^https?://(dx\.)?doi\.org/', '', str(s).strip().lower()) or None if pd.notna(s) else None


def dois(v):
    return {nd(x) for x in str(v).split(';') if nd(x)} if pd.notna(v) else set()


def w(d, f):
    d.to_csv(O / f, index=False, encoding='utf-8')


# ---- S1 queries: date = file time of the stored raw answers (2-3 Sept 2026)
q = rd(L / 'search_queries.csv'); q1 = q[['phase', 'route', 'query_id', 'query', 'max_records', 'records_returned']].assign(search_pass='first pass')
p = rd(L / 'precision_search_log.csv'); pl = q.set_index(['route', 'query_id'])['query']
p['query'] = [('TITLE_ABS:' + pl['europe_pmc', i]) if r.startswith('europe') else pl['openalex', i] for r, i in zip(p.route, p.query_id)]
p['phase'] = [q[q.query_id == i].phase.iloc[0] for i in p.query_id]
S1 = pd.concat([q1, p[['phase', 'route', 'query_id', 'query', 'max_records', 'records_returned', 'upstream_total']].assign(search_pass='precision expansion')])
S1['executed'] = '2026-09-02/03'
S1['request'] = S1.route.map({'crossref': 'works?query.bibliographic, filter type:journal-article', 'europe_pmc': 'REST search, resultType lite', 'openalex': 'works?search',
                              'europe_pmc_precision': 'REST search with cursor, resultType lite', 'openalex_precision': 'works?search with cursor'})
w(S1, 'S1_search_queries.csv')
ii = lambda x: x.astype(int).sum()
J['first_pass'] = {k: int(v) for k, v in q.groupby('route').records_returned.apply(ii).items()}
J['precision'] = {k: int(v) for k, v in p.groupby('route').records_returned.apply(ii).items()}
J['cap_hits_first_pass'] = {k: int(v) for k, v in (q.records_returned.astype(int) >= q.max_records.astype(int)).groupby(q.route).sum().items()}
J['citation'] = dict(seeds=len(rd(L / 'citation_chaining_seeds.csv')), relations=len(rd(L / 'citation_chaining_relations.csv')), unique=len(rd(L / 'citation_chaining_records.csv')))
# ---- S2 first screening
s = rd(L / 'screening.csv'); J['partition'] = s.evidence_partition.value_counts().to_dict(); s2 = s[s.evidence_partition == 'development']
J['identified_by'] = {c: int((s[c] == 'True').sum()) for c in ('found_systematic_search', 'found_citation_chaining', 'found_precision_search')}
w(s2[['record_key', 'title', 'doi', 'publication_year', 'journal', 'found_systematic_search', 'found_citation_chaining', 'found_precision_search', 'abstract_available',
      'screen_crop_signal', 'screen_stress_labels', 'screen_treatment_labels', 'screening_decision', 'exclusion_or_advance_reason']], 'S2_first_screening_7331.csv')
J['first_screening'] = {f'{a}: {b}': int(n) for (a, b), n in s2.groupby(['screening_decision', 'exclusion_or_advance_reason']).size().items()}
J['abstract_available'] = int((s2.abstract_available == 'True').sum())
# ---- S3 1,732 -> 1,192
pc = rd(L / 'publication_clusters.csv'); d = rd(L / 'screening_deduplicated.csv')
a = s2[s2.screening_decision == 'ADVANCE_FULLTEXT'].merge(pc[['record_key', 'publication_id', 'record_role']], on='record_key')
a = a.merge(d[['publication_id', 'cluster_screening_decision', 'cluster_screening_reason', 'supplemental_abstract_match_status']], on='publication_id')


def out(r):
    if r.record_role != 'CANONICAL':
        return 'DUPLICATE_OF_' + ('RETAINED' if r.cluster_screening_decision == 'ADVANCE_FULLTEXT' else 'EXCLUDED') + '_PUBLICATION'
    return {'ADVANCE_FULLTEXT': 'RETAINED', 'DEFER_TEMPORAL': 'FIRST_PUBLISHED_2024_OR_LATER'}.get(r.cluster_screening_decision, 'EXCLUDED_' + r.cluster_screening_reason)


a['second_step_outcome'] = a.apply(out, axis=1); J['second_step'] = a.second_step_outcome.value_counts().to_dict()
w(a[['record_key', 'publication_id', 'title', 'doi', 'publication_year', 'exclusion_or_advance_reason', 'supplemental_abstract_match_status', 'second_step_outcome', 'cluster_screening_reason']]
  .rename(columns={'exclusion_or_advance_reason': 'first_screening_reason', 'cluster_screening_reason': 'reason_after_second_step'}), 'S3_second_step_1732.csv')
# ---- S4/S5 candidates and full texts
t = rd(L / 'development_fulltext_triage.csv'); g = rd(T / 'feasibility_year_governance.csv'); f = rd(T / 'feasibility_study_level_all_classes.csv').set_index('study_id')
con = sqlite3.connect(f'file:{DB}?mode=ro&immutable=1'.replace("'", '%27'), uri=True)
st = pd.read_sql('select study_id,doi,title,final_disposition from studies', con); wf = pd.read_sql('select study_id,state,notes from wf_study_status', con)
tri = pd.read_sql('select study_id,scope_flag from wf_triage', con)
for x in (st, wf, tri):
    x['study_id'] = x.study_id.astype(str)
cov = rd(L / 'coverage_remediation_unique_records.csv'); m = rd(L / 'expansion_20260911/gate2r_20260911/master_publication_ledger.csv')
inv = {}                                         # D_ keys are SHA-256(DOI)[:16]
for x in (t, s, cov, m, st):
    for c in ('doi', 'doi_aliases', 'version_of_record_doi'):
        if c in x:
            for v in x[c].dropna():
                for y in str(v).split(';'):
                    for z in (y.strip(), nd(y)):
                        if z:
                            inv.setdefault('D_' + hashlib.sha256(z.encode()).hexdigest()[:16], nd(y))
BK = pd.ExcelFile(R / 'TFM_ML_DATABASE_V3.xlsx'); scr = BK.parse('screening', dtype=str).set_index('study_id'); bst = BK.parse('studies', dtype=str)
K = g[['study_id', 'class_final', 'title']].rename(columns={'class_final': 'class_initial'}); K['class_final'] = K.study_id.map(scr.class_final).fillna('REMOVED_DUPLICATE')
K['doi'] = K.study_id.map(inv); sd, sT = {**dict(zip(bst.study_id, bst.doi)), **dict(zip(st.study_id, st.doi))}, {**dict(zip(bst.study_id, bst.title)), **dict(zip(st.study_id, st.title))}
for i, r in K.iterrows():
    if r.study_id.isdigit():                     # numeric keys are positions in the candidate list
        x = t.iloc[int(r.study_id) - 1]; K.at[i, 'doi'] = nd(x.doi); K.at[i, 'title'] = r.title if pd.notna(r.title) else x.title
K['doi'] = K.doi.fillna(K.study_id.map(sd).map(nd)); K['title'] = K.title.fillna(K.study_id.map(sT)); K['nt'] = K.title.map(nt)


def member(x):
    al = set()
    for c in ('doi', 'doi_aliases'):
        if c in x:
            for v in x[c].dropna():
                al |= dois(v)
    ti = set(x.title.map(nt)) - {None}
    return [(a_ in al if a_ else False) or (b_ in ti if b_ else False) for a_, b_ in zip(K.doi, K.nt)]


IN = {'CANDIDATE_LIST': [x or y.isdigit() for x, y in zip(member(t), K.study_id)], 'SCREENED_BUT_EXCLUDED_BY_RULE': member(s2),
      'COVERAGE_SEARCH': member(cov), 'EXPANSION_LEDGER': member(m)}
K['route'] = [next((k for k in IN if IN[k][i]), 'NOT_IN_ANY_STORED_LEDGER') for i in range(len(K))]
ttl = {}
for x in (t, s, cov, m):
    for v, ti in zip(x.doi, x.title):
        for y in dois(v):
            ttl.setdefault(y, ti)
K['title'] = [ti if pd.notna(ti) else ttl.get(x) for ti, x in zip(K.title, K.doi)]
K['screening_evidence'] = K.study_id.map(scr.screening_evidence).fillna(K.study_id.map(f.screening_evidence)); K['screening_note'] = K.study_id.map(scr.notes).fillna(K.study_id.map(f.notes))
K['class_note'] = K.study_id.map(dict(zip(bst.study_id, bst.notes))).where(K.class_initial != K.class_final)
J['class_change'] = {f'{a} -> {b}': int(n) for (a, b), n in K[K.class_initial != K.class_final].groupby(['class_initial', 'class_final']).size().items()}; J['class_final'] = K.class_final.value_counts().to_dict()
K.loc[K.study_id.isin(g[g.known_post_2023 == 'True'].study_id), 'screening_note'] = 'Publication dated 2024 or later in the manifest'
w(K.drop(columns='nt').sort_values(['class_final', 'study_id']), 'S5_fulltexts_766.csv')
J['route_by_class'] = pd.crosstab(K.class_final, K.route).to_dict('index'); J['route'] = K.route.value_counts().to_dict()
kd, kt, kn = set(K.doi.dropna()), set(K.title.map(nt)) - {None}, set(K.study_id)
t['fulltext_in_corpus'] = [(str(i + 1) in kn) or bool((dois(x) | dois(y)) & kd) or (nt(z) in kt) for i, (x, y, z) in enumerate(zip(t.doi, t.doi_aliases, t.title))]
t['access_route_in_metadata'] = t.retrieval_tier.map({'A_KNOWN_LAWFUL_PMC_OA_CACHE': 'PMC open access', 'B_OA_ROUTE_LICENSE_UNVERIFIED': 'open route listed',
                                                      'C_DOI_PUBLICATION_LOOKUP': 'DOI only, no open route listed', 'D_IDENTIFIER_ONLY': 'no DOI and no open route'})
w(t[['publication_id', 'title', 'doi', 'publication_year', 'journal', 'screening_reason', 'access_route_in_metadata', 'fulltext_in_corpus']], 'S4_candidates_1192.csv')
J['candidates'] = pd.crosstab(t.access_route_in_metadata, t.fulltext_in_corpus).rename(columns=str).to_dict('index'); J['candidates_obtained'] = int(t.fulltext_in_corpus.sum())
J['candidates_by_abstract'] = pd.crosstab(t.screening_reason, t.fulltext_in_corpus).rename(columns=str).to_dict('index')
# ---- S6 class A outcome
A = K[K.class_final == 'A'].merge(wf, on='study_id', how='left'); fl = tri[tri.scope_flag.fillna('NONE') != 'NONE'].groupby('study_id').scope_flag.first(); A['scope_flag'] = A.study_id.map(fl)
sys.path.insert(0, str(R / 'TFM_FINAL_REVISION/scripts')); import fstyle
E = {e: set(fstyle.train(e).study_id) for e in fstyle.EPS}
for e in E:
    A[f'in_{e}_table'] = A.study_id.isin(E[e])
A['in_analysis'] = A[[f'in_{e}_table' for e in E]].any(axis=1); A.loc[A.state != 'EXCLUDED_SCOPE', 'scope_flag'] = None
A['reason'] = [n if z == 'EXCLUDED_SCOPE' else ('no yield or dry-biomass value under the endpoint definitions' if z == 'NO_TARGET_CONFIRMED' else '') for z, n in zip(A.state, A.notes)]
w(A[['study_id', 'title', 'doi', 'route', 'state', 'scope_flag', 'reason'] + [f'in_{e}_table' for e in E] + ['in_analysis']], 'S6_classA_399.csv')
J['classA_state'] = A.state.value_counts(dropna=False).rename(index=str).to_dict(); J['scope_flags'] = A[A.state == 'EXCLUDED_SCOPE'].scope_flag.value_counts(dropna=False).rename(index=str).to_dict()
J['state_x_analysis'] = pd.crosstab(A.state, A.in_analysis).rename(columns=str).to_dict('index')
J['analysis_routes'] = {**{e: A[A[f'in_{e}_table']].route.value_counts().to_dict() for e in E}, 'all': A[A.in_analysis].route.value_counts().to_dict()}
X = pd.concat([fstyle.train(e)[['study_id', 'h_stress_class']] for e in E]).drop_duplicates(); X['route'] = X.study_id.map(dict(zip(A.study_id, A.route)))
J['stress_routes'] = pd.crosstab(X.h_stress_class, X.route == 'CANDIDATE_LIST').rename(columns=str).to_dict('index')


def level(z):
    u = str(z).upper()
    if re.match(r'(FULL|METHODS|ABSTRACT/|USER|ADDED FROM MAN)', u):
        return 'full text or methods'
    return 'manual semantic review' if u.startswith('MANUAL') else ('title and abstract' if u.startswith('ABSTRACT') else 'other note')


lev = f.screening_evidence.map(level); J['class_evidence_level'] = lev.value_counts().to_dict()
(O / 'summary.json').write_text(json.dumps(J, indent=1, ensure_ascii=False, default=int), encoding='utf8')
print(json.dumps(J, indent=0, ensure_ascii=False, default=int))
# public copies: no e-mail addresses (article text quoted in screening notes), no file identifiers of the private document store
for fn in O.glob('S*.csv'):
    x = pd.read_csv(fn, dtype=str)
    for c in x.columns:
        x[c] = x[c].str.replace(r'[\w.+-]+@[\w-]+\.[\w.]+', '[e-mail removed]', regex=True).str.replace(r'(?i)\b(file|id|source_file_id|indexed file|active file)[ =:]+1[\w-]{24,}', r'\1 [removed]', regex=True).str.replace(r'\b1[A-Za-z0-9_-]{27,}\b', '[file id removed]', regex=True)
    x.to_csv(fn, index=False)
