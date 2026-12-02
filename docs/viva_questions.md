# Faculty Viva Voce Questions & Answers: QoS GUARDIAN

This document prepares students for comprehensive technical questions during mini-project viva evaluations.

---

### Q1. What is the fundamental research problem investigated in this project?
**Answer:** The project investigates how to guarantee strict delay and jitter bounds for interactive video conferencing traffic (Voice and Video) across a congested shared bottleneck link without causing complete throughput starvation for elastic background data transfers (File Transfer/FTP).

### Q2. Why is FIFO scheduling inadequate for real-time multimedia networks?
**Answer:** FIFO processes packets strictly in arrival order without class differentiation. Under network congestion, large background data packets fill router buffers (bufferbloat), forcing small, delay-sensitive voice packets to wait behind long queues, resulting in high latency, excessive jitter, and deadline violations.

### Q3. What is Strict Priority Queuing (PQ), and what is its primary operational failure mode?
**Answer:** Strict PQ segregates traffic into priority queues (Voice > Video > File) and always transmits from the highest-priority non-empty queue. Its fatal failure mode is **starvation**: if high-priority traffic volume is sustained or bursts continuously, lower-priority queues never receive service, causing 100% packet loss or indefinite latency for background flows.

### Q4. How does Weighted Fair Queuing (WFQ) work?
**Answer:** WFQ approximates Generalized Processor Sharing (GPS) in packetized networks. It tags arriving packets with Virtual Start ($S$) and Virtual Finish ($F$) times computed from packet length and allocated flow weights ($F_i^k = S_i^k + L_i^k / w_i$). Packets are scheduled in ascending order of finish tags, providing proportional bandwidth guarantees and starvation protection.

### Q5. What is the limitation of WFQ in real-time video conferencing?
**Answer:** Standard WFQ is primarily a bandwidth-allocation algorithm, not an explicit deadline-aware algorithm. It does not measure how close a packet is to its expiration target ($D_{\text{target}}$). Consequently, a voice packet near its deadline might still be delayed behind a long sequence of weighted frames from other flows.

### Q6. What is the Proposed AQHS algorithm? Is it an industry standard?
**Answer:** AQHS (Adaptive QoS Hybrid Scheduler) is the project's proposed engineering heuristic. It is **not** an established IEEE/IETF industry standard, but rather a novel deterministic scheduler combining deadline urgency, waiting time, flow weights, buffer occupancy, and anti-starvation ageing into a normalized urgency score.

### Q7. Explain the mathematical formula behind AQHS's Urgency Score.
**Answer:**
$$\text{Urgency} = w_1 \cdot U_{\text{deadline}} + w_2 \cdot U_{\text{wait}} + w_3 \cdot U_{\text{cong}} + \text{AgeingBoost}$$
- $U_{\text{deadline}} = \tau_{\text{wait}} / D_{\text{target}}$ (measures proximity to delay target).
- $U_{\text{wait}} = \tau_{\text{wait}} \times (w_i / \sum w_j) \times 2.0$ (proportional wait scaling).
- $U_{\text{cong}} = (\text{Queue Backlog} / \text{Total Capacity}) \times (1 / \text{Priority})$ (congestion sensitivity).
- $\text{AgeingBoost}$ activates when $\tau_{\text{wait}} \ge T_{\text{starve}}$ to guarantee service for starving packets.

### Q8. How does AQHS prevent lower-priority starvation?
**Answer:** When any queued packet's waiting time exceeds a configurable threshold (e.g., 600 ms), AQHS applies an exponential ageing boost ($\beta_{\text{starve}}$). This elevates the lower-priority packet's urgency score above newly arrived high-priority packets, forcing the scheduler to transmit it and clearing buffer head-of-line blocking.

### Q9. What is Jitter, and how is it calculated in your simulator?
**Answer:** Jitter is packet delay variation. In our simulator, it is measured as the mean absolute difference in end-to-end delay between consecutive successfully delivered packets belonging to the same traffic class, sorted by departure time:
$$\text{Jitter} = \frac{1}{M-1} \sum_{k=2}^M |D_k - D_{k-1}|$$

### Q10. What is the difference between Delay and Jitter?
**Answer:** Delay (latency) is the total elapsed time for a packet to travel from source to destination. Jitter is the statistical variance or fluctuation in latency between successive packets. High delay causes noticeable conversational lag; high jitter causes choppy audio/video and buffer underruns in client playout buffers.

### Q11. What is Jain's Fairness Index, and what do its bounds represent?
**Answer:** Jain's Fairness Index $\mathcal{J} = (\sum x_i)^2 / (n \sum x_i^2)$ quantifies the equity of service allocation among $n$ competing flows, where $x_i$ is delivered payload bits. A value of $1.0$ indicates perfect equity, while $1/n$ represents maximum unfairness where a single flow monopolizes the entire link.

