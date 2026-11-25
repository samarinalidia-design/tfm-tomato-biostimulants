"""r02: metrics with equal weight per study, coverage with cluster-bootstrap CI, error distribution between studies,
leave-one-study-out influence on the TEST gain. Uses only stored out-of-fold and frozen TEST predictions."""
import pathlib, numpy as np, pandas as pd
R=pathlib.Path(__file__).resolve().parents[2]; V5=R/'TFM_TRAIN_EXPANSION/v5/results'; CH=R/'TFM_GITHUB_REPO/08_chlorophyll_target/results'; OUT=R/'TFM_FINAL_REVISION/results'
SEL={'yield':['BASELINE_mean','MR0','RIDGE_REF','STACK_B_REF'],'biomass':['BASELINE_mean','MR0','STACK_B_MR0','RIDGE_REF'],
     'chlorophyll':['BASELINE_mean','MR0','RF_REF_wn'],'chl_index':['BASELINE_mean','MR0','RF_REF_wivw_re']}
def cvpred(ep):
    if ep in('yield','biomass'):
        P=pd.concat([pd.read_parquet(V5/f'v5_cv_oof_{ep}_{s}.parquet').assign(seed=s) for s in(11,22,33)])
    else: P=pd.read_parquet(CH/f'c15_uncertainty_oof_{ep}.parquet').rename(columns={'dependency_cluster_id':'cluster'})
    return P
def tepred(ep):
    if ep in('yield','biomass'):
        P=pd.read_csv(V5/'test/v5_test_predictions_POST_HOC_TEST_REUSE.csv'); P=P[P.endpoint==ep]
    else:
        P=pd.read_csv(CH/'c12_test_predictions.csv'); P=P[P.endpoint==('CHL_CONTENT' if ep=='chlorophyll' else 'CHL_INDEX')]
    return P.assign(seed=0)
def agg(g):
    e=g.pred-g.y; c=((g.y>=g.lo)&(g.y<=g.hi)).astype(float) if 'lo' in g else pd.Series(np.nan,index=g.index)
    t=pd.DataFrame(dict(study_id=g.study_id.astype(str),e2=e**2,ae=e.abs(),c=c,seed=g.seed))
    return t.groupby('study_id').agg(e2=('e2','mean'),ae=('ae','mean'),c=('c','mean'),se2=('e2','sum'),sae=('ae','sum'),sc=('c','sum'),n=('e2','size'))
rows=[];stu=[];loo=[]
for ep in SEL:
    for role,P in(('TRAIN_CV',cvpred(ep)),('TEST',tepred(ep))):
        A={m:agg(P[P.model==m]) for m in SEL[ep] if (P.model==m).any()}
        st=A['BASELINE_mean'].index; B=4000; rng=np.random.default_rng(7); ix=rng.integers(0,len(st),(B,len(st)))
        def q(v): return np.nanquantile(v,[.025,.975])
        b=A['BASELINE_mean']
        for m,a in A.items():
            a=a.reindex(st); r=dict(endpoint=ep,role=role,model=m,studies=len(st),contrasts=int(P[(P.model==m)].contrast_id.nunique()))
            f=dict(RMSE_contrast=lambda a,i=slice(None):np.sqrt(a.se2.values[i].sum(-1)/a.n.values[i].sum(-1)),
                   RMSE_study=lambda a,i=slice(None):np.sqrt(a.e2.values[i].mean(-1)),
                   MAE_contrast=lambda a,i=slice(None):a.sae.values[i].sum(-1)/a.n.values[i].sum(-1),
                   MAE_study=lambda a,i=slice(None):a.ae.values[i].mean(-1),
                   COV_contrast=lambda a,i=slice(None):a.sc.values[i].sum(-1)/a.n.values[i].sum(-1),
                   COV_study=lambda a,i=slice(None):a.c.values[i].mean(-1))
            for k,fn in f.items():
                r[k]=float(fn(a)); bs=fn(a,ix); r[k+'_lo'],r[k+'_hi']=q(bs)
            for k in('RMSE_contrast','RMSE_study','MAE_contrast','MAE_study'):
                fn=f[k]; r['d_'+k+'_pct']=100*(float(fn(a))/float(fn(b.reindex(st)))-1); d=100*(fn(a,ix)/fn(b.reindex(st),ix)-1); r['d_'+k+'_lo'],r['d_'+k+'_hi']=q(d)
            se=np.sqrt(a.e2); r['study_RMSE_median'],r['study_RMSE_q25'],r['study_RMSE_q75'],r['study_RMSE_max']=se.median(),se.quantile(.25),se.quantile(.75),se.max()
            r['studies_better_than_mean']=int((a.e2<b.reindex(st).e2-1e-12).sum()); rows.append(r)
            stu.append(a.assign(endpoint=ep,role=role,model=m).reset_index())
            if role=='TEST':
                full=r['d_RMSE_contrast_pct']
                for s in st:
                    k=[x for x in st if x!=s]; aa=a.loc[k]; bb=b.loc[k]
                    loo.append(dict(endpoint=ep,model=m,left_out=s,n_out=int(a.loc[s].n),full=full,full_study=r['d_RMSE_study_pct'],d_pct=100*(np.sqrt(aa.se2.sum()/aa.n.sum())/np.sqrt(bb.se2.sum()/bb.n.sum())-1),
                        d_study_pct=100*(np.sqrt(aa.e2.mean())/np.sqrt(bb.e2.mean())-1),coverage=aa.sc.sum()/aa.n.sum()))
pd.DataFrame(rows).to_csv(OUT/'r02_metrics.csv',index=False); pd.concat(stu).to_csv(OUT/'r02_study_errors.csv',index=False); L=pd.DataFrame(loo); L.to_csv(OUT/'r02_test_loo.csv',index=False)
pd.set_option('display.width',260,'display.max_columns',60)
X=pd.DataFrame(rows)
print(X[['endpoint','role','model','studies','contrasts','RMSE_contrast','RMSE_study','MAE_contrast','MAE_study','COV_contrast','COV_contrast_lo','COV_contrast_hi','COV_study','COV_study_lo','COV_study_hi']].round(3).to_string())
print(X[['endpoint','role','model','d_RMSE_contrast_pct','d_RMSE_contrast_lo','d_RMSE_contrast_hi','d_RMSE_study_pct','d_RMSE_study_lo','d_RMSE_study_hi','d_MAE_study_pct','d_MAE_study_lo','d_MAE_study_hi','studies_better_than_mean','study_RMSE_median']].round(2).to_string())
print(L.groupby(['endpoint','model']).agg(full=('full','first'),lo=('d_pct','min'),hi=('d_pct','max'),slo=('d_study_pct','min'),shi=('d_study_pct','max'),clo=('coverage','min'),chi=('coverage','max')).round(3))
for ep,m in(('chlorophyll','RF_REF_wn'),('chl_index','RF_REF_wivw_re')): print(L[(L.endpoint==ep)&(L.model==m)].sort_values('d_pct').round(2).to_string())
