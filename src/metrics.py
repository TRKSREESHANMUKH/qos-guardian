"""Network metrics, jitter calculations, and statistical evaluation for QoS Guardian."""
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import numpy as np

from .models import Packet, TrafficType, DeliveryStatus, DropReason


@dataclass
class ClassMetrics:
    """Metrics evaluated for an individual traffic class."""
    traffic_type: str
    generated_packets: int
    admitted_packets: int
    delivered_packets: int
    dropped_packets: int
    unfinished_packets: int
    packet_loss_rate_pct: float
    packet_delivery_ratio_pct: float
    avg_end_to_end_delay_ms: float
    p95_end_to_end_delay_ms: float
    avg_queue_wait_time_ms: float
    avg_jitter_ms: float
    throughput_mbps: float
    qos_satisfaction_rate_pct: float


@dataclass
class OverallMetrics:
    """Consolidated network-wide performance metrics."""
    scheduler_name: str
    duration_s: float
    runtime_s: float
    total_generated: int
    total_admitted: int
    total_delivered: int
    total_dropped: int
    total_unfinished: int
    overall_packet_loss_rate_pct: float
    overall_delivery_ratio_pct: float
    overall_avg_delay_ms: float
    overall_p95_delay_ms: float
    overall_avg_wait_time_ms: float
    overall_avg_jitter_ms: float
    total_throughput_mbps: float
    bandwidth_utilisation_pct: float
    overall_qos_satisfaction_pct: float
    jains_fairness_index: float
    per_class: Dict[str, ClassMetrics]


