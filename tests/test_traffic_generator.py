"""Tests for reproducible seeded traffic generation."""
import pytest
from src.traffic_generator import TrafficGenerator, TrafficProfile
from src.models import TrafficType, DeliveryStatus


def test_traffic_generation_reproducibility():
    """Verify that two generators with the identical seed produce bitwise identical packet traces."""
    cfg = {
        "traffic_classes": {
            "VOICE": {"rate_packets_per_sec": 30.0, "mean_size_bytes": 160, "size_std_bytes": 20, "priority": 1, "default_weight": 5, "delay_target_ms": 150},
            "VIDEO": {"rate_packets_per_sec": 100.0, "mean_size_bytes": 1000, "size_std_bytes": 200, "priority": 2, "default_weight": 3, "delay_target_ms": 250},
            "FILE": {"rate_packets_per_sec": 40.0, "mean_size_bytes": 1400, "size_std_bytes": 100, "priority": 3, "default_weight": 2, "delay_target_ms": 1000}
        }
    }
    gen1 = TrafficGenerator(seed=123)
    trace1 = gen1.generate_trace(cfg, duration_s=5.0)

    gen2 = TrafficGenerator(seed=123)
    trace2 = gen2.generate_trace(cfg, duration_s=5.0)

    assert len(trace1) == len(trace2)
    assert len(trace1) > 0
    for p1, p2 in zip(trace1, trace2):
        assert p1.packet_id == p2.packet_id
        assert p1.arrival_time == p2.arrival_time
        assert p1.packet_size_bytes == p2.packet_size_bytes
        assert p1.traffic_type == p2.traffic_type


def test_packet_size_bounds():
    """Verify generated packet sizes obey bounded limits."""
    cfg = {
        "traffic_classes": {
            "VOICE": {"rate_packets_per_sec": 50.0, "mean_size_bytes": 160, "size_std_bytes": 50, "min_size_bytes": 64, "max_size_bytes": 250, "priority": 1, "default_weight": 5, "delay_target_ms": 150},
            "VIDEO": {"rate_packets_per_sec": 0.0},
            "FILE": {"rate_packets_per_sec": 0.0}
        }
    }
    gen = TrafficGenerator(seed=999)
    trace = gen.generate_trace(cfg, duration_s=5.0)
    assert len(trace) > 0
    for p in trace:
        assert 64 <= p.packet_size_bytes <= 250


def test_chronological_ordering():
    """Verify trace is strictly sorted by arrival time."""
    cfg = {
        "traffic_classes": {
            "VOICE": {"rate_packets_per_sec": 40.0},
            "VIDEO": {"rate_packets_per_sec": 80.0},
            "FILE": {"rate_packets_per_sec": 30.0}
        }
    }
    gen = TrafficGenerator(seed=42)
    trace = gen.generate_trace(cfg, duration_s=3.0)
    for i in range(len(trace) - 1):
        assert trace[i].arrival_time <= trace[i+1].arrival_time
