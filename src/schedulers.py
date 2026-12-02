"""Scheduler implementations for QoS Guardian.

Includes:
1. BaseScheduler (common interface)
2. FIFOScheduler (First-In-First-Out baseline)
3. PriorityQueueScheduler (Strict Priority: Voice > Video > File)
4. WFQScheduler (Weighted Fair Queuing with virtual start/finish tags)
5. AQHSScheduler (Adaptive QoS Hybrid Scheduler with urgency scoring & starvation protection)
"""
from abc import ABC, abstractmethod
from typing import Dict, Optional, List, Tuple
from collections import deque
import math

from .models import Packet, TrafficType


class BaseScheduler(ABC):
    """Abstract interface for all packet schedulers."""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def reset(self) -> None:
        """Reset internal state between runs."""
        pass

    @abstractmethod
    def on_packet_admitted(self, packet: Packet, current_time: float) -> None:
        """Hook called when a new packet is admitted to a queue."""
        pass

    @abstractmethod
    def select_next_packet(
        self,
        queues: Dict[TrafficType, deque],
        current_time: float,
        buffer_occupancy_ratio: float = 0.0
    ) -> Optional[Packet]:
        """Select and pop the next packet to transmit.
        
        Returns the selected Packet, or None if all queues are empty.
        """
        pass


class FIFOScheduler(BaseScheduler):
    """First-In, First-Out Scheduler.
    
    Serves packets strictly in arrival order regardless of traffic class.
    Acts as the standard benchmark baseline.
    """

    def __init__(self):
        super().__init__("FIFO")

    def reset(self) -> None:
        pass

    def on_packet_admitted(self, packet: Packet, current_time: float) -> None:
        pass

    def select_next_packet(
        self,
        queues: Dict[TrafficType, deque],
        current_time: float,
        buffer_occupancy_ratio: float = 0.0
    ) -> Optional[Packet]:
        earliest_time = float("inf")
        earliest_pkt: Optional[Packet] = None
        target_queue: Optional[deque] = None

        # Inspect head of each non-empty queue to find the globally earliest arrival
        for traffic_type, q in queues.items():
            if len(q) > 0:
                head = q[0]
                if head.arrival_time < earliest_time:
                    earliest_time = head.arrival_time
                    earliest_pkt = head
                    target_queue = q
                elif math.isclose(head.arrival_time, earliest_time, abs_tol=1e-9):
                    # Deterministic tie-breaker by packet_id
                    if earliest_pkt is not None and head.packet_id < earliest_pkt.packet_id:
                        earliest_pkt = head
                        target_queue = q

        if target_queue is not None and earliest_pkt is not None:
            return target_queue.popleft()
        return None


class PriorityQueueScheduler(BaseScheduler):
    """Strict Priority Queue Scheduler.
    
    Priority order: VOICE (High) > VIDEO (Medium) > FILE (Low).
    Always selects from the highest priority non-empty queue.
    Within each class, packets are served in strict FIFO order.
    """

    def __init__(self):
        super().__init__("Strict Priority")

    def reset(self) -> None:
        pass

    def on_packet_admitted(self, packet: Packet, current_time: float) -> None:
        pass

    def select_next_packet(
        self,
        queues: Dict[TrafficType, deque],
        current_time: float,
        buffer_occupancy_ratio: float = 0.0
    ) -> Optional[Packet]:
        # Strict order: Voice first, then Video, then File
        for t in [TrafficType.VOICE, TrafficType.VIDEO, TrafficType.FILE]:
            q = queues.get(t)
            if q is not None and len(q) > 0:
                return q.popleft()
        return None


