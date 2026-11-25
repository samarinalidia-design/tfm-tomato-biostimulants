from fstyle import *
import json
C=FR/'corrected_chain/v5/results'
m0,m1=pd.read_csv(V5R/'meta/pooled_effects.csv'),pd.read_csv(C/'meta/pooled_effects.csv'); s0,s1=pd.read_csv(V5R/'v5_cv_summary.csv'),pd.read_csv(C/'v5_cv_summary.csv'); t0,t1=pd.read_csv(V5R/'test/v5_test_metrics_POST_HOC_TEST_REUSE.csv'),pd.read_csv(C/'test/v5_test_metrics_POST_HOC_TEST_REUSE.csv'); e0,e1=pd.read_csv(V5R/'v5_selected_models.csv'),pd.read_csv(C/'v5_selected_models.csv'); v0,v1=pd.read_csv(V5R/'test/v5_test_verdict_POST_HOC_TEST_REUSE.csv'),pd.read_csv(C/'test/v5_test_verdict_POST_HOC_TEST_REUSE.csv')
mn=lambda s: s.replace('-','−'); rows=[['Quantity','Yield, frozen','Yield, corrected','Biomass, frozen','Biomass, corrected']]
def add(l,f): rows.append([l]+[f(e,k) for e in('yield','biomass') for k in(0,1)])
M=lambda k,e,s:(m0,m1)[k][((m0,m1)[k].endpoint==e)&((m0,m1)[k].set==s)].iloc[0]
add('TRAIN contrasts / studies',lambda e,k:f"{int(M(k,e,'TRAIN_primary').k):,} / {int(M(k,e,'TRAIN_primary').studies)}"); add('TEST contrasts / studies',lambda e,k:f"{int(M(k,e,'TEST').k)} / {int(M(k,e,'TEST').studies)}")
for s,l in(('TRAIN_primary','Pooled effect TRAIN, % [95% CI]'),('TRAIN_SB_vs_S_only','  stressed only'),('TRAIN_author_SD_only','  author SD only'),('TEST','Pooled effect TEST, % [95% CI]')): add(l,lambda e,k:mn(f"{pct(M(k,e,s).mu):+.0f} [{pct(M(k,e,s).ci_lo):+.0f}, {pct(M(k,e,s).ci_hi):+.0f}]"))
add('95% prediction interval TRAIN, %',lambda e,k:mn(f"{pct(M(k,e,'TRAIN_primary').pi_lo):+.0f} to {pct(M(k,e,'TRAIN_primary').pi_hi):+.0f}")); add('τ; between / within variance',lambda e,k:(lambda r:f"{np.sqrt(r.tau2_study+r.tau2_within):.2f}; {r.tau2_study:.3f} / {r.tau2_within:.3f}")(M(k,e,'TRAIN_primary')))
S=lambda k,e,m:(s0,s1)[k][((s0,s1)[k].endpoint==e)&((s0,s1)[k].model==m)].iloc[0]; SE=lambda k,e,c:(lambda d:d[(d.endpoint==e)&(d.category==c)].selected.iloc[0])((e0,e1)[k])
add('CV RMSE of the mean',lambda e,k:f"{S(k,e,'BASELINE_mean').RMSE:.3f}"); add('Selected a-priori model',lambda e,k:MODEL[SE(k,e,'A')]); add('  CV RMSE (change vs mean, %); coverage',lambda e,k:mn((lambda r:f"{r.RMSE:.3f} ({r.d_vs_mean_pct:+.1f}); {r.coverage95:.3f}")(S(k,e,SE(k,e,'A')))))
add('Ridge, design: CV change vs mean, %',lambda e,k:mn(f"{S(k,e,'RIDGE_REF').d_vs_mean_pct:+.1f}"))
add('Selected conditional model',lambda e,k:MODEL[SE(k,e,'B')]); add('  CV RMSE (change vs mean, %)',lambda e,k:mn((lambda r:f"{r.RMSE:.3f} ({r.d_vs_mean_pct:+.1f})")(S(k,e,SE(k,e,'B')))))
T=lambda k,e,m:(t0,t1)[k][((t0,t1)[k].endpoint==e)&((t0,t1)[k].model==m)].iloc[0]
add('TEST RMSE of the mean',lambda e,k:f"{T(k,e,'BASELINE_mean').RMSE:.3f}"); add('TEST RMSE, selected a-priori; coverage',lambda e,k:f"{T(k,e,SE(k,e,'A')).RMSE:.3f}; {T(k,e,SE(k,e,'A')).coverage95:.3f}"); add('  difference to the mean [95% CI]',lambda e,k:(lambda r:'—' if SE(k,e,'A')=='BASELINE_mean' else mn(f"{r.dRMSE_vs_mean:+.3f} [{r.dRMSE_vs_mean_ci_lo:+.3f}, {r.dRMSE_vs_mean_ci_hi:+.3f}]"))(T(k,e,SE(k,e,'A')))); add('TEST RMSE, selected conditional; coverage',lambda e,k:f"{T(k,e,SE(k,e,'B')).RMSE:.3f}; {T(k,e,SE(k,e,'B')).coverage95:.3f}"); add('  difference to the mean [95% CI] ',lambda e,k:(lambda r:mn(f"{r.dRMSE_vs_mean:+.3f} [{r.dRMSE_vs_mean_ci_lo:+.3f}, {r.dRMSE_vs_mean_ci_hi:+.3f}]"))(T(k,e,SE(k,e,'B'))))
V=lambda k,e:(v0,v1)[k][(v0,v1)[k].endpoint==e].iloc[0]; add('Criteria H1 / H2 / H3',lambda e,k:' / '.join('met' if x else 'not met' for x in(V(k,e).H1_point_better_than_mean,V(k,e).H2_transfer,V(k,e).H3_coverage)))
(OUT/'table18.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
for r in rows: print(r)
