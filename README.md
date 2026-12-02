# Data: Wi-Fi, LoRaWAN and 6LoWPAN medical IoT measurement

The measurement data are in this repository. The files are `artigo/exp1_amostras.csv` (Experiment I), `artigo/exp2_amostras.csv` (Experiment II) and `analise_estatistica.py` (the hypothesis tests). They are the rows and the script behind the manuscript *Wi-Fi, LoRaWAN and 6LoWPAN for medical IoT monitoring: delivery in normal operation and under broker failures*.

The traces come from an instrumented testbed. There are no patients, no human subjects and no clinical records.

Read this page before opening the CSV files. One detail looks like an error and is not: Experiment I is saved as UTF-16. Both CSV files are the rows of the descriptive tables, and the script prints the delivery ratio and the medians from those rows.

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
| `seq` | integer | Sequence number sent by the node. A gap is a lost message. Packet delivery ratio is the number of distinct sequence numbers divided by the span from the first sequence in the file to the last. It is not a stored column. The script prints it. |
| `jitter` | milliseconds | Absolute difference of two successive inter-arrival times. An inter-arrival is kept only when the sequence number is one greater than the previous message, so the first two messages of a consecutive run are blank even when the second continues the first. A loss must not appear as a jitter spike. In Experiment II the 6LoWPAN rows at sequences 471, 472, 625 and 626 keep a jitter value across a jump in this file. The jump is 127.991 s and 141.992 s. The stored milliseconds are not that interval. Recomputing the difference from `t_rel` does not reproduce every filled cell. The script prints the 6LoWPAN median of Experiment I as 102.81. |
| `lat` | milliseconds | On-air time from a formula, not from a clock. The manuscript tables report 0.0464 (Wi-Fi), 56.58 (LoRaWAN) and 1.12 (6LoWPAN). Two stored cells depart from the LoRaWAN constant and are left out of those tables: the first row of Experiment I is 25.73, and the first row of Experiment II is 370.69. With that cell included, the mean of the 48 Experiment II LoRaWAN cells is 63.12. The tests omit this column. |
| `rssi` | dBm | Received signal strength taken from the radio. More negative is weaker. |

Example, first rows of Experiment II. The empty field between `56` and `1.12` is a blank jitter:

```
6lowpan,0.000,56,,1.12,-28.0
6lowpan,0.642,57,,1.12,-28.0
6lowpan,1.642,58,287.95,1.12,-28.0
```

The third row has a jitter because sequences 56, 57 and 58 supply two intervals. Sequence 57 follows 56 and is still blank, because one interval is not a difference.

## How many rows, and which table they match

Experiment I is UTF-16 (a byte-order mark `FF FE`). An editor that assumes UTF-8 shows a space between every character. Excel and the script open it correctly. The script tries UTF-8, then UTF-16, then Latin-1.

| Technology | Experiment I rows | Experiment II rows |
| --- | --- | --- |
| Wi-Fi | 599 | 539 |
| LoRaWAN | 72 | 48 |
| 6LoWPAN | 401 | 333 |
| Blank jitter cells | 7 | 21 |

Experiment I matches its 10-minute descriptive table: 599, 72 and 401 messages, delivery ratio 1.000. On 6LoWPAN the 401 rows hold sequences 0 to 399, and sequence 3 is stored twice, at t = 0 and at t = 204.109 s. The next message after t = 0 is sequence 0 at t = 201.175 s. Sequences 1 and 2 follow it. The first minute has one message, the next two have none, the fourth has 39, and the last six have 60 or 61. The delivery ratio stays at 1.000 because that sequence span has no gap. Experiment I has seven blank jitter cells. Three are on 6LoWPAN: sequence 3 at t = 0, sequence 0 at t = 201.175 s and sequence 1 at t = 202.011 s. The other four are sequences 1 and 2 of Wi-Fi and of LoRaWAN. The 201.175 s silence stays out of the median. The script prints 10, 10 and 7 one-minute means for jitter and 10, 10 and 8 for RSSI.

