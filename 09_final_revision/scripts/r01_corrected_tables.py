"""r01: corrected-data chain. Copies the corrected tables (in_default_v6 rows only) into an isolated clone of the frozen
pipeline, so that EVERY step (meta-analysis, 14-candidate nested CV, selection rule, refit, TEST) is repeated unchanged."""
import pathlib, pandas as pd
R=pathlib.Path(__file__).resolve().parents[2]; V6=R/'TFM_GITHUB_REPO/06_database_corrections_v6/data'; D=R/'TFM_FINAL_REVISION/corrected_chain/v5/data'
for role in ('train','test'):
    for e in ('yield','dry_biomass'):
        x=pd.read_parquet(V6/f'{role}_{e}_V6.parquet'); x=x[x.in_default_v6==1].copy(); x['in_default']=1
        if e=='dry_biomass': print(role,'last tp',x.is_last_timepoint.mean(),'box',x.is_boxplot.mean()); x['is_last_timepoint']=1
        print(role,e,len(x),x.study_id.nunique(),x.dependency_cluster_id.nunique(), x.variance_from_author_sd.sum())
        x.to_parquet(D/f'{role}_{e}.parquet',index=False); x.drop(columns=[c for c in ['h3_text_all'] if c in x]).to_csv(D/f'{role}_{e}.csv',index=False)
