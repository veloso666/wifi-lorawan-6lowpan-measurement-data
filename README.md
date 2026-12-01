# Data: Wi-Fi, LoRaWAN and 6LoWPAN medical IoT measurement

The measurement data are in this repository. The files are `artigo/exp1_amostras.csv` (Experiment I), `artigo/exp2_amostras.csv` (Experiment II) and `analise_estatistica.py` (the hypothesis tests). They are the rows and the script behind the manuscript *Wi-Fi, LoRaWAN and 6LoWPAN for medical IoT monitoring: delivery in normal operation and under broker failures*.

The traces come from an instrumented testbed. There are no patients, no human subjects and no clinical records.

Read this page before opening the CSV files. Two details look like errors and are not: Experiment I is saved as UTF-16, and the Experiment II file is the cut used by the tests, which is smaller than the descriptive table in the manuscript.

## What was measured

One factor, three levels: the access technology. The levels are Wi-Fi, LoRaWAN and 6LoWPAN. The payload, the MQTT collector and the metric formulas stay the same.

The two experiments are separate. Do not pool the files, and do not compare RSSI from one file with RSSI from the other. In Experiment II the LoRaWAN and 6LoWPAN nodes were not in the same place as in Experiment I, so a change in signal strength between the files is a placement effect.

| File | Condition | What the collector was doing |
| --- | --- | --- |
| `artigo/exp1_amostras.csv` | Experiment I, normal operation | Eclipse Mosquitto and the time-series store on a host in the same network as the gateway. No wide-area delay. |
| `artigo/exp2_amostras.csv` | Experiment II, broker failure | The node publishes to Mosquitto on a Google Cloud virtual machine. An injector stops and starts that process with exponential sojourns, mean 120 s to failure and 30 s to repair. A bridge copies topics to a second cloud only while the first broker is up. The node does not change its destination. |

Each technology was observed for one 10-minute window. The nodes were configured for one message per second. The number of stored messages is a result. LoRaWAN Class A on this node cannot sustain one uplink per second, so 72 messages in Experiment I is the Class A schedule, not a loss.

## Architecture

The radios do not share a gateway. They meet only at the MQTT broker. The node sends the raw reading, the sequence number and the RSSI. Every derived metric in the CSV is computed on the server, with the same formula for the three technologies.

Wi-Fi is an ESP32. It joins the RAK7268 as an access point and publishes MQTT over TCP. LoRaWAN is an ESP32 with a Radioenge module, Class A, AU915 sub-band 2. The uplink arrives at the same RAK7268, which runs ChirpStack, and ChirpStack publishes MQTT. 6LoWPAN is an nRF52840 dongle. It speaks IEEE 802.15.4 to a separate nRF52840 kit running an OpenThread border router, and that border router publishes MQTT. 6LoWPAN does not pass through the RAK7268.

Experiment I stops at a host on the same network as the gateways. Mosquitto and PostgreSQL with TimescaleDB run in containers on that host. There is no public-cloud hop in this file.

```mermaid
flowchart LR
  wifi["ESP32 Wi-Fi"] --> rak["RAK7268: Wi-Fi AP and ChirpStack"]
  lora["ESP32 LoRaWAN Class A"] --> rak
  six["nRF52840 dongle"] --> otbr["OpenThread border router"]
  rak --> broker["Local Mosquitto"]
  otbr --> broker
  broker --> store["TimescaleDB"]
```

Experiment II uses the same radios and the same two entrances. The broker address changes. The nodes publish to Mosquitto on a virtual machine in Google Cloud, region southamerica-east1. An injector on that machine runs stop and start on the broker process. A bridge copies the topics to a replica in Amazon Web Services only while the Google Cloud broker is up. The node never retargets. The replica is a copy of the stream, not a failover of the radio. The rows in `exp2_amostras.csv` are what arrived during that stop and start.

```mermaid
flowchart LR
  wifi["ESP32 Wi-Fi"] --> rak["RAK7268"]
  lora["ESP32 LoRaWAN Class A"] --> rak
  six["nRF52840 dongle"] --> otbr["OpenThread border router"]
  rak --> gcp["Google Cloud Mosquitto"]
  otbr --> gcp
  injector["Injector: stop and start"] --> gcp
  gcp -->|"copy only while the broker is up"| aws["AWS MQTT replica"]
```

## What one row is

One row is one message that arrived at the collector. The files have no header line.

Columns, from left to right:

