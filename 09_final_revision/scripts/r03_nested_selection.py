"""r03: the WHOLE selection procedure (model family + feature set + 1 % simplicity rule) inside the inner loop; the outer folds
then score the procedure, not the winner. Outer folds/seeds identical to the published CV; outer predictions are re-used."""
import sys,pathlib,time,numpy as np,pandas as pd
R=pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0,str(R/'TFM_TRAIN_EXPANSION/v5/scripts'))
_a=sys.argv; sys.argv=sys.argv[:1]
import v5_02_cv_select as S
from v5_common import cv,SEEDS,SCHEME
sys.argv=_a; ep=sys.argv[1]; OUT=R/'TFM_FINAL_REVISION/results'; CAT=S.CATEGORY
L=OUT/f'r03_{ep}.lock'
if L.exists(): sys.exit('locked')
L.write_text('x')
rows=[];preds=[]
for seed in SEEDS:
    df,pool=S.pools(ep,cv.Y,cv.B); folds=cv.make_folds(SCHEME,seed)
    oof=pd.read_parquet(R/f'TFM_TRAIN_EXPANSION/v5/results/v5_cv_oof_{ep}_{seed}.parquet')
    for f in range(cv.N_OUTER):
        tr=df[df.study_id.map(folds)!=f].reset_index(drop=True); trm=pool[pool.study_id.map(folds)!=f].reset_index(drop=True)
        t0=time.time(); E={}
        for a,b in cv.inner_splits(cv.inner_groups(tr,SCHEME),seed=seed+f+5000):
            tri,vai=tr.iloc[a].reset_index(drop=True),tr.iloc[b].reset_index(drop=True)
            tm=trm[~trm.dependency_cluster_id.isin(set(vai.dependency_cluster_id))].reset_index(drop=True)
            o,tau2=S.members(tri,vai,tm,ep,seed+f,set(S.LB)|{'RF_REF'},'ns')
            o['BASELINE_mean']=(np.full(len(vai),tri.target.mean()),)*3
            
            for nm,mem in S.EQUAL.items(): o[nm]=(np.mean([o[k][0] for k in mem],axis=0),)*3   # learned stacks left out of the inner loop (computing time)
            for m,(p,*_) in o.items(): E.setdefault(m,[]).append((vai.target.values-p)**2)
        rm=pd.DataFrame([dict(endpoint=ep,category=CAT[m],model=m,RMSE=np.sqrt(np.concatenate(v).mean())) for m,v in E.items()])
        sel=S.select_final(rm); te=oof[oof.fold==f]
        for r in sel.itertuples():
            rows.append(dict(endpoint=ep,seed=seed,fold=f,category=r.category,selected=r.selected,inner_RMSE=r.RMSE,inner_base=rm.set_index('model').RMSE['BASELINE_mean']))
            x=te[te.model==r.selected].assign(category=r.category,seed=seed); preds.append(x)
        print(ep,seed,f,sel.set_index('category').selected.to_dict(),round(time.time()-t0),flush=True)
        pd.DataFrame(rows).to_csv(OUT/f'r03_selected_{ep}.csv',index=False); pd.concat(preds).to_parquet(OUT/f'r03_oof_{ep}.parquet',index=False)
