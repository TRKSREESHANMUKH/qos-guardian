"""Deterministic Discrete-Event Network Simulator Engine."""
import heapq
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field

from .models import Packet, PacketEvent, TrafficType, DeliveryStatus, DropReason
from .classifier import TrafficClassifier
from .topology import NetworkTopology
from .schedulers import BaseScheduler


# Event Types
EVENT_ARRIVAL = 1
EVENT_TX_COMPLETE = 2


@dataclass(order=True)
class SimEvent:
    """Discrete simulation event scheduled on the event priority queue."""
    time: float
    event_type: int
    packet_id: int = field(compare=False)
    packet: Optional[Packet] = field(default=None, compare=False)


@dataclass
class SimulationResult:
    """Complete results of a simulation execution."""
    scheduler_name: str
    duration_s: float
    all_packets: List[Packet]
    events_log: List[PacketEvent]
    time_series: List[Dict[str, Any]]
    runtime_s: float


class NetworkSimulator:
    """Discrete-Event Simulator modeling packet arrivals, queue admission, scheduling, transmission, and propagation."""

    def __init__(
        self,
        topology: NetworkTopology,
        classifier: TrafficClassifier,
        scheduler: BaseScheduler,
        max_events_to_record: int = 5000
    ):
        self.topology = topology
        self.classifier = classifier
        self.scheduler = scheduler
        self.max_events_to_record = max_events_to_record

    def run(
        self,
        workload: List[Packet],
        duration_s: float
    ) -> SimulationResult:
        """Run the simulation against an immutable workload trace until duration_s."""
        import time
        start_wall_time = time.perf_counter()

        # Reset components
        self.classifier.reset()
        self.scheduler.reset()

        # Deep-copy workload so the input trace remains pristine and immutable
        packets: List[Packet] = [p.copy() for p in workload]
        packet_map: Dict[int, Packet] = {p.packet_id: p for p in packets}

        # Event queue: min-heap
        event_queue: List[SimEvent] = []
        for p in packets:
            heapq.heappush(event_queue, SimEvent(time=p.arrival_time, event_type=EVENT_ARRIVAL, packet_id=p.packet_id, packet=p))

        current_time = 0.0
        link_busy_until = 0.0
        active_transmitting_pkt: Optional[Packet] = None

        events_log: List[PacketEvent] = []
        time_series: List[Dict[str, Any]] = []
        last_metric_sample_time = 0.0
        sample_interval = max(0.05, duration_s / 200.0)  # ~200 data points for UI charts

        def record_event(etype: str, pkt: Packet, details: str = ""):
            if len(events_log) < self.max_events_to_record:
                events_log.append(PacketEvent(
                    timestamp=round(current_time, 6),
                    packet_id=pkt.packet_id,
                    traffic_type=pkt.traffic_type,
                    event_type=etype,
                    packet_size_bytes=pkt.packet_size_bytes,
                    queue_lengths=self.classifier.get_queue_lengths(),
                    details=details
                ))

        def sample_metrics(force: bool = False):
            nonlocal last_metric_sample_time
            if force or (current_time - last_metric_sample_time >= sample_interval):
                q_lens = self.classifier.get_queue_lengths()
                time_series.append({
                    "timestamp": round(current_time, 4),
                    "voice_queue": q_lens["VOICE"],
                    "video_queue": q_lens["VIDEO"],
                    "file_queue": q_lens["FILE"],
                    "total_queue": sum(q_lens.values()),
                    "link_busy": 1.0 if current_time < link_busy_until else 0.0
                })
                last_metric_sample_time = current_time

        def try_schedule_next():
            """Attempt to schedule the next packet if the bottleneck link is idle."""
            nonlocal link_busy_until, active_transmitting_pkt
            if current_time >= link_busy_until and not self.classifier.is_empty():
                total_capacity = self.classifier.capacity_per_class * 3
                current_backlog = self.classifier.get_total_backlog()
                occupancy_ratio = min(1.0, current_backlog / float(total_capacity))

                pkt_to_tx = self.scheduler.select_next_packet(
                    self.classifier.queues,
                    current_time,
                    buffer_occupancy_ratio=occupancy_ratio
                )

                if pkt_to_tx is not None:
                    # Calculate transmission time and propagation delay
                    tx_time = self.topology.calculate_transmission_time(pkt_to_tx.packet_size_bytes)
                    prop_delay = self.topology.propagation_delay_s
                    
                    pkt_to_tx.mark_transmission_started(current_time, tx_time, prop_delay)
                    departure_time = current_time + tx_time + prop_delay
                    link_busy_until = current_time + tx_time  # Link becomes free once serialized
                    active_transmitting_pkt = pkt_to_tx

                    record_event("SCHEDULE", pkt_to_tx, f"Selected by {self.scheduler.name}")
                    record_event("TRANSMIT_START", pkt_to_tx, f"TxTime={round(tx_time*1000, 2)}ms")

                    # Schedule transmission and delivery completion
                    heapq.heappush(event_queue, SimEvent(
                        time=departure_time,
                        event_type=EVENT_TX_COMPLETE,
                        packet_id=pkt_to_tx.packet_id,
                        packet=pkt_to_tx
                    ))

        # Main Simulation Loop
        sample_metrics(force=True)

        while event_queue:
            evt = heapq.heappop(event_queue)
            
            # Stop if event is past simulation duration
            if evt.time > duration_s:
                current_time = duration_s
                break

            current_time = evt.time
            sample_metrics()

            if evt.event_type == EVENT_ARRIVAL:
                pkt = evt.packet
                record_event("ARRIVAL", pkt, f"From {pkt.source}")
                
                admitted = self.classifier.classify_and_admit(pkt, current_time)
                if admitted:
                    self.scheduler.on_packet_admitted(pkt, current_time)
                    record_event("ENQUEUE", pkt, f"Queue length: {len(self.classifier.queues[pkt.traffic_type])}")
                    # Try to transmit immediately if link is idle
                    try_schedule_next()
                else:
                    record_event("DROP", pkt, "Buffer Overflow Tail-Drop")

            elif evt.event_type == EVENT_TX_COMPLETE:
                pkt = evt.packet
                pkt.mark_delivered(current_time)
                self.classifier.stats[pkt.traffic_type]["transmitted"] += 1
                record_event("DELIVER", pkt, f"End-to-End Delay={round(pkt.end_to_end_delay * 1000, 2)}ms")
                active_transmitting_pkt = None
                
                # Check for queued packets waiting for transmission
                try_schedule_next()

        # Handle simulation termination: any packets still in queue or not delivered
        sample_metrics(force=True)
        for p in packets:
            if p.delivery_status == DeliveryStatus.PENDING:
                p.delivery_status = DeliveryStatus.UNFINISHED
                p.drop_reason = DropReason.SIMULATION_END
            elif p.delivery_status == DeliveryStatus.QUEUED:
                p.delivery_status = DeliveryStatus.UNFINISHED
                p.drop_reason = DropReason.SIMULATION_END
                if p.enqueue_time is not None:
                    p.queue_wait_time = duration_s - p.enqueue_time
            elif p.delivery_status == DeliveryStatus.TRANSMITTING:
                # In-flight packet that did not finish before duration cutoff
                p.delivery_status = DeliveryStatus.UNFINISHED
                p.drop_reason = DropReason.SIMULATION_END

        runtime_s = time.perf_counter() - start_wall_time

        return SimulationResult(
            scheduler_name=self.scheduler.name,
            duration_s=duration_s,
            all_packets=packets,
            events_log=events_log,
            time_series=time_series,
            runtime_s=runtime_s
        )