| Column | Unit | Meaning |
| --- | --- | --- |
| `protocolo` | text | `wifi`, `lorawan` or `6lowpan`. The labels are lowercase. |
| `t_rel` | seconds | Time since the first message of that technology in the window. It runs from 0 to about 600. |
| `seq` | integer | Sequence number sent by the node. A gap is a lost message. Packet delivery ratio in the manuscript is the share of sequence numbers present. It is not a column, and this script does not print it. |
| `jitter` | milliseconds | Variation of the inter-arrival time. Filled only when this message and the previous one have consecutive sequence numbers. A blank cell is intentional: a loss must not appear as a jitter spike. |
| `lat` | milliseconds | On-air time from a formula, not from a clock. Wi-Fi is 0.0464, LoRaWAN is 56.58, 6LoWPAN is 1.12. It does not vary inside a technology, so it is reported and not tested. Two stored cells break the constant and should be ignored as latency: one LoRaWAN row in Experiment I is 25.73, and one LoRaWAN row in Experiment II is 370.69. |
| `rssi` | dBm | Received signal strength taken from the radio. More negative is weaker. |

Example, first rows of Experiment II. The empty field between `56` and `1.12` is a blank jitter:

```
6lowpan,0.000,56,,1.12,-28.0
6lowpan,0.642,57,,1.12,-28.0
6lowpan,1.642,58,287.95,1.12,-28.0
```

The third row has a jitter because sequence 58 follows 57. The first two do not have a consecutive predecessor inside the file, so jitter is blank.

## How many rows, and which table they match

Experiment I is UTF-16 (a byte-order mark `FF FE`). An editor that assumes UTF-8 shows a space between every character. Excel and the script open it correctly. The script tries UTF-8, then UTF-16, then Latin-1.

| Technology | Experiment I rows | Experiment II rows |
| --- | --- | --- |
| Wi-Fi | 599 | 539 |
| LoRaWAN | 72 | 48 |
| 6LoWPAN | 401 | 333 |
| Blank jitter cells | 7 | 21 |

Experiment I matches the 10-minute descriptive table: 599, 72 and 401 messages, delivery ratio 1.

Experiment II in this file is the cut used by the rank tests: messages of the fault hour with a valid sequence number. That cut is 539, 48 and 333. The descriptive table of the same experiment reports 599, 50 and 418, because the injector window and the tested cut are not yet the same set of rows. The manuscript states this. A reviewer who subtracts the CSV from that table and gets a difference has found the note, not a missing file.

Blank jitter cells are dropped by any jitter test. RSSI has no blank cells. That is why a jitter test has a slightly smaller sample than the row count (Experiment II jitter: 529, 39 and 331).

## What the script tests

`analise_estatistica.py` tests jitter and RSSI only. It does not compute packet delivery ratio, it does not print the median jitter of the descriptive tables, and it does not test on-air latency.

For each of those two responses it prints two analyses.

1. One-way ANOVA on the 1-minute means. The 10-minute window is split into bins of 60 seconds. The mean of the messages inside a bin is one observation. Shapiro–Wilk is applied to the residuals and Levene's test, centred at the median, to the three groups, both at α = 0.05. The ANOVA is the result to read only when both tests retain the assumptions. The script still prints *F*, the percentage of variance due to technology, Tukey's test and the mean ± 95% confidence interval, so the reader can see what the mean-based test would have concluded when the assumptions fail. The confidence interval is *t* at 0.975 with *n* − 1 degrees of freedom, times the standard error.

2. Kruskal–Wallis on the messages, not on the 1-minute means. Each message with a non-blank value is one observation. The script prints *H*, the *p*-value, epsilon-squared and the sample size per technology. Epsilon-squared is (*H* − *k* + 1) / (*n* − *k*), with *k* = 3. This is the rank test reported in the manuscript when normality or equal variances fail. It is not eta-squared. Eta-squared is the ANOVA variance percentage printed in the first block.

The 1-minute bins are pieces of a single run. They are not independent repetitions of the experiment. The *p*-values describe the window in the file. A second independent window would be required before they can be read as replication.

The decision used in the manuscript, applied to both responses in both experiments:

- Report the ANOVA only if Shapiro–Wilk and Levene both pass. In these files that happens for RSSI in Experiment I only.
- Otherwise report Kruskal–Wallis. For jitter, the ANOVA does not find a difference and the rank test does, because the LoRaWAN mean is pulled by a heavy tail.

The script also writes one bar chart per response to `saida_cmp/`, with the 1-minute means and the 95% confidence interval. Those files are created on run. They are not stored in this repository.

## Run

Python 3, with numpy, pandas, scipy, statsmodels and matplotlib.

```
pip install "numpy>=1.21" "pandas>=1.3" "scipy>=1.7" "statsmodels>=0.13" "matplotlib>=3.4"
python analise_estatistica.py artigo/exp1_amostras.csv Exp1
python analise_estatistica.py artigo/exp2_amostras.csv Exp2
```

Run the commands from the repository root. A relative path is resolved from the script's own directory.

The first lines of each run are the message counts. They should be 599 / 72 / 401 for Experiment I and 539 / 48 / 333 for Experiment II. The ANOVA block then prints about ten observations per technology, one per minute that contained data. The Kruskal–Wallis block prints the message counts, with blank jitter cells removed.