Experiment II is the same 10-minute extract in the descriptive table and in the rank tests: 539, 48 and 333 messages. The delivery ratios the script prints are 0.985, 0.667 and 0.554. The 6LoWPAN sequences in that file start at 56, so numbers 1 to 55 are outside the extract.

Blank jitter cells are dropped by any jitter test. RSSI has no blank cells. That is why a jitter test has a slightly smaller sample than the row count (Experiment II jitter: 529, 39 and 331).

The three-message rule, applied to these rows in time order, marks blank exactly the cells that are blank, except four. Those four are 6LoWPAN sequences 471, 472, 625 and 626 in Experiment II. Sequence 343 at t = 286.627 s is followed by sequence 471 at t = 414.618 s. Sequences 344 to 470 are absent, and the gap is 127.991 s. The stored jitter is 206.90 ms on 471 and 106.61 ms on 472. Sequence 483 at t = 426.619 s is followed by sequence 625 at t = 568.611 s. Sequences 484 to 624 are absent, and the gap is 141.992 s. The stored jitter is 2.60 ms on 625 and 119.86 ms on 626. Those values are the stored jitter, not the gap the file skips. Blanking the pair after each of these two jumps leaves 327 jitter cells, not 331.

The rule decides the blank cell. It does not regenerate the filled cells from `t_rel`. On Wi-Fi the recomputed value is often about 1 ms from the stored number. That is not a bound: the largest difference is 6.17 ms in Experiment I, on sequence 484, and 11.99 ms in Experiment II, on sequence 49. On 6LoWPAN in Experiment I, sequence 25 at t = 226.473 s stores 259.82 ms and the timestamps give 2381 ms. On LoRaWAN in that experiment the largest difference is 632 ms, on sequence 3. For 6LoWPAN in Experiment I the median of the 398 stored cells is 102.815 ms. The script prints it with two decimal places, so the line it shows is 102.81. The manuscript table rounds the same median to 102.8. Recomputing from `t_rel` gives 104.5 ms.

## What the script tests

The first block of `analise_estatistica.py` prints the message counts, the packet delivery ratio and the median jitter and RSSI. It then tests jitter and RSSI. It does not test on-air latency.

For each of those two responses it prints two analyses.

1. One-way ANOVA on the 1-minute means. The 10-minute window is split into bins of 60 seconds. The mean of the messages inside a bin is one observation. Shapiro–Wilk is applied to the residuals and Levene's test, centred at the median, to the three groups, both at α = 0.05. The ANOVA is the result to read only when both tests retain the assumptions. The script still prints *F*, the percentage of variance due to technology, Tukey's test and the mean ± 95% confidence interval, so the reader can see what the mean-based test would have concluded when the assumptions fail. The confidence interval is *t* at 0.975 with *n* − 1 degrees of freedom, times the standard error.

2. Kruskal–Wallis on the messages, not on the 1-minute means. Each message with a non-blank value is one observation. The script prints *H*, the *p*-value, epsilon-squared and the sample size per technology. Epsilon-squared is (*H* − *k* + 1) / (*n* − *k*), with *k* = 3. This is the rank test reported in the manuscript when normality or equal variances fail. It is not eta-squared. Eta-squared is the ANOVA variance percentage printed in the first block.

The 1-minute bins are pieces of a single run. They are not independent repetitions of the experiment. The *p*-values describe the window in the file. A second independent window would be required before they can be read as replication.

The decision used in the manuscript, applied to both responses in both experiments:

- Report the ANOVA only if Shapiro–Wilk and Levene both pass on the 1-minute means. In these two files neither response passes both checks.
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

The first lines of each run are the message counts and the descriptive block. The counts should be 599 / 72 / 401 for Experiment I and 539 / 48 / 333 for Experiment II. The ANOVA block then prints the number of minutes that contained data: 10, 10 and 7 for Experiment I jitter, 10, 10 and 8 for Experiment I RSSI, and 10, 9 and 8 for both responses in Experiment II. The Kruskal–Wallis block prints the message counts, with blank jitter cells removed.
