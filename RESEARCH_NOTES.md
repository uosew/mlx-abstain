# Research provenance

Read-only review of Living Brain experiments. All code here is independently written. No upstream data, code, thresholds or calibration constants are shipped.

* V21 and V21.1 reported 996/1080 complete laws and 718 retained after conservative filtering respectively. V21 real data failed to beat persistence across four trials. Report acceptance alongside precision.
* V21.2 reported 966/1013 correct accepted laws. V21.3 reported 1048 correct and 13 erroneous acceptances after a problem-specific refit. Its coverage.csv showed 138/144 eligible verification cases covered simultaneously in correlated noise versus 1/144 originally. Eligibility limits generalization. Adapt the maximum of local SE and trajectory jackknife. The original interpolation reference of −2/3 is unsuitable for fitted residuals here.
* V21.2–4 FHN reports rejected ODE transfer. Adaptive EIV recovered the second support in 114/150 versus 127/150 for OLS. Do not transfer EIV shrinkage.
* CDE structural V3 reduced errors from four to zero while exact discoveries fell from 15/16 to 10/16 and generator QC failed. In active V4 both methods recovered 16/16 given the same observation. Pair all forecasts and hold inputs fixed in ablations.
* NullBench hardening (Dec 11) reported mean relative RMSE improvement of 3.77% over matched origins but worst-block coverage below 67% under stress. Its contiguous resampling and subsequent separation of fit, calibration and emission motivate block estimators, frozen splits and future perturbation checks. This MVP assumes dense windows. Missing samples cause abstention.

Sources are the respective local REPORT, RAPPORTO_FINALE, HARDENING_REPORT and coverage files. Historical numbers are contextual only.
