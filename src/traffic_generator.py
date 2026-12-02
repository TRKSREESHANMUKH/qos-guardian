"""Seeded reproducible traffic generation for QoS Guardian."""
from dataclasses import dataclass
from typing import List, Dict, Any
import numpy as np

from .models import Packet, TrafficType, DeliveryStatus, DropReason


@dataclass
class TrafficProfile:
    """Configuration profile for a single traffic class generator."""
    traffic_type: TrafficType
    source_node: str
    destination_node: str
    rate_packets_per_sec: float
    mean_size_bytes: int
    size_std_bytes: int
    min_size_bytes: int
    max_size_bytes: int
    priority: int
    weight: float
    delay_target_s: float


# Default Presets for the 6 Prescribed Scenarios
SCENARIO_PRESETS: Dict[str, Dict[str, Any]] = {
    "Normal Load": {
        "description": "Standard mixed traffic operating below bottleneck link saturation (~60% load).",
        "voice_rate": 40.0,
        "video_rate": 150.0,
        "file_rate": 50.0,
        "bottleneck_mbps": 10.0,
        "duration_s": 10.0
    },
    "Moderate Congestion": {
        "description": "Traffic approaching link capacity (~95-105% load), queues begin to form.",
        "voice_rate": 50.0,
        "video_rate": 300.0,
        "file_rate": 120.0,
        "bottleneck_mbps": 10.0,
        "duration_s": 10.0
    },
    "Heavy Congestion": {
        "description": "Severe network congestion (~150% load). Sustained queue build-up and packet drops occur.",
        "voice_rate": 70.0,
        "video_rate": 500.0,
        "file_rate": 250.0,
        "bottleneck_mbps": 10.0,
        "duration_s": 10.0
    },
    "Voice Burst": {
        "description": "Sudden surge in real-time voice packets testing delay guarantee and jitter resilience.",
        "voice_rate": 200.0,
        "video_rate": 200.0,
        "file_rate": 80.0,
        "bottleneck_mbps": 10.0,
        "duration_s": 10.0
    },
    "Video Burst": {
        "description": "High-bandwidth video streaming spike testing buffer dynamics and fairness to data flows.",
        "voice_rate": 40.0,
        "video_rate": 600.0,
        "file_rate": 80.0,
        "bottleneck_mbps": 10.0,
        "duration_s": 10.0
    },
    "Sustained High-Priority Load": {
        "description": "Continuous high-priority voice & video traffic designed to reveal lower-priority starvation in Strict PQ.",
        "voice_rate": 150.0,
        "video_rate": 450.0,
        "file_rate": 150.0,
        "bottleneck_mbps": 8.0,
        "duration_s": 10.0
    }
}


