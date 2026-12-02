"""Tests for discrete-event simulator engine and packet lifecycle accounting."""
import pytest
from src.topology import NetworkTopology
from src.classifier import TrafficClassifier
from src.schedulers import FIFOScheduler
from src.network_simulator import NetworkSimulator
from src.models import Packet, TrafficType, DeliveryStatus


def test_simulation_accounting_and_delivery():
    topo = NetworkTopology(bottleneck_bandwidth_mbps=10.0, propagation_delay_ms=2.0)
    classifier = TrafficClassifier(queue_capacity_per_class=10)
    scheduler = FIFOScheduler()
    sim = NetworkSimulator(topo, classifier, scheduler)

    # 3 packets arriving in succession
    pkts = [
        Packet(1, "src", "dst", TrafficType.VOICE, 250, 0.1, 1, 5.0, 0.150),
        Packet(2, "src", "dst", TrafficType.VIDEO, 1000, 0.1001, 2, 3.0, 0.250),
        Packet(3, "src", "dst", TrafficType.FILE, 1250, 0.1002, 3, 2.0, 1.0)
    ]

    res = sim.run(pkts, duration_s=1.0)
    delivered = [p for p in res.all_packets if p.delivery_status == DeliveryStatus.DELIVERED]
    assert len(delivered) == 3
    
    # Check end-to-end delay components
    for p in delivered:
        assert p.queue_wait_time is not None and p.queue_wait_time >= 0.0
        assert p.transmission_time is not None and p.transmission_time > 0.0
        assert p.propagation_delay is not None and p.propagation_delay == 0.002
        assert p.end_to_end_delay is not None
        assert p.end_to_end_delay >= (p.transmission_time + p.propagation_delay)


def test_simulation_cutoff_and_unfinished():
    topo = NetworkTopology(bottleneck_bandwidth_mbps=1.0, propagation_delay_ms=10.0)
    classifier = TrafficClassifier(queue_capacity_per_class=10)
    scheduler = FIFOScheduler()
    sim = NetworkSimulator(topo, classifier, scheduler)

    # Packet arriving at 0.95s with 1 second transmission time (125,000 bytes at 1 Mbps)
    pkts = [
        Packet(1, "src", "dst", TrafficType.FILE, 125_000, 0.95, 3, 2.0, 1.0)
    ]

    # Duration is 1.0s -> transmission will NOT finish in time
    res = sim.run(pkts, duration_s=1.0)
    assert res.all_packets[0].delivery_status == DeliveryStatus.UNFINISHED
