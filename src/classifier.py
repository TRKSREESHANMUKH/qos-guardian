"""QoS Traffic Classifier and Multi-Queue manager."""
from typing import Dict, List, Optional
from collections import deque
from .models import Packet, TrafficType, DropReason


class TrafficClassifier:
    """Inspects packets, classifies them into QoS classes, and manages admission control and queue buffers."""

    def __init__(self, queue_capacity_per_class: int = 60, shared_buffer: bool = False):
        self.capacity_per_class = queue_capacity_per_class
        self.shared_buffer = shared_buffer
        
        # Logical queue buffers
        self.queues: Dict[TrafficType, deque] = {
            TrafficType.VOICE: deque(),
            TrafficType.VIDEO: deque(),
            TrafficType.FILE: deque()
        }

        # Accounting and statistics per class
        self.stats: Dict[TrafficType, Dict[str, int]] = {
            t: {
                "generated": 0,
                "admitted": 0,
                "dropped": 0,
                "transmitted": 0,
                "max_length": 0
            } for t in TrafficType
        }

    def reset(self) -> None:
        """Reset all queues and counters."""
        for t in TrafficType:
            self.queues[t].clear()
            self.stats[t] = {
                "generated": 0,
                "admitted": 0,
                "dropped": 0,
                "transmitted": 0,
                "max_length": 0
            }

    def classify_and_admit(self, packet: Packet, current_time: float) -> bool:
        """Classify packet and apply queue admission control.
        
        Returns True if admitted, False if dropped due to buffer overflow.
        """
        t = packet.traffic_type
        self.stats[t]["generated"] += 1

        # Check buffer capacity
        current_len = len(self.queues[t])
        if self.shared_buffer:
            total_len = sum(len(q) for q in self.queues.values())
            is_full = total_len >= (self.capacity_per_class * 3)
        else:
            is_full = current_len >= self.capacity_per_class

        if is_full:
            # Buffer overflow: tail drop
            packet.mark_dropped(current_time, DropReason.QUEUE_OVERFLOW)
            self.stats[t]["dropped"] += 1
            return False

        # Admitted to logical queue
        packet.mark_enqueued(current_time)
        self.queues[t].append(packet)
        self.stats[t]["admitted"] += 1

        new_len = len(self.queues[t])
        if new_len > self.stats[t]["max_length"]:
            self.stats[t]["max_length"] = new_len

        return True

    def get_queue_lengths(self) -> Dict[str, int]:
        """Return snapshot of current queue lengths."""
        return {
            TrafficType.VOICE.value: len(self.queues[TrafficType.VOICE]),
            TrafficType.VIDEO.value: len(self.queues[TrafficType.VIDEO]),
            TrafficType.FILE.value: len(self.queues[TrafficType.FILE])
        }

    def get_total_backlog(self) -> int:
        """Return total number of packets currently queued across all classes."""
        return sum(len(q) for q in self.queues.values())

    def is_empty(self) -> bool:
        """Check if all queues are currently empty."""
        return self.get_total_backlog() == 0
