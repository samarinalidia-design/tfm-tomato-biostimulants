"""Harness-independent representation of a fitted featuriser + Ridge model (plain arrays / lists), and prediction.
Reproduces exactly the transform of the cross-validation engine for kind='scaled':
numeric columns -> winsorise to the training 1st/99th percentiles -> fill training median -> z-score with training mean/sd,
plus missing indicators for columns that had missing values in training; categorical columns -> one-hot of the levels seen in
>= MIN_STUDIES_LEVEL training studies; then the columns that were constant or exact duplicates in training are dropped.
"""
import numpy as np, pandas as pd


def export(fz, m, cols):
    return dict(num_keep=list(fz.num_keep), lo=fz.lo[fz.num_keep].tolist(), hi=fz.hi[fz.num_keep].tolist(), med=fz.med[fz.num_keep].tolist(),
                mu=fz.mu[fz.num_keep].tolist(), sd=fz.sd[fz.num_keep].tolist(), miss_cols=list(fz.miss_cols),
                cat=list(fz.cat), levels={c: list(v) for c, v in fz.levels.items()}, columns=list(cols),
                keep=[int(i) for i in getattr(fz, 'keep', [])] or None,
                coef=np.asarray(m.coef_, float).tolist(), intercept=float(m.intercept_))


def design(df, E):
    nd = df.reindex(columns=E['num_keep']).apply(pd.to_numeric, errors='coerce')
    nd = nd.clip(pd.Series(E['lo'], index=E['num_keep']), pd.Series(E['hi'], index=E['num_keep']), axis=1)
    z = (nd.fillna(pd.Series(E['med'], index=E['num_keep'])) - pd.Series(E['mu'], index=E['num_keep'])) / pd.Series(E['sd'], index=E['num_keep'])
    parts = [z, nd[E['miss_cols']].isna().astype(float).add_suffix('__missing')]
    for c in E['cat']:
        s = df[c].astype(str) if c in df else pd.Series('nan', index=df.index)
        for lv in E['levels'][c]:
            parts.append(pd.Series((s == lv).astype(float), index=df.index, name=f'{c}=={lv}'))
    X = pd.concat(parts, axis=1)
    if E.get('keep') is not None:                      # constant / duplicate columns dropped at fit time
        X = X.iloc[:, E['keep']]
    assert list(X.columns) == E['columns'], 'column mismatch'
    return X.values.astype(float)


def predict(df, E):
    return design(df, E) @ np.asarray(E['coef']) + E['intercept']
