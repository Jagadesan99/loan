# How much does repayment history add?

Study the change in risk ranking when a duration-and-amount baseline gains nine account, credit history and contract fields. The comparison measures the group of fields together. It cannot isolate a causal effect of credit history.

## Run

From this directory with Python 3.12 in a separate virtual environment, run

~~~sh
python -m pip install -r requirements.txt
python fetch.py
python -m unittest -v
python validation.py
~~~

[South German Credit](https://doi.org/10.24432/C5X89F), UCI Machine Learning Repository (2019), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [pinned mirror](https://github.com/bbalint642/South_German_Credit_Dataset/blob/4e317b401969621716ba483285ef3c862a1ea968/SouthGermanCredit.asc) has English column names. Use the corrected data and its codebook. Source 0 means a bad outcome and becomes positive in the analysis. The 1,000 historical contracts include 300 bad outcomes by sampling design. The amount is transformed. This exercise cannot establish a current default rate, calibrated one-year PD or monetary loss.

## Findings

Both logistic regressions share five stratified folds. Standardization and encoding are fitted separately inside each training fold. Every row gets a prediction from a model that did not train on it. Age, personal status and foreign worker codes are excluded. This does not establish fairness.

| Out-of-fold metric | Amount and term | Extended |
|---|---:|---:|
| ROC AUC | 0.6203 | 0.7750 |
| KS | 0.1910 | 0.4229 |
| Brier score | 0.2012 | 0.1677 |

The highest risk fifth contains 130 of 300 bad outcomes. The lowest contains 13. The gap in ROC AUC is 0.1547. A paired, class-stratified bootstrap gives a 95% percentile interval of 0.1145 to 0.1946 using 2,000 draws. It holds predictions fixed and misses model refit variation. Without dates there is no out-of-time test.

## A useful failure mode

When the sample bad rate is 30% and the assumed population rate is 10%, an observation scored at 30% moves to 10% under pure prior shift. Multiply the old odds by the population-to-sample odds ratio. A monotone correction preserves ordering, so AUC stays fixed. The rate assumptions are scenarios. If borrower characteristics also change within outcome classes, this correction alone is inadequate.

[results.json](results.json) contains observed and predicted rates by quintile plus all four scenarios. A next test would use a dated, representative repayment sample and a fixed outcome horizon.
