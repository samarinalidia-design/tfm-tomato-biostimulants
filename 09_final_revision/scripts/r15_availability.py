"""r15: independent yield studies (frozen TRAIN table) with a usable value of descriptors that could describe exposure and timing better."""
from r13_lib import *
import sys; sys.path.insert(0, str(FR / 'scripts')); import fstyle
t = fstyle.train('yield'); t['sc'] = t.contrast_type == 'SB_vs_S'
BAD = {'nan', 'none', '', 'unspecified', 'unknown', 'not_reported', 'not_applicable', '[]', 'other', 'unknown_type'}


def ok(c, rows=None):
    s = t[c]; m = s.notna() & ~s.astype(str).str.strip().str.lower().isin(BAD)
    return m if rows is None else m & rows


SAL, DRO, STR, ALL = t.h_stress_class.eq('SALINITY'), t.h_stress_class.eq('DROUGHT'), t.sc, pd.Series(True, index=t.index)
REF = set(V.fsets('yield')['REF'][0]) | set(V.fsets('yield')['REF'][1])
SPEC = [('Timing of stress', 'Onset stage, coded phase', STR, ['h2_stress_onset_phase'], 'free text in design set'),
        ('Timing of stress', 'Duration in days, number', STR, ['h3_dummy_duration'], 'yes, sparse'),
        ('Physical stress', 'Salinity: NaCl concentration (mM)', SAL, ['h_nacl_equiv_mm'], 'yes'),
        ('Physical stress', 'Salinity: EC of irrigation water', SAL, ['f_ec_irrigation_ds_m'], 'yes, sparse'),
        ('Physical stress', 'Salinity: kind of measure (NaCl or EC)', SAL, ['h2_salinity_measure_type'], 'no'),
        ('Physical stress', 'Drought: supply as % FC or % ETc', DRO, ['h2_drought_supply_type'], 'no'),
        ('Product application', 'Dose, number with unit class', ALL, ['h_log10_dose'], 'yes'),
        ('Product application', 'Number of applications', ALL, ['h3_n_applications'], 'partly'),
        ('Product application', 'Phase of application', ALL, ['h2_application_phase'], 'free text in design set'),
        ('Product application', 'Application relative to stress onset (phases)', STR, ['h3_phase_app_minus_stress'], 'no'),
        ('Product application', 'Days between application and stress', STR, ['f_days_application_before_stress'], 'yes, sparse'),
        ('Yield definition', 'Scope (total or marketable)', ALL, ['h2_yield_scope'], 'yes'),
        ('Yield definition', 'Harvest window', ALL, ['h2_harvest_window'], 'yes'),
        ('Initial conditions', 'Soil electrical conductivity', ALL, ['h2_soil_ec_dsm'], 'yes, sparse'),
        ('Initial conditions', 'Soil pH', ALL, ['f_soil_ph'], 'yes, sparse'),
        ('Initial conditions', 'Nitrogen supply (kg ha⁻¹)', ALL, ['h3_fert_n_kg_ha'], 'no'),
        ('Initial conditions', 'Day temperature', ALL, ['f_temperature_day_c'], 'yes, sparse'),
        ('Initial conditions', 'Relative humidity', ALL, ['f_relative_humidity'], 'yes, sparse'),
        ('Outcome of the stress', 'Unstressed control (D = ln(S/C) computable)', STR, ['mod_lnrr_stress_SvsC'], 'conditional only')]
t['h3_dummy_duration'] = t.h2_stress_duration_days.where((t.h2_stress_duration_days > 0))
rows = []
for b, l, r, cols, inref in SPEC:
    m = pd.concat([ok(c, r) for c in cols], axis=1).any(axis=1); n = t[r].study_id.nunique(); k = t[m].study_id.nunique()
    rows.append(dict(block=b, descriptor=l, applicable=n, reported=k, share=100 * k / n, contrasts=int(m.sum()), in_design_set=inref))
D = pd.DataFrame(rows); D.to_csv(OUT / 'r15_availability.csv', index=False); pd.set_option('display.width', 200); print(D.round(0).to_string())
