cd "/c/Users/lenovo/Desktop/master's/TFM_FINAL_REVISION/scripts"
python -W ignore r05_chl_parity.py imp chl_index > ../results/log_imp_ci.txt 2>&1
python -W ignore r05_chl_parity.py imp chlorophyll > ../results/log_imp_cc.txt 2>&1
python -W ignore r05_chl_parity.py sens chl_index > ../results/log_sens_ci.txt 2>&1
python -W ignore r05_chl_parity.py sens chlorophyll > ../results/log_sens_cc.txt 2>&1
python r03c_nested_selection_chl.py chl_index > ../results/log_r03_ci.txt 2>&1
python r03c_nested_selection_chl.py chlorophyll > ../results/log_r03_cc.txt 2>&1
python r03c_nested_selection_chl.py chl_index authorgroup > ../results/log_r03_cia.txt 2>&1
python r03_nested_selection.py yield > ../results/log_r03_y.txt 2>&1
python r03_nested_selection.py biomass > ../results/log_r03_b.txt 2>&1
