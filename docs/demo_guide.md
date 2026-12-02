# Five-Minute Demonstration Guide: QoS GUARDIAN

This guide enables a student to present a structured, confident 5-minute faculty demonstration of **QoS GUARDIAN**.

---

## ⏱️ Demonstration Timeline (5 Minutes)

### Minute 0:00 - 1:00: Problem Statement & Topology
1. Launch the application:
   ```bash
   ./run.sh
   ```
2. Open the browser window at `http://localhost:8501`.
3. Introduce **Tab 1: Network Overview**:
   - Highlight the research question: *Can adaptive packet scheduling protect real-time video conferencing while preventing starvation of background data?*
   - Point out the Graphviz topology: 3 Traffic Sources (Voice RTP, Video RTSP, File FTP) $\to$ Edge Gateway Classifier & 3 Queues $\to$ Bottleneck Link (10 Mbps, 10ms delay) $\to$ Destination Server.
   - Mention the delay deadlines: Voice (150 ms), Video (250 ms), File (1000 ms).

### Minute 1:00 - 2:00: Benchmark Execution & Workload Immutability
1. Switch to **Tab 2: Simulation Control**:
   - In the sidebar, select **"Heavy Congestion"** or **"Sustained High-Priority Load"**.
   - Click **"🚀 Run 4-Algorithm Benchmark"**.
   - Emphasize to the examiner: *"A single immutable workload trace of seeded Poisson arrivals was generated. Exactly the same packet sequence was fed into FIFO, Strict PQ, WFQ, and AQHS to ensure rigorous academic fairness."*

### Minute 2:00 - 3:00: Starvation in Strict Priority vs. AQHS Solution
1. Move to **Tab 4: Algorithm Comparison**:
   - Point to the **Per-Class Breakdown table**.
   - Show that under **Strict Priority**, Voice packets achieve low delay, but **File Transfer packets suffer severe starvation or high queue waiting times**.
   - Show how **Proposed AQHS** achieves 100% QoS satisfaction on real-time traffic while using its **anti-starvation ageing boost** to ensure File packets are delivered.
   - Point to the **Automated Data-Driven Insights**: Explain that these observations are derived automatically from empirical data without hardcoded assertions.

### Minute 3:00 - 4:00: Deterministic Packet Playback & Queue Dynamics
1. Switch to **Tab 3: Packet Playback**:
   - Select **Strict Priority** vs **AQHS**.
   - Use the slider scrubber to step through individual events.
   - Show the queue gauges: explain how the Voice queue empties immediately while the File queue fills up.
   - Show the event log recording atomic events: `ARRIVAL`, `ENQUEUE`, `SCHEDULE`, `TRANSMIT_START`, and `DELIVER`.

### Minute 4:00 - 5:00: Performance Analytics & Report Export
1. Switch to **Tab 5: Performance Analytics**:
   - Show the **Plotly Bar Charts**: End-to-End Delay by Class, Jitter by Class, and Jain's Fairness Index.
   - Show the time-series line chart illustrating dynamic queue occupancy over time.
2. Switch to **Tab 6: Experiment Report**:
   - Click **"📥 Download Overall CSV"** or **"📥 Download JSON Summary"** to demonstrate reproducible research export capabilities.
   - Conclude with a clear summary: AQHS successfully balances delay urgency with starvation protection under congestion.
