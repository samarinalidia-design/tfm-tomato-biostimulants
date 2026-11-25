cd "/c/Users/lenovo/Desktop/master's/TFM_FINAL_REVISION/scripts"
python -W ignore r05_chl_parity.py sens chlorophyll > ../results/log_sens_cc.txt 2>&1
python r03c_nested_selection_chl.py chlorophyll > ../results/log_r03_cc.txt 2>&1