class TrafficGenerator:
    """Generates immutable packet traces using Poisson arrival processes and bounded normal packet sizes."""

    def __init__(self, seed: int = 42):
        self.seed = seed
        self.rng = np.random.default_rng(seed)

    def generate_class_packets(
        self,
        profile: TrafficProfile,
        duration_s: float,
        start_id: int
    ) -> List[Packet]:
        """Generate packet sequence for a specific traffic class over the duration."""
        packets: List[Packet] = []
        if profile.rate_packets_per_sec <= 0:
            return packets

        current_time = 0.0
        pid = start_id

        # Poisson process inter-arrival times: Exp(lambda) where lambda = rate
        while current_time < duration_s:
            inter_arrival = self.rng.exponential(1.0 / profile.rate_packets_per_sec)
            current_time += inter_arrival
            if current_time >= duration_s:
                break

            # Packet size: Bounded Gaussian distribution
            raw_size = self.rng.normal(profile.mean_size_bytes, profile.size_std_bytes)
            packet_size = int(np.clip(raw_size, profile.min_size_bytes, profile.max_size_bytes))

            packet = Packet(
                packet_id=pid,
                source=profile.source_node,
                destination=profile.destination_node,
                traffic_type=profile.traffic_type,
                packet_size_bytes=packet_size,
                arrival_time=round(float(current_time), 6),
                priority=profile.priority,
                weight=profile.weight,
                delay_requirement_s=profile.delay_target_s,
                delivery_status=DeliveryStatus.PENDING,
                drop_reason=DropReason.NONE
            )
            packets.append(packet)
            pid += 1

        return packets

    def generate_trace(
        self,
        config: Dict[str, Any],
        duration_s: float = 10.0
    ) -> List[Packet]:
        """Generate a complete combined packet workload trace, sorted deterministically by arrival time.
        
        The returned trace is strictly reproducible given the seed and configuration.
        """
        # Reset RNG with fixed seed to guarantee immutability
        self.rng = np.random.default_rng(self.seed)
        
        tc_cfg = config.get("traffic_classes", {})
        
        # Build profiles for each traffic class
        voice_cfg = tc_cfg.get("VOICE", {})
        video_cfg = tc_cfg.get("VIDEO", {})
        file_cfg = tc_cfg.get("FILE", {})

        voice_profile = TrafficProfile(
            traffic_type=TrafficType.VOICE,
            source_node="Voice Client",
            destination_node="Destination Server",
            rate_packets_per_sec=voice_cfg.get("rate_packets_per_sec", 50.0),
            mean_size_bytes=voice_cfg.get("mean_size_bytes", 160),
            size_std_bytes=voice_cfg.get("size_std_bytes", 20),
            min_size_bytes=voice_cfg.get("min_size_bytes", 64),
            max_size_bytes=voice_cfg.get("max_size_bytes", 250),
            priority=voice_cfg.get("priority", 1),
            weight=voice_cfg.get("default_weight", 5.0),
            delay_target_s=voice_cfg.get("delay_target_ms", 150.0) / 1000.0
        )

        video_profile = TrafficProfile(
            traffic_type=TrafficType.VIDEO,
            source_node="Video Client",
            destination_node="Destination Server",
            rate_packets_per_sec=video_cfg.get("rate_packets_per_sec", 300.0),
            mean_size_bytes=video_cfg.get("mean_size_bytes", 1000),
            size_std_bytes=video_cfg.get("size_std_bytes", 200),
            min_size_bytes=video_cfg.get("min_size_bytes", 400),
            max_size_bytes=video_cfg.get("max_size_bytes", 1500),
            priority=video_cfg.get("priority", 2),
            weight=video_cfg.get("default_weight", 3.0),
            delay_target_s=video_cfg.get("delay_target_ms", 250.0) / 1000.0
        )

        file_profile = TrafficProfile(
            traffic_type=TrafficType.FILE,
            source_node="File Transfer Client",
            destination_node="Destination Server",
            rate_packets_per_sec=file_cfg.get("rate_packets_per_sec", 120.0),
            mean_size_bytes=file_cfg.get("mean_size_bytes", 1400),
            size_std_bytes=file_cfg.get("size_std_bytes", 100),
            min_size_bytes=file_cfg.get("min_size_bytes", 800),
            max_size_bytes=file_cfg.get("max_size_bytes", 1500),
            priority=file_cfg.get("priority", 3),
            weight=file_cfg.get("default_weight", 2.0),
            delay_target_s=file_cfg.get("delay_target_ms", 1000.0) / 1000.0
        )

        # Generate each class deterministically
        voice_pkts = self.generate_class_packets(voice_profile, duration_s, start_id=100000)
        video_pkts = self.generate_class_packets(video_profile, duration_s, start_id=200000)
        file_pkts = self.generate_class_packets(file_profile, duration_s, start_id=300000)

        # Merge and sort chronologically by arrival time, tie-breaking by packet_id
        all_packets = voice_pkts + video_pkts + file_pkts
        all_packets.sort(key=lambda p: (p.arrival_time, p.packet_id))

        # Re-number packet IDs sequentially from 1 to N for clean presentation
        final_trace: List[Packet] = []
        for idx, p in enumerate(all_packets, start=1):
            p.packet_id = idx
            final_trace.append(p)

        return final_trace
