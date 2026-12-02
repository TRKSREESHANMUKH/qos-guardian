# Packet Scheduling Algorithms: QoS GUARDIAN

## 1. Overview of Evaluated Algorithms

| Algorithm | Type | Scheduling Paradigm | Primary Strength | Known Weakness |
| :--- | :--- | :--- | :--- | :--- |
| **FIFO** | Non-QoS Baseline | Global arrival ordering | Trivial complexity $\mathcal{O}(1)$ | Bufferbloat, delay inflation, zero QoS differentiation |
| **Strict Priority (PQ)** | QoS Baseline | Class hierarchy precedence | Minimal latency for top flow | Total starvation of lower-priority background data |
| **WFQ** | Fair Queuing | Virtual finish time tracking | Proportional bandwidth guarantee | Delay-unaware, complex virtual clock arithmetic |
| **Proposed AQHS** | Adaptive Hybrid | Dynamic multi-factor urgency scoring | Low voice delay, starvation protection | Heuristic parameter tuning required |

---

## 2. Algorithm 1: First-In-First-Out (FIFO)

### Theory & Operation
Packets are transmitted in the exact order they arrive at the edge router. All traffic classes share a single logical scheduling sequence.

### Mathematical Formulation
$$\text{Candidate } p^* = \arg\min_{p \in \mathcal{Q}} \left( t_{\text{arrival}}(p) \right)$$
Tie-breaker: lower $\text{packet\_id}$.

### Complexity
- **Enqueue:** $\mathcal{O}(1)$
- **Dequeue:** $\mathcal{O}(K)$ where $K$ is number of queues (3 queues = $\mathcal{O}(1)$).

---

## 3. Algorithm 2: Strict Priority Queuing (PQ)

### Theory & Operation
Packets are sorted into distinct physical or logical queues by priority. The scheduler always drains packets from higher-priority queues before inspecting lower-priority queues. Within each queue, packets are served in FIFO order.

### Mathematical Formulation
$$\mathcal{Q}^* = \text{first non-empty queue in } [\mathcal{Q}_{\text{VOICE}}, \mathcal{Q}_{\text{VIDEO}}, \mathcal{Q}_{\text{FILE}}]$$
$$p^* = \text{dequeue\_head}(\mathcal{Q}^*)$$

### Starvation Dynamics
If the arrival rate $\lambda_{\text{VOICE}} + \lambda_{\text{VIDEO}} \ge \frac{B}{\bar{S}}$, the service rate for File traffic drops to zero:
$$\lim_{t \to \infty} \text{Throughput}_{\text{FILE}} = 0$$

---

## 4. Algorithm 3: Weighted Fair Queuing (WFQ)

### Theory & Operation
WFQ emulates bit-by-bit Generalized Processor Sharing (GPS) over packetized networks by tagging each arriving packet with a virtual start time $S$ and virtual finish time $F$.

### Mathematical Formulation
For packet $k$ of class $i$ arriving at time $a_i^k$ with size $L_i^k$ and assigned weight $w_i$:
$$S_i^k = \max\left( V(a_i^k), F_i^{k-1} \right)$$
$$F_i^k = S_i^k + \frac{L_i^k}{w_i}$$
where $V(t)$ is the system virtual time tracking the progress of active flows. The scheduler selects:
$$p^* = \arg\min_{p \in \text{heads}(\mathcal{Q})} \left( F(p) \right)$$

---

## 5. Proposed Algorithm 4: Adaptive QoS Hybrid Scheduler (AQHS)

### Heuristic Design Rationale
AQHS is an engineering heuristic designed to resolve the fundamental conflict between strict priority (which causes starvation) and fair queuing (which allows delay-sensitive packets to miss deadlines).

### Urgency Formulation
For each head-of-line packet candidate $p$ at current simulated time $t$:
$$\text{Urgency}(p) = w_1 \cdot U_{\text{deadline}}(p) + w_2 \cdot U_{\text{wait}}(p) + w_3 \cdot U_{\text{cong}}(p) + \text{AgeingBoost}(p)$$

1. **Normalized Deadline Urgency ($U_{\text{deadline}}$)**:
   $$\tau_{\text{wait}} = t - t_{\text{enqueue}}$$
   $$U_{\text{deadline}} = \begin{cases} 
   \frac{\tau_{\text{wait}}}{D_{\text{target}}}, & \tau_{\text{wait}} < D_{\text{target}} \\
   1.0 + \min\left(1.0, \frac{\tau_{\text{wait}} - D_{\text{target}}}{D_{\text{target}}}\right), & \tau_{\text{wait}} \ge D_{\text{target}}
   \end{cases}$$

2. **Weighted Waiting Time Urgency ($U_{\text{wait}}$)**:
   $$U_{\text{wait}} = \tau_{\text{wait}} \times \left(\frac{w_i}{\sum_j w_j}\right) \times 2.0$$

3. **Congestion Factor ($U_{\text{cong}}$)**:
   $$U_{\text{cong}} = \left(\frac{\text{Total Queued Packets}}{\text{Total Capacity}}\right) \times \left(\frac{1}{\text{Priority}_i}\right)$$

4. **Starvation Protection (Anti-Starvation Ageing)**:
   If a background packet's waiting time exceeds the starvation threshold $T_{\text{starve}}$ (default 600 ms):
   $$\text{AgeingBoost} = \beta_{\text{starve}} \times \left(1.0 + \frac{\tau_{\text{wait}} - T_{\text{starve}}}{T_{\text{starve}}}\right)$$
   This guarantees that long-delayed bulk file transfers temporarily acquire highest priority, clearing the queue and preventing indefinite starvation.
