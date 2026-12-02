"""Tests for central experiment runner and identical workload benchmark verification."""
import pytest
from src.experiment_runner import ExperimentRunner
from src.traffic_generator import TrafficGenerator


def test_immutable_workload_across_all_algorithms():
    cfg = {
        "simulation": {"duration_seconds": 3.0, "seed": 42},
        "network": {"bottleneck_bandwidth_mbps": 10.0, "propagation_delay_ms": 10.0, "queue_capacity_packets": 40},
        "traffic_classes": {
            "VOICE": {"rate_packets_per_sec": 30.0, "mean_size_bytes": 160, "size_std_bytes": 20, "priority": 1, "default_weight": 5, "delay_target_ms": 150},
            "VIDEO": {"rate_packets_per_sec": 60.0, "mean_size_bytes": 1000, "size_std_bytes": 100, "priority": 2, "default_weight": 3, "delay_target_ms": 250},
            "FILE": {"rate_packets_per_sec": 30.0, "mean_size_bytes": 1400, "size_std_bytes": 50, "priority": 3, "default_weight": 2, "delay_target_ms": 1000}
        },
        "aqhs_parameters": {
            "deadline_weight_w1": 0.45,
            "waiting_weight_w2": 0.35,
            "congestion_weight_w3": 0.20,
            "starvation_threshold_ms": 600.0,
            "starvation_boost": 2.5
        }
    }

    runner = ExperimentRunner(cfg)
    benchmark_out = runner.run_benchmark(duration_s=3.0, seed=42)

    assert "FIFO" in benchmark_out["results"]
    assert "Strict Priority" in benchmark_out["results"]
    assert "WFQ" in benchmark_out["results"]
    assert "AQHS" in benchmark_out["results"]

    workload = benchmark_out["workload"]
    total_pkts = len(workload)
    assert total_pkts > 0

    # Ensure every algorithm received the exact same total generated packets and IDs
    for name, res in benchmark_out["results"].items():
        assert len(res.all_packets) == total_pkts
        for orig, executed in zip(workload, res.all_packets):
            assert orig.packet_id == executed.packet_id
            assert orig.arrival_time == executed.arrival_time
            assert orig.packet_size_bytes == executed.packet_size_bytes
            assert orig.traffic_type == executed.traffic_type
