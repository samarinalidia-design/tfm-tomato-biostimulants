cd "/c/Users/lenovo/Desktop/master's/TFM_FINAL_REVISION"
until [ -f corrected_chain/v5/results/v5_cv_yield_33.csv ]; do sleep 10; done
cd corrected_chain/v5/scripts && python v5_02_cv_select.py biomass > ../results/log_b.txt 2>&1
python v5_03_freeze_fit.py > ../results/log_f.txt 2>&1 && python v5_04_test.py > ../results/log_t.txt 2>&1
