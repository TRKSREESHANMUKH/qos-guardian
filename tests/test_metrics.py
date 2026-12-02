"""Tests for metrics calculations, jitter model, and Jain's fairness index."""
import pytest
from src.metrics import MetricsCalculator
from src.models import Packet, TrafficType, DeliveryStatus


def test_jitter_calculation():
    # Construct 3 packets with delays: 50ms, 70ms, 40ms
    p1 = Packet(1, "s", "d", TrafficType.VOICE, 100, 0.0, 1, 5, 0.15)
    p1.departure_time = 0.050
    p1.end_to_end_delay = 0.050  # 50 ms

    p2 = Packet(2, "s", "d", TrafficType.VOICE, 100, 0.1, 1, 5, 0.15)
    p2.departure_time = 0.170
    p2.end_to_end_delay = 0.070  # 70 ms (diff1 = |70 - 50| = 20ms)

    p3 = Packet(3, "s", "d", TrafficType.VOICE, 100, 0.2, 1, 5, 0.15)
    p3.departure_time = 0.240
    p3.end_to_end_delay = 0.040  # 40 ms (diff2 = |40 - 70| = 30ms)

    jitter = MetricsCalculator.calculate_jitter([p1, p2, p3])
    # Average of 20ms and 30ms is 25.0ms
    assert pytest.approx(jitter, rel=1e-4) == 25.0


def test_jains_fairness_index():
    # 3 equal shares -> perfect fairness = 1.0
    f_equal = MetricsCalculator.calculate_jains_fairness([1000.0, 1000.0, 1000.0])
    assert pytest.approx(f_equal, rel=1e-4) == 1.0

    # 1 flow gets everything, 2 get 0 -> 1/3 = ~0.3333
    f_monopoly = MetricsCalculator.calculate_jains_fairness([1000.0, 0.0, 0.0])
    assert pytest.approx(f_monopoly, rel=1e-4) == 0.3333

    # Zero denominators handling
    f_zero = MetricsCalculator.calculate_jains_fairness([0.0, 0.0])
    assert f_zero == 1.0

    empty = MetricsCalculator.calculate_jains_fairness([])
    assert empty == 1.0


def test_qos_satisfaction_rate():
    # 2 voice packets: 1 meets 150ms deadline (delay 100ms), 1 exceeds deadline (delay 200ms)
    p1 = Packet(1, "s", "d", TrafficType.VOICE, 100, 0.0, 1, 5, 0.150)
    p1.delivery_status = DeliveryStatus.DELIVERED
    p1.arrival_time = 0.0
    p1.departure_time = 0.100
    p1.end_to_end_delay = 0.100
    p1.enqueue_time = 0.0

    p2 = Packet(2, "s", "d", TrafficType.VOICE, 100, 0.0, 1, 5, 0.150)
    p2.delivery_status = DeliveryStatus.DELIVERED
    p2.arrival_time = 0.0
    p2.departure_time = 0.200
    p2.end_to_end_delay = 0.200
    p2.enqueue_time = 0.0

    metrics = MetricsCalculator.evaluate(
        scheduler_name="Test",
        packets=[p1, p2],
        duration_s=1.0,
        bottleneck_bandwidth_bps=10_000_000.0
    )
    # 1 out of 2 satisfied = 50.0%
    assert metrics.per_class["VOICE"].qos_satisfaction_rate_pct == 50.0
