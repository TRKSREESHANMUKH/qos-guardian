# QoS GUARDIAN: An Adaptive QoS-Aware Video Conferencing Network Simulator

[![Python 3.11+](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B.svg)](https://streamlit.io/)

Based on **Case Study 1: QoS-Aware Video Conferencing Network**, Chaitanya Bharathi Institute of Technology (CBIT), Department of AI&DS.

---

## 📌 Executive Summary & Abstract
In modern interactive multimedia networks, real-time video conferencing (RTP/RTSP voice and video flows) shares congested bottleneck links with high-volume background data transfers (FTP/HTTP downloads). Conventional **First-In-First-Out (FIFO)** packet queuing creates bufferbloat, inflating end-to-end latency and jitter beyond acceptable ITU-T thresholds. Conversely, **Strict Priority Queuing (PQ)** protects real-time traffic but inevitably causes **starvation** of lower-priority background flows. While **Weighted Fair Queuing (WFQ)** allocates bandwidth proportionally, it remains delay-unaware and does not account for transient deadline urgency.

**QoS GUARDIAN** is a discrete-event network simulator engineered to model, analyze, and benchmark packet scheduling algorithms across a shared bottleneck link. It implements:
1. **FIFO** (Baseline First-In-First-Out)
2. **Strict Priority Queuing (PQ)** (Voice > Video > File)
3. **Weighted Fair Queuing (WFQ)** (Virtual start/finish tag scheduling)
4. **Adaptive QoS Hybrid Scheduler (AQHS)** (Our proposed heuristic combining delay urgency, queue waiting time, class weights, buffer occupancy, and anti-starvation ageing).

---

## 🔬 Core Research Question
> *"Can adaptive QoS-aware packet scheduling improve the quality of real-time video conferencing traffic during network congestion while maintaining fair service for background data traffic?"*

---

## 🏗️ System Architecture & Network Topology

```
+---------------------+
| Voice Client (RTP)  |---\
| Delay Target: 150ms |    \
+---------------------+     \  Access Links (100 Mbps)
                             +-----------------------+     Bottleneck Link      +--------------------+
+---------------------+      |    QoS Edge Router    |  (10 Mbps, 10ms Delay)   | Destination Server |
| Video Client (RTSP) |----->|  - Flow Classifier    |=========================>|  (MCU Conference   |
| Delay Target: 250ms |      |  - 3 Logical Queues   |   Single Shared Link     |      Bridge)       |
+---------------------+     /|  - Scheduling Engine  |                          +--------------------+
                           / +-----------------------+
+---------------------+   /
| File Client (FTP)   |--/
| Delay Target: 1000ms|
+---------------------+
```

- **Traffic Flows**: Voice (RTP, 160B, 150ms deadline), Video (RTSP, 1000B, 250ms deadline), File Transfer (FTP, 1400B, 1000ms deadline).
- **Edge Gateway**: 3 separate logical buffers with tail-drop admission control.
- **Bottleneck Link**: Configurable bandwidth (default 10 Mbps) and propagation delay (default 10 ms).
- **Fairness Benchmark Guarantee**: Exactly **one immutable workload trace** is generated per experiment and fed into all 4 scheduling algorithms.

---

## ⚡ Quick Start & Execution

### macOS & Linux
```bash
# 1. Setup virtual environment and dependencies
./setup.sh

# 2. Launch the interactive Streamlit dashboard
./run.sh
```

### Windows
```cmd
:: Run the batch launcher
run.bat
```

### Direct Python Execution
```bash
# Activate existing virtual environment
source .venv/bin/activate

# Launch dashboard
streamlit run app.py

# Or run headless academic benchmark suite
python run_experiments.py
```

---

## 📐 Mathematical Formulation of Algorithms

### 1. FIFO (First-In, First-Out)
Serves packets in strict chronological order of arrival:
$$\text{Next Packet} = \arg\min_{p \in \mathcal{Q}} (\text{Arrival Time}(p))$$

### 2. Strict Priority Queuing (PQ)
Always selects from the highest priority non-empty queue:
$$\text{Class Order: } \text{VOICE (Priority 1)} \succ \text{VIDEO (Priority 2)} \succ \text{FILE (Priority 3)}$$

### 3. Weighted Fair Queuing (WFQ)
Approximates Generalized Processor Sharing (GPS) using virtual finish times:
$$S_i^k = \max\left(V(a_i^k), F_i^{k-1}\right)$$
$$F_i^k = S_i^k + \frac{L_i^k}{w_i}$$
where $V(t)$ is the system virtual time, $L_i^k$ is packet size in bytes, and $w_i$ is flow weight (Default: Voice=5, Video=3, File=2). The packet with $\min(F_i^k)$ is transmitted next.

### 4. Proposed AQHS (Adaptive QoS Hybrid Scheduler)
Computes a dynamic composite urgency score for each candidate packet:
$$\text{Urgency} = w_1 \cdot U_{\text{deadline}} + w_2 \cdot U_{\text{wait}} + w_3 \cdot U_{\text{cong}} + \text{Ageing Boost}$$

- **$U_{\text{deadline}}$**: Ratio of waiting time to delay target $\frac{T_{\text{wait}}}{D_{\text{target}}}$.
- **$U_{\text{wait}}$**: Normalized queue waiting time scaled by normalized class weight.
- **$U_{\text{cong}}$**: Bottleneck buffer occupancy ratio $\frac{\text{Queue Backlog}}{\text{Total Capacity}} \times \frac{1}{\text{Priority}}$.
- **Anti-Starvation Ageing**: When waiting time exceeds a configurable threshold (e.g., 600 ms), an exponential boost forces transmission of starving background packets.

---

## 📊 Performance Metrics

| Metric | Formula / Definition | Academic Relevance |
| :--- | :--- | :--- |
| **Packet Loss Rate (%)** | $\frac{\text{Dropped Packets}}{\text{Generated Packets}} \times 100$ | Measures congestion buffer overflow |
| **Packet Delivery Ratio (%)** | $\frac{\text{Delivered Packets}}{\text{Generated Packets}} \times 100$ | Overall link delivery reliability |
| **Average Delay (ms)** | Mean time from generation to destination arrival | Core QoS metric for conversational video |
| **Jitter (ms)** | $\frac{1}{N-1}\sum_{i=2}^N |d_i - d_{i-1}|$ | Playout buffer smoothness |
| **Throughput (Mbps)** | $\frac{\sum \text{Delivered Payload Bits}}{\text{Duration}} \times 10^{-6}$ | Link data transfer rate |
| **QoS Satisfaction (%)** | $\frac{\text{Delivered Packets with Delay } \le D_{\text{target}}}{\text{Total Delivered Packets}} \times 100$ | Compliance with ITU-T real-time limits |
| **Jain's Fairness Index** | $\frac{(\sum x_i)^2}{n \sum x_i^2}$ where $x_i$ is delivered class bits | Flow fairness guarantee (1.0 = ideal) |

---

## 🧪 Prescribed Test Scenarios

1. **Normal Load** (~60% bottleneck capacity): Verifies that under light load, all algorithms satisfy QoS requirements.
2. **Moderate Congestion** (~100% capacity): Buffer builds up; FIFO jitter rises, AQHS adapts.
3. **Heavy Congestion** (~150% capacity): Heavy packet drops; AQHS optimizes critical voice packets.
4. **Voice Burst**: Transient voice spike testing delay guarantee resilience.
5. **Video Burst**: High-throughput video bursts testing multi-queue buffer isolation.
6. **Sustained High-Priority Load**: Demonstrates lower-priority (FTP) starvation in Strict PQ and its prevention by AQHS.

---

## 📁 Repository Structure
```
qos_guardian/
├── app.py                      # Interactive Streamlit Web Laboratory
├── run_experiments.py          # Headless benchmark execution script
├── requirements.txt            # Python dependencies
├── setup.sh                    # Automated setup script (macOS/Linux)
├── run.sh                      # One-click execution script (macOS/Linux)
├── run.bat                     # Windows execution launcher
├── config/
│   └── default_config.json     # Baseline simulation parameters
├── src/
│   ├── models.py               # Packet, Event, and Traffic dataclasses
│   ├── traffic_generator.py    # Seeded Poisson/Normal traffic generator
│   ├── classifier.py           # Multi-queue buffer admission & classification
│   ├── topology.py             # Network graph & propagation models
│   ├── schedulers.py           # FIFO, Strict PQ, WFQ, and Proposed AQHS
│   ├── network_simulator.py    # Discrete-Event Simulation (DES) engine
│   ├── metrics.py              # Delay, Jitter, Throughput, QoS & Jain's Fairness
│   ├── experiment_runner.py    # Multi-algorithm benchmark harness
│   ├── insights.py             # Deterministic data-grounded insights engine
│   └── reporting.py            # CSV, JSON, and Markdown report export
├── tests/                      # Automated Pytest suite (17 tests)
├── results/                    # Real generated benchmark artifacts
└── docs/                       # Comprehensive viva and technical documentation
    ├── architecture.md
    ├── methodology.md
    ├── algorithms.md
    ├── demo_guide.md
    └── viva_questions.md
```

---

## 👥 Authors & Academic Alignment
- **Course**: Computer Networks Research Mini-Project (Case Study 1)
- **Institution**: Chaitanya Bharathi Institute of Technology (CBIT), Hyderabad
- **Department**: Department of Artificial Intelligence & Data Science (AI&DS)
