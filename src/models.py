"""Packet and Traffic data models for QoS Guardian."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class TrafficType(str, Enum):
    """Traffic classes supported in QoS Guardian."""
    VOICE = "VOICE"
    VIDEO = "VIDEO"
    FILE = "FILE"


class DeliveryStatus(str, Enum):
    """Delivery status of a packet."""
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    TRANSMITTING = "TRANSMITTING"
    DELIVERED = "DELIVERED"
    DROPPED = "DROPPED"
    UNFINISHED = "UNFINISHED"


class DropReason(str, Enum):
    """Reason for packet drop."""
    NONE = "NONE"
    QUEUE_OVERFLOW = "QUEUE_OVERFLOW"
    SIMULATION_END = "SIMULATION_END"


@dataclass
class Packet:
    """Packet data model representing a simulated network packet.
    
    All time units are stored internally in SECONDS.
    All size units are stored in BYTES.
    """
    packet_id: int
    source: str
    destination: str
    traffic_type: TrafficType
    packet_size_bytes: int
    arrival_time: float
    
    # QoS metadata
    priority: int  # 1 = Highest, 2 = Medium, 3 = Lowest
    weight: float  # For fair queueing / weighting
    delay_requirement_s: float  # Target maximum delay in seconds
    
    # State tracking
    enqueue_time: Optional[float] = None
    transmission_start_time: Optional[float] = None
    departure_time: Optional[float] = None
    delivery_status: DeliveryStatus = DeliveryStatus.PENDING
    drop_reason: DropReason = DropReason.NONE
    
    # Calculated delay components in seconds
    queue_wait_time: Optional[float] = None
    transmission_time: Optional[float] = None
    propagation_delay: Optional[float] = None
    end_to_end_delay: Optional[float] = None

    def mark_enqueued(self, current_time: float) -> None:
        """Record when the packet was admitted to a queue."""
        self.enqueue_time = current_time
        self.delivery_status = DeliveryStatus.QUEUED

    def mark_dropped(self, current_time: float, reason: DropReason = DropReason.QUEUE_OVERFLOW) -> None:
        """Record packet drop event."""
        self.delivery_status = DeliveryStatus.DROPPED
        self.drop_reason = reason
        if self.enqueue_time is not None:
            self.queue_wait_time = current_time - self.enqueue_time

    def mark_transmission_started(self, current_time: float, tx_time: float, prop_delay: float) -> None:
        """Record start of transmission across the bottleneck link."""
        self.transmission_start_time = current_time
        self.transmission_time = tx_time
        self.propagation_delay = prop_delay
        if self.enqueue_time is not None:
            self.queue_wait_time = current_time - self.enqueue_time
        else:
            self.queue_wait_time = 0.0
        self.delivery_status = DeliveryStatus.TRANSMITTING

    def mark_delivered(self, current_time: float) -> None:
        """Record successful arrival at the destination node."""
        self.departure_time = current_time
        self.delivery_status = DeliveryStatus.DELIVERED
        self.end_to_end_delay = self.departure_time - self.arrival_time

    def is_qos_satisfied(self) -> bool:
        """Check if delivered packet met its delay requirement."""
        if self.delivery_status != DeliveryStatus.DELIVERED or self.end_to_end_delay is None:
            return False
        return self.end_to_end_delay <= self.delay_requirement_s

    def copy(self) -> 'Packet':
        """Create a clean copy of the packet reset to pre-simulation state for fair benchmarking."""
        return Packet(
            packet_id=self.packet_id,
            source=self.source,
            destination=self.destination,
            traffic_type=self.traffic_type,
            packet_size_bytes=self.packet_size_bytes,
            arrival_time=self.arrival_time,
            priority=self.priority,
            weight=self.weight,
            delay_requirement_s=self.delay_requirement_s,
            enqueue_time=None,
            transmission_start_time=None,
            departure_time=None,
            delivery_status=DeliveryStatus.PENDING,
            drop_reason=DropReason.NONE,
            queue_wait_time=None,
            transmission_time=None,
            propagation_delay=None,
            end_to_end_delay=None
        )


@dataclass
class PacketEvent:
    """Record of an atomic event in the packet life-cycle for audit and playback."""
    timestamp: float
    packet_id: int
    traffic_type: TrafficType
    event_type: str  # ARRIVAL, ENQUEUE, DROP, SCHEDULE, TRANSMIT_START, DELIVER
    packet_size_bytes: int
    queue_lengths: dict  # Snapshot of queue occupancy at event time
    details: str = ""
