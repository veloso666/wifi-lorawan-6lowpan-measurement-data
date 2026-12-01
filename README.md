# IoT health traces

Message traces and the statistical script for the measurement of Wi-Fi, LoRaWAN and 6LoWPAN on one medical telemetry workload. The payloads come from the instrumented testbed. There is no patient data.

## Files

- `artigo/exp1_amostras.csv` — Experiment I, local private cloud, first 10 minutes.
- `artigo/exp2_amostras.csv` — Experiment II, broker stopped and restarted, 10-minute fault window.
- `analise_estatistica.py` — Shapiro–Wilk, Levene, one-way ANOVA and Kruskal–Wallis on the 1-minute means inside each window.

Both CSV files have no header. Columns, in order: `protocolo`, `t_rel` (seconds from the start of the window), `seq`, `jitter` (ms), `lat` (ms), `rssi` (dBm).

## Run

```
python analise_estatistica.py artigo/exp1_amostras.csv Exp1
python analise_estatistica.py artigo/exp2_amostras.csv Exp2
```

Requires Python 3 with numpy, pandas, scipy, statsmodels and matplotlib.
