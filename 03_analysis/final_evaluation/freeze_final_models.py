"""Freeze of the FINAL models before the corrected TEST is built or read.

Final models = the configurations that the fixed TRAIN cross-validation criteria retain on the final TRAIN database
(no final-stage experiment met the stable-advantage criteria, so the stopping rule keeps the references):
  fruit yield : Ridge on the REF_B4S descriptor set (design descriptors with the Bio4safe biostimulant type), inverse-variance
                random-effects weights (1/(v + tau2_MR0)); alpha chosen by inner grouped CV on the full TRAIN; 95 % interval
                half-width = 0.95 quantile of the inner out-of-fold absolute residuals (same procedure as the primary freeze).
  dry biomass : TRAIN mean (no model beat it); interval half-width = 0.95 quantile of |y - mean|.
Training rows = all final-TRAIN training rows of the cross-validation harness (evaluation rows + training-only rows).
No TEST file is read here.  Writes <out>/FREEZE_final_models.json, final_models.json (plain arrays, see final_model_io.py), train_rows_<ep>.parquet, FREEZE.sha256
Usage: python freeze_final_models.py <out_dir> <harness_dir>   (harness_dir = folder holding v10_lib.py)
"""
import sys, json, hashlib, datetime, pathlib, subprocess
import numpy as np, pandas as pd, joblib

OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
HARN = pathlib.Path(sys.argv[2])
SEED_FINAL = 11
CV_REF = {'yield': {'config': 'REF_B4S | ivw', 'RMSE_CV': 0.446813}, 'biomass': {'config': 'MEAN', 'RMSE_CV': 0.364229}}


def fit_one(EP):
    sys.path.insert(0, str(HARN))
    import v10_lib as L
    M, BASE, EVAL, _ = L.load(EP)
    cv = M.cv
    tr = BASE.reset_index(drop=True)
    tr.to_parquet(OUT / f'train_rows_{EP}.parquet', index=False)
    spec = dict(n_train_rows=len(tr), n_train_studies=int(tr.study_id.nunique()), n_eval_rows_cv=len(EVAL),
                cv_reference=CV_REF[EP], target='lnRR (effect)', seed=SEED_FINAL)
    c = float(tr.target.mean()); hw = float(np.quantile(np.abs(tr.target - c), 0.95))
    spec['baseline_mean'] = c; spec['baseline_half_width'] = hw
    obj = dict(baseline=(c, hw))
    if EP == 'yield':
        _, _, _, m0, _ = cv.fit_mr(tr, tr.iloc[:1], 'MR0', EP); tau2 = float(m0.sigma2.sum())
        M.r5.V3Featurizer.TE, M.r5.V3Featurizer.TFIDF = [], False
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import final_model_io as IO
        ytr = tr.target.values; wtr = cv.weights(tr, 'ivw_re', tau2)
        splits = cv.inner_splits(cv.inner_groups(tr, M.H.SCHEME), seed=SEED_FINAL)
        fits = {}
        # 'ridge' = final model (REF_B4S). 'ridge_primary_spec' = specification of the primary freeze (Ridge, REF descriptors,
        # ivw_re, inner-CV alpha) refitted on the final TRAIN: used ONLY to separate the TRAIN changes from the model change.
        for key, fs in (('ridge', 'REF_B4S'), ('ridge_primary_spec', 'REF_V6')):
            cat, num = M.FS[fs]
            cat = [x for x in dict.fromkeys(cat) if x in tr.columns]; num = [x for x in dict.fromkeys(num) if x in tr.columns and x not in cat]
            best, best_sc, best_res = None, np.inf, None
            for hp in cv.GRIDS['RIDGE']:
                res = np.full(len(tr), np.nan)
                for itr, iva in splits:
                    fz = cv.Featurizer(cat, num).fit(tr.iloc[itr]); m, kind = cv.make_model('RIDGE', hp, SEED_FINAL)
                    Xa, _ = fz.transform(tr.iloc[itr], kind); Xb, _ = fz.transform(tr.iloc[iva], kind)
                    m.fit(Xa, ytr[itr], sample_weight=wtr[itr]); res[iva] = ytr[iva] - m.predict(Xb)
                sc = np.average(res ** 2, weights=wtr)
                if sc < best_sc:
                    best, best_sc, best_res = hp, sc, res
            fz = cv.Featurizer(cat, num).fit(tr); m, kind = cv.make_model('RIDGE', best, SEED_FINAL)
            Xa, cols = fz.transform(tr, kind); m.fit(Xa, ytr, sample_weight=wtr)
            half = float(np.quantile(np.abs(best_res), 0.95))
            E = IO.export(fz, m, cols)
            assert np.allclose(IO.predict(tr, E), m.predict(Xa)), 'standalone prediction differs'
            obj[key] = E; obj[key + '_half'] = half
            fits[key] = dict(feature_set=fs, categorical=cat, numeric=num, weights='ivw_re', hyperparameters=best, inner_wmse=float(best_sc),
                             interval_half_width_95=half, n_model_columns=len(cols),
                             coef_sha256=hashlib.sha256(np.round(m.coef_, 10).tobytes()).hexdigest())
        obj.update(model='RIDGE_REF_B4S_ivw', half=obj['ridge_half'], tau2=tau2)
        spec.update(selected='RIDGE_REF_B4S_ivw', tau2_MR0=tau2, **fits['ridge'])
        spec['attribution_model'] = dict(name='ridge_primary_spec', purpose='primary-freeze specification refitted on the final TRAIN; '
                                         'separates the effect of the TRAIN changes from the model change', **fits['ridge_primary_spec'])
    else:
        obj.update(model='BASELINE_mean')
        spec.update(selected='BASELINE_mean')
    return spec, obj


