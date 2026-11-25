import sqlite3,pandas as pd,json,time,urllib.request,urllib.parse,pathlib
R=pathlib.Path(__file__).resolve().parents[2]; OUT=R/'TFM_FINAL_REVISION/results'
A=R/'TFM_A399_Agent_System_v2_2_2026-10-19/TFM_AGENT_SYSTEM_v2_2/exports/DATA_FREEZE_20261113T112939135807Z/TFM_DATABASE_CLASS_A_FINAL.sqlite'; B=R/'TFM_TEST_2024_2026_Agent_System/exports/DATA_FREEZE_20261118T105532769144Z/TFM_DATABASE_CLASS_A_FINAL.sqlite'
rows=[]
for role,db in(('train',A),('test',B)):
    st=pd.read_sql('select study_id,authors,year,title,journal,doi from studies',sqlite3.connect(f'file:{db}?mode=ro',uri=True)); st['study_id']=st.study_id.astype(str); U={}
    for k,f in(('Y',f'TFM_TRAIN_EXPANSION/v5/data/{role}_yield.parquet'),('B',f'TFM_TRAIN_EXPANSION/v5/data/{role}_dry_biomass.parquet'),('C',f'TFM_GITHUB_REPO/08_chlorophyll_target/data/{role}_chlorophyll_V8.parquet'),('I',f'TFM_GITHUB_REPO/08_chlorophyll_target/data/{role}_chl_index_V8.parquet')):
        d=pd.read_parquet(R/f); d=d[d.in_default==1]
        for s in d.study_id.astype(str).unique(): U.setdefault(s,'' ); U[s]+=k
    z=st[st.study_id.isin(U)].copy(); z['endpoints']=z.study_id.map(U); z['role']=role; rows.append(z)
D=pd.concat(rows); C={}
cf=OUT/'crossref_cache.json'
if cf.exists(): C=json.loads(cf.read_text(encoding='utf8'))
for doi in D.doi.dropna().unique():
    if doi in C: continue
    try:
        r=urllib.request.Request('https://api.crossref.org/works/'+urllib.parse.quote(doi,safe='/'),headers={'User-Agent':'reference-list-builder/1.0'}); m=json.load(urllib.request.urlopen(r,timeout=30))['message']
        C[doi]={k:m.get(k) for k in('author','issued','published-online','published-print','title','container-title','volume','issue','page','article-number','publisher','type')}
    except Exception as e: C[doi]={'error':str(e)}
    time.sleep(0.12)
    if len(C)%25==0: cf.write_text(json.dumps(C),encoding='utf8'); print(len(C),flush=True)
cf.write_text(json.dumps(C),encoding='utf8'); D.to_csv(OUT/'r07_included.csv',index=False,encoding='utf8'); print(len(D),D.role.value_counts().to_dict(),sum('error' in v for v in C.values()),[k for k,v in C.items() if 'error' in v])
