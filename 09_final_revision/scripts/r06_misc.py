import sqlite3, numpy as np, pandas as pd, sys
sys.path.insert(0,'.')
from fstyle import *
A=R/'TFM_A399_Agent_System_v2_2_2026-10-19/TFM_AGENT_SYSTEM_v2_2/exports/DATA_FREEZE_20261113T112939135807Z/TFM_DATABASE_CLASS_A_FINAL.sqlite'; B=R/'TFM_TEST_2024_2026_Agent_System/exports/DATA_FREEZE_20261118T105532769144Z/TFM_DATABASE_CLASS_A_FINAL.sqlite'
for nm,f in (('TRAIN',A),('TEST',B)):
    c=sqlite3.connect(f'file:{f}?mode=ro',uri=True); q=lambda s: pd.read_sql(s,c)
    r=q('select outcome,family,resolved_value_id,resolved_by from wf_reconciliation'); r['kept']=r.resolved_value_id.notna()
    print(nm,len(r)); print(r.groupby('outcome').agg(n=('kept','size'),kept=('kept','sum'))); print(r.groupby('family').outcome.value_counts(normalize=True).round(3).to_string())
    print('evidence_long',q('select count(*) n from evidence_long').n[0],'audited',q('select count(*) n from wf_contrast_audit').n[0], 'reviews',q('select count(*) n from wf_review where decided_by like "%Samarina%"').n[0], q('select kind,count(*) n from wf_review where decided_by like "%Samarina%" group by 1').values.tolist())
    v=q('select source_kind,count(*) n from wf_target_slots group by 1'); print(v.values.tolist())
    print(q("select family,count(*) n, sum(case when fields_conflict like '%\"mean\"%' then 1 else 0 end) m from wf_reconciliation group by 1").values.tolist())
    aud=set(q('select contrast_id from wf_contrast_audit').contrast_id)
    for e in('yield','dry_biomass'):
        x=pd.read_parquet(R/f'TFM_GITHUB_REPO/06_database_corrections_v6/data/{nm.lower()}_{e}_V6.parquet'); z=x[(x.in_default==1)&(x.in_default_v6==0)]; print(e,'removed later',len(z),'of which reviewed',z.contrast_id.isin(aud).sum(), 'reviewed in table',x[x.in_default==1].contrast_id.isin(aud).sum())
a=pd.read_csv(R/'TFM_GITHUB_REPO/06_database_corrections_v6/data/study_audit_corrections_V6.csv'); print(a.study_id.nunique(), a[a.field!='v6_flags'].study_id.nunique(), a[a.field=='v6_flags'].new_value.value_counts().to_dict()); 
g=pd.read_csv(R/'TFM_GITHUB_REPO/06_database_corrections_v6/data/corrections_register_V6.csv',low_memory=False); print(g.columns.tolist()); print(g.iloc[:,:].nunique().to_dict()); 
for c in('rule','rule_id','field'): 
    if c in g: print(g[c].value_counts().head(25).to_dict())
# multiplicity
def bt(ep,m,n=20000):
    P=test_pred(ep); P=P.assign(e2=(P.y-P.pred)**2); t={k:g.groupby('cluster').e2.agg(['sum','size']) for k,g in P[P.model.isin([m,'BASELINE_mean'])].groupby('model')}; k=t[m].index; rng=np.random.default_rng(3); ix=rng.integers(0,len(k),(n,len(k)))
    d=np.sqrt(t[m]['sum'].values[ix].sum(1)/t[m]['size'].values[ix].sum(1))-np.sqrt(t['BASELINE_mean'].loc[k]['sum'].values[ix].sum(1)/t['BASELINE_mean'].loc[k]['size'].values[ix].sum(1)); p=2*min((d>=0).mean(),(d<=0).mean()); return p,np.quantile(d,[.025,.975])
pv={(e,m):bt(e,m)[0] for e,m in(('yield','RIDGE_REF'),('chl_index','RF_REF_wivw_re'),('chlorophyll','MR0'),('chlorophyll','RF_REF_wn'))}; print(pv)
s=sorted((v,k) for k,v in pv.items()); h=0
for i,(v,k) in enumerate(s): h=max(h,min(1,v*(len(s)-i))); print(k,round(v,4),'Holm4',round(h,4))
