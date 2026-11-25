# Protocol of the additional analyses r13-r16 (written before any of them was run, 25 November 2026)
Status: exploratory, after the model freeze, TRAIN only except where TEST is named; nothing here changes a frozen model or a verdict.
Known before writing: the main results; for corrected tables and other folds, Ridge and RF with three weightings had already been compared
(c09_cv_summary_yield: Ridge -5.1 / -4.6 / -3.8 %, RF -1.4 / - / -0.2 % over contrasts for inverse variance / none / equal study weight). This is therefore not a blind hypothesis.

r13 Training weights (yield; corrected tables = primary, frozen tables = check). Same outer folds and seeds (11, 22, 33; 5 folds by dependency cluster), same design descriptors,
same grids and inner folds (3, by cluster) for all. Models Ridge and RF x weights {inverse variance with global imputation constants (as published), inverse variance with CV-bar and median n
estimated on the training part of each fold, equal weight per contrast, equal total weight per study}. Hyper-parameters, and in the selection procedure also model and weighting (and the two means), are chosen in the inner folds.
PRIMARY metric: RMSE with equal weight per study, change relative to the mean, 95% study bootstrap (4,000). SECONDARY: RMSE over contrasts. Both always reported. Procedure rule: lowest inner metric, simpler model within 1%.
A variant counts as an improvement only if the CI of the primary metric lies below 0; differences between weightings are described with the same bootstrap.
One extra variant: Ridge, equal study weight, plus timing block (application phase, stress-onset phase, their difference, stress duration).

r14 Decomposition (yield, biomass, chlorophyll; stored out-of-fold and TEST predictions). Squared error = study mean + difference between contrast types within the study + rest within type and study, equal study weight and contrast weight.
Baselines estimated on training data only: overall mean, means by contrast type (contrast-weighted and study-weighted), means by contrast type x stress class shrunk to the type mean. Errors within SB vs S and within B vs C, and by yield definition (tiers with >= 8 studies).
Key question for chlorophyll TEST: does RF beat the type means overall and inside SB vs S?

r15 Availability of descriptors (yield): independent studies with a usable value per block. A new block is modelled only if it is not already in the design set and at least half of the studies to which it applies report it.

r16 Two-stage prediction of stress damage (yield, corrected tables). Stage 1: D = ln(S/C) from descriptors without biostimulant information, nested; D-hat of training rows cross-fitted in inner folds. Stage 2: Ridge (equal study weight) on design descriptors + D-hat, compared with the same Ridge without it on the same rows; observed D as reference only (not a-priori).
Reported: R2 and RMSE of D-hat with equal study weight, and the change of the yield RMSE (primary metric as r13).
