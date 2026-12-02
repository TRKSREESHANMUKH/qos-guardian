# Architecture Specification: QoS GUARDIAN

## 1. System Block Diagram (Mermaid)

```mermaid
flowchart TD
    subgraph Traffic Sources
        V[Voice Client<br/>RTP: 160B, 150ms]
        Vid[Video Client<br/>RTSP: 1000B, 250ms]
        F[File Transfer Client<br/>FTP: 1400B, 1000ms]
    end

    subgraph QoS Edge Gateway
        C{Traffic Classifier &<br/>Admission Control}
        QV[(Voice Queue<br/>Priority 1)]
        QVid[(Video Queue<br/>Priority 2)]
        QF[(File Queue<br/>Priority 3)]
        
        SCHED[Packet Scheduling Engine<br/>• FIFO<br/>• Strict Priority<br/>• WFQ<br/>• Proposed AQHS]
    end

    subgraph Physical Channel
        BL[Bottleneck Link<br/>Bandwidth: 10 Mbps<br/>Delay: 10 ms]
    end

    subgraph Destination
        DST((Destination Server<br/>MCU Bridge))
    end

    V -->|Access 100Mbps| C
    Vid -->|Access 100Mbps| C
    F -->|Access 100Mbps| C

    C -->|Admit / Drop| QV
    C -->|Admit / Drop| QVid
    C -->|Admit / Drop| QF

    QV -->|Select| SCHED
    QVid -->|Select| SCHED
    QF -->|Select| SCHED

    SCHED -->|Transmit| BL
    BL -->|Deliver| DST
```

## 2. Component Responsibilities

1. **Traffic Generator (`src/traffic_generator.py`)**:
   - Generates seeded Poisson packet arrivals with configurable inter-arrival rates.
   - Assigns bounded Gaussian packet lengths matching real voice codecs (G.711/Opus), H.264/H.265 video slices, and TCP bulk file segments.
   - Ensures trace immutability across all compared algorithms.

2. **Traffic Classifier & Queue Manager (`src/classifier.py`)**:
   - Inspects packet traffic class metadata.
   - Enforces per-class buffer capacity limits with tail-drop policy.
   - Maintains continuous queue occupancy accounting.

3. **Discrete-Event Simulator Engine (`src/network_simulator.py`)**:
   - Models min-heap priority event loop (`ARRIVAL` and `TX_COMPLETE`).
   - Implements link serialization delay $(S \times 8) / B$ and physical propagation delay.
   - Accurately tracks in-flight and unfinished packets at simulation cut-off.

4. **Schedulers (`src/schedulers.py`)**:
   - Implements a uniform abstract base class `BaseScheduler`.
   - Houses isolated, explainable algorithms: FIFO, Strict PQ, WFQ, and Proposed AQHS.

5. **Performance Evaluation Engine (`src/metrics.py`)**:
   - Computes packet loss, throughput, end-to-end latency, 95th percentile delay, inter-packet delay variation (jitter), QoS compliance percentage, and Jain's Fairness Index.