class MetricsCalculator:
    """Calculates rigorous, documented performance metrics from simulation packet logs."""

    @staticmethod
    def calculate_jitter(delivered_packets: List[Packet]) -> float:
        """Calculate mean absolute inter-packet delay variation (jitter) for consecutive delivered packets.
        
        jitter_i = |delay_i - delay_(i-1)|
        Packets must be sorted by departure_time.
        Returns jitter in milliseconds.
        """
        if len(delivered_packets) < 2:
            return 0.0

        # Sort strictly by departure time
        sorted_pkts = sorted(delivered_packets, key=lambda p: (p.departure_time or 0.0, p.packet_id))
        
        diffs = []
        for i in range(1, len(sorted_pkts)):
            d_curr = sorted_pkts[i].end_to_end_delay or 0.0
            d_prev = sorted_pkts[i - 1].end_to_end_delay or 0.0
            diffs.append(abs(d_curr - d_prev))

        if not diffs:
            return 0.0
        return float(np.mean(diffs) * 1000.0)

    @staticmethod
    def calculate_jains_fairness(delivered_bits_per_class: List[float]) -> float:
        """Calculate Jain's Fairness Index across active traffic classes.
        
        Jain's Fairness: (sum(x_i))^2 / (n * sum(x_i^2))
        x_i: payload bits delivered for class i.
        Returns 1.0 if perfectly fair, 1/n if completely unfair.
        Handles zero denominators and empty flows transparently.
        """
        # Filter out negative values
        valid_bits = [max(0.0, b) for b in delivered_bits_per_class]
        n = len(valid_bits)
        if n == 0:
            return 1.0

        sum_x = sum(valid_bits)
        sum_x_sq = sum(b * b for b in valid_bits)

        if sum_x_sq <= 0:
            return 1.0

        fairness = (sum_x ** 2) / (n * sum_x_sq)
        return float(min(1.0, max(0.0, fairness)))

    @classmethod
    def evaluate(
        cls,
        scheduler_name: str,
        packets: List[Packet],
        duration_s: float,
        bottleneck_bandwidth_bps: float,
        runtime_s: float = 0.0
    ) -> OverallMetrics:
        """Compute complete class-level and network-wide metrics."""
        total_generated = len(packets)
        
        by_class: Dict[TrafficType, List[Packet]] = {
            t: [] for t in TrafficType
        }
        for p in packets:
            by_class[p.traffic_type].append(p)

        per_class_metrics: Dict[str, ClassMetrics] = {}
        delivered_bits_by_class: List[float] = []

        for t in TrafficType:
            c_pkts = by_class[t]
            c_gen = len(c_pkts)
            
            c_delivered = [p for p in c_pkts if p.delivery_status == DeliveryStatus.DELIVERED]
            c_dropped = [p for p in c_pkts if p.delivery_status == DeliveryStatus.DROPPED]
            c_admitted = [p for p in c_pkts if p.delivery_status in (DeliveryStatus.DELIVERED, DeliveryStatus.QUEUED, DeliveryStatus.TRANSMITTING, DeliveryStatus.UNFINISHED) and p.enqueue_time is not None]
            c_unfinished = [p for p in c_pkts if p.delivery_status == DeliveryStatus.UNFINISHED]

            # Ratios
            loss_rate = (len(c_dropped) / c_gen * 100.0) if c_gen > 0 else 0.0
            pdr = (len(c_delivered) / c_gen * 100.0) if c_gen > 0 else 0.0

            # Delays
            if c_delivered:
                delays_ms = np.array([p.end_to_end_delay * 1000.0 for p in c_delivered if p.end_to_end_delay is not None])
                avg_delay = float(np.mean(delays_ms)) if len(delays_ms) > 0 else 0.0
                p95_delay = float(np.percentile(delays_ms, 95)) if len(delays_ms) > 0 else 0.0
                wait_times_ms = np.array([p.queue_wait_time * 1000.0 for p in c_delivered if p.queue_wait_time is not None])
                avg_wait = float(np.mean(wait_times_ms)) if len(wait_times_ms) > 0 else 0.0
                
                # QoS Satisfaction
                satisfied = sum(1 for p in c_delivered if p.is_qos_satisfied())
                qos_sat_pct = (satisfied / len(c_delivered) * 100.0) if len(c_delivered) > 0 else 0.0
                
                # Throughput
                payload_bits = sum(p.packet_size_bytes * 8.0 for p in c_delivered)
                throughput_mbps = (payload_bits / duration_s) / 1_000_000.0
                delivered_bits_by_class.append(payload_bits)
            else:
                avg_delay = 0.0
                p95_delay = 0.0
                avg_wait = 0.0
                qos_sat_pct = 0.0
                throughput_mbps = 0.0
                delivered_bits_by_class.append(0.0)

            # Jitter
            jitter_ms = cls.calculate_jitter(c_delivered)

            per_class_metrics[t.value] = ClassMetrics(
                traffic_type=t.value,
                generated_packets=c_gen,
                admitted_packets=len(c_admitted),
                delivered_packets=len(c_delivered),
                dropped_packets=len(c_dropped),
                unfinished_packets=len(c_unfinished),
                packet_loss_rate_pct=round(loss_rate, 2),
                packet_delivery_ratio_pct=round(pdr, 2),
                avg_end_to_end_delay_ms=round(avg_delay, 2),
                p95_end_to_end_delay_ms=round(p95_delay, 2),
                avg_queue_wait_time_ms=round(avg_wait, 2),
                avg_jitter_ms=round(jitter_ms, 2),
                throughput_mbps=round(throughput_mbps, 3),
                qos_satisfaction_rate_pct=round(qos_sat_pct, 2)
            )

        # Overall Aggregations
        all_delivered = [p for p in packets if p.delivery_status == DeliveryStatus.DELIVERED]
        all_dropped = [p for p in packets if p.delivery_status == DeliveryStatus.DROPPED]
        all_unfinished = [p for p in packets if p.delivery_status == DeliveryStatus.UNFINISHED]
        all_admitted = [p for p in packets if p.enqueue_time is not None]

        overall_loss_rate = (len(all_dropped) / total_generated * 100.0) if total_generated > 0 else 0.0
        overall_pdr = (len(all_delivered) / total_generated * 100.0) if total_generated > 0 else 0.0

        if all_delivered:
            all_delays_ms = np.array([p.end_to_end_delay * 1000.0 for p in all_delivered if p.end_to_end_delay is not None])
            overall_avg_delay = float(np.mean(all_delays_ms)) if len(all_delays_ms) > 0 else 0.0
            overall_p95_delay = float(np.percentile(all_delays_ms, 95)) if len(all_delays_ms) > 0 else 0.0
            
            all_wait_ms = np.array([p.queue_wait_time * 1000.0 for p in all_delivered if p.queue_wait_time is not None])
            overall_avg_wait = float(np.mean(all_wait_ms)) if len(all_wait_ms) > 0 else 0.0
            
            all_satisfied = sum(1 for p in all_delivered if p.is_qos_satisfied())
            overall_qos_sat = (all_satisfied / len(all_delivered) * 100.0) if len(all_delivered) > 0 else 0.0
            
            total_payload_bits = sum(p.packet_size_bytes * 8.0 for p in all_delivered)
            total_throughput_mbps = (total_payload_bits / duration_s) / 1_000_000.0
            
            bottleneck_capacity_bits = bottleneck_bandwidth_bps * duration_s
            bandwidth_util = (total_payload_bits / bottleneck_capacity_bits * 100.0) if bottleneck_capacity_bits > 0 else 0.0
        else:
            overall_avg_delay = 0.0
            overall_p95_delay = 0.0
            overall_avg_wait = 0.0
            overall_qos_sat = 0.0
            total_throughput_mbps = 0.0
            bandwidth_util = 0.0

        # Overall average jitter across classes
        class_jitters = [m.avg_jitter_ms for m in per_class_metrics.values() if m.delivered_packets >= 2]
        overall_avg_jitter = float(np.mean(class_jitters)) if class_jitters else 0.0

        # Jain's Fairness Index
        jains_idx = cls.calculate_jains_fairness(delivered_bits_by_class)

        return OverallMetrics(
            scheduler_name=scheduler_name,
            duration_s=duration_s,
            runtime_s=round(runtime_s, 4),
            total_generated=total_generated,
            total_admitted=len(all_admitted),
            total_delivered=len(all_delivered),
            total_dropped=len(all_dropped),
            total_unfinished=len(all_unfinished),
            overall_packet_loss_rate_pct=round(overall_loss_rate, 2),
            overall_delivery_ratio_pct=round(overall_pdr, 2),
            overall_avg_delay_ms=round(overall_avg_delay, 2),
            overall_p95_delay_ms=round(overall_p95_delay, 2),
            overall_avg_wait_time_ms=round(overall_avg_wait, 2),
            overall_avg_jitter_ms=round(overall_avg_jitter, 2),
            total_throughput_mbps=round(total_throughput_mbps, 3),
            bandwidth_utilisation_pct=round(bandwidth_util, 2),
            overall_qos_satisfaction_pct=round(overall_qos_sat, 2),
            jains_fairness_index=round(jains_idx, 4),
            per_class=per_class_metrics
        )