if __name__ == '__main__':
    EP = sys.argv[3] if len(sys.argv) > 3 else None
    if EP:                                  # worker: one endpoint per process (the harness caches the endpoint)
        spec, obj = fit_one(EP)
        json.dump(obj, open(OUT / f'_final_{EP}.model.json', 'w'))
        json.dump(spec, open(OUT / f'_final_{EP}.json', 'w'), indent=1, default=str)
        sys.exit(0)
    for ep in ('yield', 'biomass'):
        subprocess.run([sys.executable, __file__, str(OUT), str(HARN), ep], check=True)
    spec = {ep: json.load(open(OUT / f'_final_{ep}.json')) for ep in ('yield', 'biomass')}
    obj = {ep: json.load(open(OUT / f'_final_{ep}.model.json')) for ep in ('yield', 'biomass')}
    json.dump(obj, open(OUT / 'final_models.json', 'w'))
    for ep in ('yield', 'biomass'):
        (OUT / f'_final_{ep}.model.json').unlink(); (OUT / f'_final_{ep}.json').unlink()
    rules = dict(label='POST_HOC_EVALUATION (TEST already used for the primary evaluation; this is not a new blind validation)',
                 test_rows='same selection rules as the primary TEST evaluation (default contrasts; no box-plot centres; biomass: last time point)',
                 no_tuning_on_test='models, hyper-parameters, encoders, weights and intervals are fixed in this file before the corrected TEST exists',
                 metrics='RMSE, MAE, R2, bias, 95 % interval coverage and width; cluster bootstrap (B = 2000) CIs of differences vs the TRAIN mean',
                 criteria={'H1_point': 'RMSE_TEST < RMSE_TEST(TRAIN mean) with 95 % CI of the difference < 0',
                           'H2_transfer': 'RMSE_TEST <= 1.25 x RMSE_CV', 'H3_intervals': '95 % interval coverage >= 0.90'})
    F = dict(created_utc=datetime.datetime.utcnow().isoformat() + 'Z', purpose='final models for the post-hoc evaluation on the original and corrected TEST',
             selection='fixed TRAIN-CV stable-advantage criteria (protocol of the final modelling stage, hashed before its runs); stopping rule applied',
             endpoints=spec, evaluation_rules=rules,
             train_rows_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('train_rows_*.parquet'))})
    json.dump(F, open(OUT / 'FREEZE_final_models.json', 'w'), indent=2, default=str)
    (OUT / 'FREEZE.sha256').write_text(''.join(f'{hashlib.sha256((OUT / f).read_bytes()).hexdigest()}  {f}\n'
                                               for f in ['FREEZE_final_models.json', 'final_models.json', 'train_rows_yield.parquet', 'train_rows_biomass.parquet']))
    print(json.dumps({ep: {k: v for k, v in s.items() if k not in ('categorical', 'numeric')} for ep, s in spec.items()}, indent=1, default=str))