class WFQScheduler(BaseScheduler):
    """Weighted Fair Queuing (WFQ) Scheduler using Virtual Finish Times.
    
    Approximates Generalized Processor Sharing (GPS) for discrete packets.
    Maintains virtual time V(t) advancing as bits are transmitted.
    
    For packet k of flow i:
    Start tag S_i^k = max(V(arrival_time), F_i^(k-1))
    Finish tag F_i^k = S_i^k + (L_i^k / w_i)
    where L_i^k is packet size in bytes (or bits), and w_i is flow weight.
    
    The scheduler always transmits the packet with the lowest Virtual Finish Tag F_i^k.
    """

    def __init__(self, weights: Optional[Dict[TrafficType, float]] = None):
        super().__init__("Weighted Fair Queuing (WFQ)")
        self.weights = weights or {
            TrafficType.VOICE: 5.0,
            TrafficType.VIDEO: 3.0,
            TrafficType.FILE: 2.0
        }
        self.virtual_time = 0.0
        self.last_finish_tags: Dict[TrafficType, float] = {t: 0.0 for t in TrafficType}
        # Map packet_id to virtual finish tag
        self.packet_finish_tags: Dict[int, float] = {}

    def reset(self) -> None:
        self.virtual_time = 0.0
        self.last_finish_tags = {t: 0.0 for t in TrafficType}
        self.packet_finish_tags.clear()

    def update_weights(self, weights: Dict[TrafficType, float]) -> None:
        self.weights = weights

    def on_packet_admitted(self, packet: Packet, current_time: float) -> None:
        t = packet.traffic_type
        weight = self.weights.get(t, 1.0)
        if weight <= 0:
            weight = 1.0

        # Start tag S_i^k = max(V(arrival), F_i^(k-1))
        # Ensure virtual time is at least current finish reference
        start_tag = max(self.virtual_time, self.last_finish_tags[t])
        
        # Finish tag F_i^k = S_i^k + (Length / Weight)
        finish_tag = start_tag + (float(packet.packet_size_bytes) / weight)
        
        self.last_finish_tags[t] = finish_tag
        self.packet_finish_tags[packet.packet_id] = finish_tag

    def select_next_packet(
        self,
        queues: Dict[TrafficType, deque],
        current_time: float,
        buffer_occupancy_ratio: float = 0.0
    ) -> Optional[Packet]:
        best_finish_tag = float("inf")
        selected_queue: Optional[deque] = None
        selected_pkt: Optional[Packet] = None

        # Inspect the head packet of each active flow
        for t, q in queues.items():
            if len(q) > 0:
                head = q[0]
                tag = self.packet_finish_tags.get(head.packet_id, 0.0)
                if tag < best_finish_tag:
                    best_finish_tag = tag
                    selected_pkt = head
                    selected_queue = q
                elif math.isclose(tag, best_finish_tag, abs_tol=1e-9):
                    # Deterministic tie-break by arrival time, then packet_id
                    if selected_pkt is not None:
                        if (head.arrival_time, head.packet_id) < (selected_pkt.arrival_time, selected_pkt.packet_id):
                            best_finish_tag = tag
                            selected_pkt = head
                            selected_queue = q

        if selected_queue is not None and selected_pkt is not None:
            # Advance virtual time to the start tag of the served packet
            # to keep virtual clock synchronized with real service
            start_tag = best_finish_tag - (float(selected_pkt.packet_size_bytes) / self.weights[selected_pkt.traffic_type])
            self.virtual_time = max(self.virtual_time, start_tag)
            
            # Remove packet from queue and clean up tag
            pkt = selected_queue.popleft()
            self.packet_finish_tags.pop(pkt.packet_id, None)
            return pkt

        return None