### Q12. How did you ensure fairness when comparing the four scheduling algorithms?
**Answer:** We implemented an **immutable workload architecture**. For each scenario run, a single pseudo-random workload trace is generated using a fixed seed and deep-copied to all four algorithms. All four algorithms are subjected to the exact same packet sequence, arrival times, and payload sizes.

### Q13. How does your simulator calculate packet transmission time?
**Answer:** Transmission delay across the bottleneck link is computed using the physical channel formula:
$$\tau_{\text{tx}} = \frac{S \times 8}{B}$$
where $S$ is packet size in bytes and $B$ is link bandwidth in bits per second (e.g., 10,000,000 bps for a 10 Mbps link).

### Q14. What packet sizes and delay targets were assigned to each traffic class?
**Answer:**
- **Voice (RTP):** Mean 160 Bytes (G.711/Opus codec frame), Delay Target: 150 ms (ITU-T G.114 standard).
- **Video (RTSP):** Mean 1000 Bytes (H.264 video slice), Delay Target: 250 ms.
- **File Transfer (FTP):** Mean 1400 Bytes (TCP MTU packet), Delay Target: 1000 ms.

### Q15. What queue admission policy is modeled in the router?
**Answer:** A drop-tail (tail-drop) buffer policy. When a logical queue reaches its configured capacity ($C_{\text{max}}$ packets), incoming packets for that class are dropped immediately and logged with reason `QUEUE_OVERFLOW`.

### Q16. How does your Discrete-Event Simulator (DES) manage time?
**Answer:** Time advances non-linearly using a priority queue (min-heap) of scheduled events. The two primary atomic events are `ARRIVAL` (packet reaches router) and `TX_COMPLETE` (packet finishes transmission across the link). The clock jumps from one event timestamp to the next.

### Q17. How are unfinished packets handled when the simulation duration expires?
**Answer:** Packets that are still enqueued in router buffers or in transit across the link when $t = \text{duration}$ are classified as `UNFINISHED` with drop reason `SIMULATION_END`. They are excluded from delivered packet metrics and never falsely recorded as successful transmissions.

### Q18. Did you use any external cloud APIs, Machine Learning models, or LLMs in the simulation?
**Answer:** No. This is a pure Computer Networks queuing simulation built with deterministic mathematical equations, discrete-event scheduling logic, and standard scientific libraries (NumPy, Pandas, Plotly, Streamlit).

### Q19. In what scenario does FIFO perform well?
**Answer:** Under **Normal Load** (~60% bottleneck utilization) where arrival rate is well below link capacity. Because queues rarely form, FIFO incurs almost zero queuing delay and achieves 100% QoS satisfaction without needing complex scheduling logic.

### Q20. In what scenario does Strict Priority perform best, and where does it fail?
**Answer:** Strict Priority delivers the lowest voice delay during brief bursts of voice traffic. However, it fails catastrophically under **Sustained High-Priority Load** or **Heavy Congestion**, where lower-priority File traffic drops to near-zero throughput due to starvation.

### Q21. How does the packet playback feature work? Is it a pre-recorded animation?
**Answer:** It is completely deterministic and driven by actual event records (`PacketEvent`). Every event records the timestamp, packet ID, event type (`ARRIVAL`, `ENQUEUE`, `SCHEDULE`, `TRANSMIT_START`, `DELIVER`), and instantaneous queue occupancy. The playback controller scrubs through this real execution trace.

### Q22. How are the automated insights generated in Tab 4?
**Answer:** The `InsightEngine` inspects the empirically computed metric values (differences in voice delay, ratios of file delivery, Jain's fairness index) and derives factual comparative statements. It contains no hardcoded winner assertions and objectively reports whenever a baseline outperforms AQHS.

### Q23. What are the main limitations of this simulator?
**Answer:**
1. It simulates a single bottleneck hop rather than a multi-hop mesh network.
2. It uses open-loop Poisson arrival processes rather than closed-loop TCP congestion control (AIMD/CUBIC window adjustments).
3. Propagation delay is constant rather than variable.

### Q24. How can this project be extended in future research?
**Answer:**
1. Integrating closed-loop TCP window dynamics (acknowledgments and window throttling).
2. Implementing Active Queue Management (AQM) such as RED (Random Early Detection) or CoDel.
3. Extending to multi-hop topologies with dynamic routing protocols (OSPF/BGP).

### Q25. Which software design patterns were utilized in the codebase?
**Answer:**
1. **Strategy Pattern:** Abstract `BaseScheduler` with concrete implementations (`FIFOScheduler`, `PriorityQueueScheduler`, `WFQScheduler`, `AQHSScheduler`).
2. **Immutable Workload Pattern:** Deep-copy cloning of pre-generated packet sequences to preserve test fidelity.
3. **Data Transfer Object (DTO):** Python dataclasses (`Packet`, `PacketEvent`, `ClassMetrics`, `OverallMetrics`) ensuring strict typing and encapsulation.
