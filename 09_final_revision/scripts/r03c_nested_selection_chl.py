import sys,pathlib,runpy,time,numpy as np,pandas as pd
R=pathlib.Path(__file__).resolve().parents[2]; T0=sys.argv[1]; AG=sys.argv[2:]; OUT=R/'TFM_FINAL_REVISION/results'
G=runpy.run_path(str(R/'TFM_GITHUB_REPO/08_chlorophyll_target/scripts/c09_cv_three_targets.py'),run_name='x') if False else None
import importlib.util
spec=importlib.util.spec_from_file_location('c09',R/'TFM_GITHUB_REPO/08_chlorophyll_target/scripts/c09_cv_three_targets.py'); c=importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
cv,T=c.cv,c.T; CX={'BASELINE_mean':0,'MR0':1}; tag=T0+('_authorgroup' if AG else '')
oof=pd.read_parquet(R/f'TFM_GITHUB_REPO/08_chlorophyll_target/results/c09_oof_{tag}.parquet'); rows=[];preds=[]
for seed in c.SEEDS:
    folds=cv.make_folds('cluster',seed)
    for f in range(cv.N_OUTER):
        tr=T[T.study_id.map(folds)!=f].reset_index(drop=True); E={}
        for a,b in cv.inner_splits(cv.inner_groups(tr,'cluster'),seed=seed+f+5000):
            x,v=tr.iloc[a].reset_index(drop=True),tr.iloc[b].reset_index(drop=True)
            mu,lo,hi,m0,_=cv.fit_mr(x,v,'MR0',c.EP); tau2=m0.sigma2.sum(); P={'MR0':mu,'BASELINE_mean':np.full(len(v),x.target.mean())}
            c.r5.V3Featurizer.TE,c.r5.V3Featurizer.TFIDF=[],False
            for m,w in c.CONFIGS: P[f'{m}_REF_w{w}']=cv.fit_predict_ml(m,x,v,c.cat,c.num,w,tau2,'cluster',seed+f)[0]
            for m,p in P.items(): E.setdefault(m,[]).append((v.target.values-p)**2)
        rm=pd.DataFrame([dict(model=m,RMSE=np.sqrt(np.concatenate(v).mean())) for m,v in E.items()]); rm['cx']=rm.model.map(CX).fillna(2)+rm.model.str.startswith('RF')*1
        n=rm[rm.RMSE<=rm.RMSE.min()*1.01].sort_values(['cx','RMSE']).iloc[0]
        rows.append(dict(endpoint=tag,seed=seed,fold=f,category='A',selected=n.model,inner_RMSE=n.RMSE)); preds.append(oof[(oof.seed==seed)&(oof.fold==f)&(oof.model==n.model)])
        print(tag,seed,f,n.model,flush=True)
pd.DataFrame(rows).to_csv(OUT/f'r03_selected_{tag}.csv',index=False); pd.concat(preds).to_parquet(OUT/f'r03_oof_{tag}.parquet',index=False)
