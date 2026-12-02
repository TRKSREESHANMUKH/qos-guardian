# QoS GUARDIAN: Experimental Evaluation Report
**Scenario:** Moderate Congestion  
**Bottleneck Bandwidth:** 10.0 Mbps  
**Queue Capacity:** 60 packets per class  
**Simulation Duration:** 10.0 s  
**Random Seed:** 42  

## 1. Overall Algorithm Benchmark

| Algorithm | Duration (s) | Total Generated | Total Delivered | Total Dropped | Delivery Ratio (%) | Loss Rate (%) | Avg Delay (ms) | P95 Delay (ms) | Avg Wait (ms) | Avg Jitter (ms) | Throughput (Mbps) | Bandwidth Util (%) | QoS Satisfaction (%) | Jain's Fairness | Sim Runtime (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FIFO | 10.0 | 4774 | 4770 | 0 | 99.92 | 0.0 | 13.35 | 19.01 | 2.53 | 1.81 | 3.877 | 38.77 | 100.0 | 0.6376 | 0.3382 |
| Strict Priority | 10.0 | 4774 | 4771 | 0 | 99.94 | 0.0 | 13.05 | 21.54 | 2.24 | 1.85 | 3.878 | 38.78 | 100.0 | 0.6377 | 0.2481 |
| WFQ | 10.0 | 4774 | 4771 | 0 | 99.94 | 0.0 | 13.18 | 20.15 | 2.37 | 1.58 | 3.878 | 38.78 | 100.0 | 0.6377 | 0.2687 |
| AQHS | 10.0 | 4774 | 4771 | 0 | 99.94 | 0.0 | 13.13 | 19.28 | 2.32 | 1.7 | 3.878 | 38.78 | 100.0 | 0.6377 | 0.2251 |

## 2. Per-Class QoS Breakdown

| Algorithm | Traffic Class | Generated | Delivered | Dropped | Unfinished | Delivery Ratio (%) | Loss Rate (%) | Avg Delay (ms) | P95 Delay (ms) | Avg Wait (ms) | Jitter (ms) | Throughput (Mbps) | QoS Satisfaction (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FIFO | VOICE | 483 | 483 | 0 | 0 | 100.0 | 0.0 | 12.81 | 18.49 | 2.69 | 2.29 | 0.061 | 100.0 |
| FIFO | VIDEO | 3054 | 3052 | 0 | 2 | 99.93 | 0.0 | 13.32 | 18.95 | 2.52 | 1.31 | 2.444 | 100.0 |
| FIFO | FILE | 1237 | 1235 | 0 | 2 | 99.84 | 0.0 | 13.62 | 19.16 | 2.5 | 1.83 | 1.371 | 100.0 |
| Strict Priority | VOICE | 483 | 483 | 0 | 0 | 100.0 | 0.0 | 10.72 | 12.48 | 0.59 | 0.78 | 0.061 | 100.0 |
| Strict Priority | VIDEO | 3054 | 3052 | 0 | 2 | 99.93 | 0.0 | 12.1 | 15.68 | 1.3 | 1.11 | 2.444 | 100.0 |
| Strict Priority | FILE | 1237 | 1236 | 0 | 1 | 99.92 | 0.0 | 16.32 | 28.96 | 5.21 | 3.65 | 1.372 | 100.0 |
| WFQ | VOICE | 483 | 483 | 0 | 0 | 100.0 | 0.0 | 10.69 | 12.36 | 0.56 | 0.77 | 0.061 | 100.0 |
| WFQ | VIDEO | 3054 | 3052 | 0 | 2 | 99.93 | 0.0 | 13.06 | 19.08 | 2.26 | 1.41 | 2.444 | 100.0 |
| WFQ | FILE | 1237 | 1236 | 0 | 1 | 99.92 | 0.0 | 14.45 | 22.3 | 3.34 | 2.56 | 1.372 | 100.0 |
| AQHS | VOICE | 483 | 483 | 0 | 0 | 100.0 | 0.0 | 11.33 | 13.71 | 1.2 | 1.17 | 0.061 | 100.0 |
| AQHS | VIDEO | 3054 | 3052 | 0 | 2 | 99.93 | 0.0 | 12.66 | 16.43 | 1.86 | 1.16 | 2.444 | 100.0 |
| AQHS | FILE | 1237 | 1236 | 0 | 1 | 99.92 | 0.0 | 15.01 | 24.25 | 3.9 | 2.76 | 1.372 | 100.0 |

## 3. Data-Driven Insights & Findings

- **[Delay & Latency]**: Voice delay under Strict Priority (10.72 ms) was comparable to FIFO (12.81 ms), indicating the network was operating with low queuing backlog.
- **[Bandwidth Allocation]**: WFQ achieved a Jain's Fairness Index of 0.638. By servicing flows proportionally to assigned weights (5:3:2), it successfully prevented total starvation of background bulk traffic, delivering 1236 File packets.
- **[QoS Compliance]**: AQHS and FIFO achieved identical QoS satisfaction (100.0%) under the evaluated network parameters.
- **[Jitter Performance]**: WFQ recorded the lowest average inter-packet delay variation (1.58 ms), which is crucial for smooth playout buffering in real-time video conferencing.

## 4. Evaluation Methodology & Ground Rules
- **Fairness Guarantee:** All 4 schedulers were evaluated against the identical immutable workload trace.
- **Units:** Delays and jitter in milliseconds (ms), throughput in Megabits per second (Mbps).
- **QoS Satisfaction Definition:** Ratio of delivered packets satisfying their traffic class delay budget (Voice <= 150ms, Video <= 250ms, File <= 1000ms).
- **Jitter Definition:** Mean absolute inter-packet arrival delay difference among consecutively delivered class packets.
- **Starvation Protection:** AQHS applies adaptive ageing to prevent background flows from being locked out during sustained high-priority traffic.
