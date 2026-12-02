#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Analise estatistica (Exp. I ou II).

Uso:
  python analise_estatistica.py [csv] [rotulo]
  ex.: python analise_estatistica.py artigo/exp1_amostras.csv Exp1
       python analise_estatistica.py artigo/exp2_amostras.csv Exp2

Metodo:
  - Fator unico (tecnologia, 3 niveis).
  - Shapiro-Wilk, Levene e ANOVA usam a media de cada sub-janela de 1 min.
  - Kruskal-Wallis ranqueia as mensagens (celula de jitter em branco sai).
    O H impresso e esse teste, nao o teste das medias.
  - ANOVA e Tukey so valem quando Shapiro e Levene, nas medias, nao rejeitam.
  - O descritivo imprime PDR por lacuna de sequencia e as medianas de jitter e RSSI.
"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from statsmodels.stats.multicomp import pairwise_tukeyhsd

AQUI = os.path.dirname(os.path.abspath(__file__))
CSV = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "artigo", "exp1_amostras.csv")
LABEL = sys.argv[2] if len(sys.argv) > 2 else "Exp1"
if not os.path.isabs(CSV):
    CSV = os.path.join(AQUI, CSV)
SUBJANELA_S = 60.0   # 1 min -> ~10 replicas por tecnologia

cols = ["protocolo", "t_rel", "seq", "jitter", "lat", "rssi"]
df = None
for enc in ("utf-8-sig", "utf-16", "latin-1"):
    try:
        df = pd.read_csv(CSV, names=cols, header=None, encoding=enc, sep=",")
        if df["protocolo"].astype(str).str.contains("wifi|lorawan|6lowpan").any():
            break
    except (UnicodeError, UnicodeDecodeError):
        continue
df = df.dropna(subset=["protocolo"])
df["protocolo"] = df["protocolo"].astype(str).str.strip()
for c in ("t_rel", "jitter", "lat", "rssi"):
    df[c] = pd.to_numeric(df[c], errors="coerce")
