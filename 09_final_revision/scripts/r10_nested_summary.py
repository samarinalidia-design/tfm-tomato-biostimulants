from fstyle import *
for tag in('yield','biomass','chlorophyll','chl_index','chl_index_authorgroup'):
    f=OUT/f'r03_oof_{tag}.parquet'
    if not f.exists(): continue
    P=pd.read_parquet(f); ep=tag.split('_author')[0]; base=cv_oof(ep) if ep in EPS[:2] else pd.read_parquet(C8R/f'c09_oof_{tag}.parquet'); base=base[base.model=='BASELINE_mean']
    sel=pd.read_csv(OUT/f'r03_selected_{tag}.csv')
    for cat in (['A','B'] if ep in EPS[:2] else ['A']):
        p=P[P.category==cat] if 'category' in P else P; Q=pd.concat([p.assign(model='PROC'),base[base.seed.isin(p.seed.unique())]]); 
        c=boot_gain(Q,B=4000); s=boot_gain(Q,weight='study',B=4000); r=[np.sqrt(((g.y-g.pred)**2).mean()) for _,g in p.groupby('seed')]
        print(tag,cat,'seeds',p.seed.nunique(),'folds',len(sel[sel.category==cat]),'RMSE',round(np.mean(r),4),np.round(r,4),'contrast',np.round(c['PROC'],3),'study',np.round(s['PROC'],3),'R2',round(1-((p.y-p.pred)**2).sum()/((p.y-p.y.mean())**2).sum(),3)); print(sel[sel.category==cat].selected.value_counts().to_dict())
        if cat=='A' and ep=='yield': 
            x=sel[sel.category=='A']; print('inner gain of selected',((x.inner_RMSE/x.inner_base-1)*100).describe().round(2).to_dict())