class AQHSScheduler(BaseScheduler):
    """Proposed AQHS: Adaptive QoS Hybrid Scheduler.
    
    A deterministic, explainable heuristic scheduler combining:
    1. Normalized Deadline Urgency (approaching delay target)
    2. Weighted Waiting Time Urgency (time spent in queue scaled by class weight)
    3. Congestion Adjustment (buffer occupancy penalty / boost)
    4. Anti-Starvation Ageing Protection (forces service for long-waiting lower-priority traffic)
    
    Mathematical Formulation:
    For head packet k of class i that arrived at arrival_time:
        waiting_time = current_time - enqueue_time
        deadline_slack = delay_target_s - waiting_time
        
        1. Normalized Deadline Urgency (clamped between 0.0 and 2.0):
           U_deadline = (waiting_time / delay_target_s)
           If waiting_time >= delay_target_s (deadline at risk/expired):
               U_deadline = 1.0 + min(1.0, (waiting_time - delay_target_s) / delay_target_s)
               
        2. Weighted Waiting Urgency (normalized against 1.0s scale):
           U_wait = (waiting_time / 1.0) * (class_weight / sum_weights)
           
        3. Congestion Adjustment:
           U_cong = buffer_occupancy_ratio * (1.0 / priority_i)
           
        4. Starvation Protection Override:
           If waiting_time > starvation_threshold_s:
               urgency_score += starvation_boost * (waiting_time / starvation_threshold_s)
               
    Final Urgency Score:
        Urgency = (w1 * U_deadline) + (w2 * U_wait) + (w3 * U_cong) + Ageing_Boost
        
    Tie-breaking: (Urgency DESC, arrival_time ASC, packet_id ASC)
    """

    def __init__(
        self,
        w1_deadline: float = 0.45,
        w2_waiting: float = 0.35,
        w3_congestion: float = 0.20,
        starvation_threshold_s: float = 0.60,
        starvation_boost: float = 2.5,
        weights: Optional[Dict[TrafficType, float]] = None
    ):
        super().__init__("AQHS (Proposed)")
        self.w1 = w1_deadline
        self.w2 = w2_waiting
        self.w3 = w3_congestion
        self.starvation_threshold_s = starvation_threshold_s
        self.starvation_boost = starvation_boost
        self.weights = weights or {
            TrafficType.VOICE: 5.0,
            TrafficType.VIDEO: 3.0,
            TrafficType.FILE: 2.0
        }
        self.total_weights = sum(self.weights.values())

    def reset(self) -> None:
        pass

    def update_params(
        self,
        w1: Optional[float] = None,
        w2: Optional[float] = None,
        w3: Optional[float] = None,
        starvation_threshold_s: Optional[float] = None,
        starvation_boost: Optional[float] = None,
        weights: Optional[Dict[TrafficType, float]] = None
    ) -> None:
        if w1 is not None:
            self.w1 = w1
        if w2 is not None:
            self.w2 = w2
        if w3 is not None:
            self.w3 = w3
        if starvation_threshold_s is not None:
            self.starvation_threshold_s = starvation_threshold_s
        if starvation_boost is not None:
            self.starvation_boost = starvation_boost
        if weights is not None:
            self.weights = weights
            self.total_weights = sum(self.weights.values())

    def on_packet_admitted(self, packet: Packet, current_time: float) -> None:
        pass

    def calculate_urgency(
        self,
        packet: Packet,
        current_time: float,
        buffer_occupancy_ratio: float
    ) -> Tuple[float, Dict[str, float]]:
        """Calculate the normalized composite urgency score for a candidate packet."""
        enqueue_time = packet.enqueue_time if packet.enqueue_time is not None else packet.arrival_time
        waiting_time = max(0.0, current_time - enqueue_time)
        target = packet.delay_requirement_s

        # 1. Normalized Deadline Urgency
        if target > 0:
            if waiting_time < target:
                u_deadline = waiting_time / target
            else:
                # Deadline overshoot penalty
                u_deadline = 1.0 + min(1.0, (waiting_time - target) / target)
        else:
            u_deadline = 1.0

        # 2. Weighted Waiting Time Urgency
        norm_weight = self.weights.get(packet.traffic_type, 1.0) / self.total_weights
        u_wait = waiting_time * norm_weight * 2.0  # Normalized reference scaling

        # 3. Congestion Adjustment: Under high buffer pressure, prioritize real-time flows
        # Priority: 1 = Voice, 2 = Video, 3 = File -> Inv_priority = 1/priority
        inv_priority = 1.0 / float(packet.priority)
        u_cong = buffer_occupancy_ratio * inv_priority

        # 4. Anti-Starvation Ageing Mechanism
        # If any packet waits longer than the starvation threshold, boost urgency aggressively
        ageing_boost = 0.0
        if waiting_time >= self.starvation_threshold_s:
            excess = waiting_time - self.starvation_threshold_s
            ageing_boost = self.starvation_boost * (1.0 + excess / self.starvation_threshold_s)

        score = (self.w1 * u_deadline) + (self.w2 * u_wait) + (self.w3 * u_cong) + ageing_boost

        components = {
            "u_deadline": u_deadline,
            "u_wait": u_wait,
            "u_cong": u_cong,
            "ageing_boost": ageing_boost,
            "waiting_time": waiting_time
        }
        return score, components

    def select_next_packet(
        self,
        queues: Dict[TrafficType, deque],
        current_time: float,
        buffer_occupancy_ratio: float = 0.0
    ) -> Optional[Packet]:
        highest_score = -float("inf")
        selected_queue: Optional[deque] = None
        selected_pkt: Optional[Packet] = None

        # Compare head packets across non-empty queues
        for t, q in queues.items():
            if len(q) > 0:
                head = q[0]
                score, _ = self.calculate_urgency(head, current_time, buffer_occupancy_ratio)
                
                if score > highest_score:
                    highest_score = score
                    selected_pkt = head
                    selected_queue = q
                elif math.isclose(score, highest_score, abs_tol=1e-9):
                    # Deterministic tie-breaker: earlier arrival first, then lower packet_id
                    if selected_pkt is not None:
                        if (head.arrival_time, head.packet_id) < (selected_pkt.arrival_time, selected_pkt.packet_id):
                            highest_score = score
                            selected_pkt = head
                            selected_queue = q

        if selected_queue is not None and selected_pkt is not None:
            return selected_queue.popleft()
        return None