df["bin"] = (df["t_rel"] // SUBJANELA_S).astype(int)

ORDEM = ["wifi", "lorawan", "6lowpan"]
ROTULO = {"wifi": "WiFi", "lorawan": "LoRaWAN", "6lowpan": "6LoWPAN"}


def replicas(metric):
    """Media por sub-janela de 1 min, por tecnologia -> replicas (DataFrame)."""
    g = (df.dropna(subset=[metric])
           .groupby(["protocolo", "bin"])[metric].mean()
           .reset_index())
    return g


def anova_1fator(g, metric):
    grupos = [g.loc[g.protocolo == p, metric].values for p in ORDEM]
    k = len(grupos)
    N = sum(len(x) for x in grupos)
    grand = np.concatenate(grupos).mean()
    ss_between = sum(len(x) * (x.mean() - grand) ** 2 for x in grupos)
    ss_within = sum(((x - x.mean()) ** 2).sum() for x in grupos)
    ss_total = ss_between + ss_within
    df_b, df_w = k - 1, N - k
    F = (ss_between / df_b) / (ss_within / df_w)
    p = stats.f.sf(F, df_b, df_w)
    eta2 = ss_between / ss_total
    # pressupostos
    W_sh, p_sh = stats.shapiro(np.concatenate(
        [x - x.mean() for x in grupos]))        # normalidade dos residuos
    W_lv, p_lv = stats.levene(*grupos, center="median")
    print(f"\n==== {metric.upper()} (replicas de 1 min, r por nivel: "
          f"{[len(x) for x in grupos]}) ====")
    print("Pressupostos: Shapiro W=%.3f p=%.4f | Levene W=%.3f p=%.4f"
          % (W_sh, p_sh, W_lv, p_lv))
    print("ANOVA 1 fator (tecnologia):")
    print("  Fonte       var.%%     F         p-valor")
    print("  Tecnologia  %6.2f  %9.2f  %s" % (eta2 * 100, F, fmt_p(p)))
    print("  Erro        %6.2f" % ((1 - eta2) * 100))
    # Tukey
    vals = np.concatenate(grupos)
    labs = np.concatenate([[ROTULO[p]] * len(g.loc[g.protocolo == p, metric])
                           for p in ORDEM])
    tk = pairwise_tukeyhsd(vals, labs, alpha=0.05)
    print("Tukey HSD (pos-ANOVA):")
    print("  " + str(tk).replace("\n", "\n  "))
    # medias + IC95%
    print("Medias +/- IC95%:")
    for p in ORDEM:
        x = g.loc[g.protocolo == p, metric].values
        m = x.mean(); se = x.std(ddof=1) / np.sqrt(len(x))
        ic = stats.t.ppf(0.975, len(x) - 1) * se
        print("  %-8s %.3f +/- %.3f" % (ROTULO[p], m, ic))
    return dict(metric=metric, F=F, p=p, eta2=eta2, p_sh=p_sh, p_lv=p_lv)


def kruskal_dunn(metric):
    grupos = [df.loc[df.protocolo == p, metric].dropna().values for p in ORDEM]
    H, p = stats.kruskal(*grupos)
    # epsilon^2 (tamanho de efeito do KW)
    n = sum(len(x) for x in grupos)
    eps2 = (H - len(grupos) + 1) / (n - len(grupos))
    print("\n---- %s: Kruskal-Wallis (por mensagem, robustez) ----" % metric.upper())
    print("  H=%.2f  p=%s  epsilon^2=%.3f  (n por nivel: %s)"
          % (H, fmt_p(p), eps2, [len(x) for x in grupos]))


def fmt_p(p):
    return "<0.001" if p < 1e-3 else "%.4f" % p


def figura_ic(metric):
    """Barras de media por tecnologia com IC 95% (estilo Fig. 2/3 do artigo)."""
    g = replicas(metric)
    nomes, medias, ics = [], [], []
    for p in ORDEM:
        x = g.loc[g.protocolo == p, metric].values
        m = x.mean(); se = x.std(ddof=1) / np.sqrt(len(x))
        nomes.append(ROTULO[p]); medias.append(m)
        ics.append(stats.t.ppf(0.975, len(x) - 1) * se)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.bar(range(len(nomes)), medias, yerr=ics, capsize=8, width=0.55,
           color=["#4C78A8", "#F58518", "#2E7D32"])
    unidade = {"rssi": "RSSI médio (dBm)", "jitter": "Jitter médio (ms)",
               "lat": "Latência média (ms)"}.get(metric, metric)
    ax.set_xticks(range(len(nomes))); ax.set_xticklabels(nomes)
    ax.set_ylabel(unidade); ax.set_title(f"{unidade} — média e IC 95% ({LABEL})")
    ax.grid(True, axis="y", alpha=0.3); fig.tight_layout()
    out = os.path.join(AQUI, "saida_cmp", f"ic_{metric}_{LABEL}.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig.savefig(out, dpi=140); plt.close(fig)
    print("  figura salva:", out)


def descritivo():
    """PDR por lacuna de sequencia e medianas. A tabela do artigo sai daqui."""
    print("\nDescritivo (PDR = sequencias distintas / (ultima - primeira + 1)):")
    for p in ORDEM:
        g = df.loc[df.protocolo == p]
        seq = g["seq"].dropna().round().astype(np.int64)
        s = np.sort(seq.unique())
        span = int(s[-1] - s[0] + 1)
        pdr = len(s) / span
        jit = g["jitter"].dropna()
        rss = g["rssi"].dropna()
        print("  %-8s n=%4d  seq %d..%d  PDR=%.3f  jitter_med=%.2f (n=%d)  rssi_med=%.0f"
              % (ROTULO[p], len(g), s[0], s[-1], pdr, float(np.median(jit)), len(jit), float(np.median(rss))))


if __name__ == "__main__":
    print("Amostras por tecnologia (mensagens):")
    print(df.groupby("protocolo").size().reindex(ORDEM).to_string())
    descritivo()
    for metric in ("jitter", "rssi"):
        anova_1fator(replicas(metric), metric)
        kruskal_dunn(metric)
        figura_ic(metric)
