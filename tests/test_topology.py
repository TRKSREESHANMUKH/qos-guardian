"""Tests for network topology, propagation delays, and transmission calculation."""
import pytest
from src.topology import NetworkTopology


def test_transmission_time_formula():
    """Verify transmission time obeys (S * 8) / B exactly."""
    # 10 Mbps bottleneck
    topo = NetworkTopology(bottleneck_bandwidth_mbps=10.0, propagation_delay_ms=5.0)
    
    # 125,000 Bytes = 1,000,000 bits. Over 10,000,000 bps -> 0.100 seconds
    tx_time = topo.calculate_transmission_time(125_000)
    assert pytest.approx(tx_time, rel=1e-5) == 0.100

    # 1,250 Bytes = 10,000 bits -> 0.001 seconds (1 ms)
    tx_time_small = topo.calculate_transmission_time(1250)
    assert pytest.approx(tx_time_small, rel=1e-5) == 0.001


def test_topology_update():
    topo = NetworkTopology(bottleneck_bandwidth_mbps=10.0, propagation_delay_ms=10.0)
    topo.update_bottleneck(bandwidth_mbps=20.0, propagation_delay_ms=25.0)
    assert topo.bottleneck_bandwidth_bps == 20_000_000.0
    assert topo.propagation_delay_s == 0.025
    assert topo.links["link_bottleneck"].bandwidth_bps == 20_000_000.0
