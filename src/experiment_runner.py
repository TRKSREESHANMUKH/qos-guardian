"""Central Experiment Runner for executing benchmarks across all 4 scheduling algorithms."""
from typing import Dict, List, Any, Optional, Tuple
import copy

from .models import Packet, TrafficType
from .traffic_generator import TrafficGenerator, SCENARIO_PRESETS
from .classifier import TrafficClassifier
from .topology import NetworkTopology
from .schedulers import FIFOScheduler, PriorityQueueScheduler, WFQScheduler, AQHSScheduler
from .network_simulator import NetworkSimulator, SimulationResult
from .metrics import MetricsCalculator, OverallMetrics


class ExperimentRunner:
    """Manages reproducible execution of benchmark suites across FIFO, Strict PQ, WFQ, and AQHS."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config

    def create_schedulers(self) -> Dict[str, Any]:
        """Instantiate the 4 schedulers with weights and parameters from config."""
        tc_cfg = self.config.get("traffic_classes", {})
        weights = {
            TrafficType.VOICE: float(tc_cfg.get("VOICE", {}).get("default_weight", 5.0)),
            TrafficType.VIDEO: float(tc_cfg.get("VIDEO", {}).get("default_weight", 3.0)),
            TrafficType.FILE: float(tc_cfg.get("FILE", {}).get("default_weight", 2.0))
        }

        aqhs_cfg = self.config.get("aqhs_parameters", {})
        w1 = float(aqhs_cfg.get("deadline_weight_w1", 0.45))
        w2 = float(aqhs_cfg.get("waiting_weight_w2", 0.35))
        w3 = float(aqhs_cfg.get("congestion_weight_w3", 0.20))
        starve_thresh_s = float(aqhs_cfg.get("starvation_threshold_ms", 600.0)) / 1000.0
        starve_boost = float(aqhs_cfg.get("starvation_boost", 2.5))

        return {
            "FIFO": FIFOScheduler(),
            "Strict Priority": PriorityQueueScheduler(),
            "WFQ": WFQScheduler(weights=weights),
            "AQHS": AQHSScheduler(
                w1_deadline=w1,
                w2_waiting=w2,
                w3_congestion=w3,
                starvation_threshold_s=starve_thresh_s,
                starvation_boost=starve_boost,
                weights=weights
            )
        }

    def run_single(
        self,
        scheduler_name: str,
        workload: List[Packet],
        duration_s: float
    ) -> Tuple[SimulationResult, OverallMetrics]:
        """Run one specific algorithm on the workload trace."""
        schedulers = self.create_schedulers()
        if scheduler_name not in schedulers:
            raise ValueError(f"Unknown scheduler: {scheduler_name}")
        scheduler = schedulers[scheduler_name]

        net_cfg = self.config.get("network", {})
        bw_mbps = float(net_cfg.get("bottleneck_bandwidth_mbps", 10.0))
        prop_ms = float(net_cfg.get("propagation_delay_ms", 10.0))
        capacity = int(net_cfg.get("queue_capacity_packets", 60))

        topology = NetworkTopology(bottleneck_bandwidth_mbps=bw_mbps, propagation_delay_ms=prop_ms)
        classifier = TrafficClassifier(queue_capacity_per_class=capacity)
        sim = NetworkSimulator(topology, classifier, scheduler)

        sim_res = sim.run(workload, duration_s)
        metrics = MetricsCalculator.evaluate(
            scheduler_name=scheduler_name,
            packets=sim_res.all_packets,
            duration_s=duration_s,
            bottleneck_bandwidth_bps=topology.bottleneck_bandwidth_bps,
            runtime_s=sim_res.runtime_s
        )
        return sim_res, metrics

    def run_benchmark(
        self,
        workload: Optional[List[Packet]] = None,
        duration_s: Optional[float] = None,
        seed: Optional[int] = None
    ) -> Dict[str, Any]:
        """Run all 4 scheduling algorithms against the exact same immutable workload.
        
        Guarantees that FIFO, PQ, WFQ, and AQHS are subjected to identical packet arrival sequences.
        """
        sim_cfg = self.config.get("simulation", {})
        if duration_s is None:
            duration_s = float(sim_cfg.get("duration_seconds", 10.0))
        if seed is None:
            seed = int(sim_cfg.get("seed", 42))

        # Generate single immutable workload if not provided
        if workload is None:
            generator = TrafficGenerator(seed=seed)
            workload = generator.generate_trace(self.config, duration_s=duration_s)

        schedulers = self.create_schedulers()
        results: Dict[str, SimulationResult] = {}
        metrics: Dict[str, OverallMetrics] = {}

        net_cfg = self.config.get("network", {})
        bw_mbps = float(net_cfg.get("bottleneck_bandwidth_mbps", 10.0))
        prop_ms = float(net_cfg.get("propagation_delay_ms", 10.0))
        capacity = int(net_cfg.get("queue_capacity_packets", 60))

        topology = NetworkTopology(bottleneck_bandwidth_mbps=bw_mbps, propagation_delay_ms=prop_ms)

        for name, scheduler in schedulers.items():
            classifier = TrafficClassifier(queue_capacity_per_class=capacity)
            sim = NetworkSimulator(topology, classifier, scheduler)
            
            # Pass original workload - simulator makes its own copy internally
            sim_res = sim.run(workload, duration_s)
            res_metrics = MetricsCalculator.evaluate(
                scheduler_name=name,
                packets=sim_res.all_packets,
                duration_s=duration_s,
                bottleneck_bandwidth_bps=topology.bottleneck_bandwidth_bps,
                runtime_s=sim_res.runtime_s
            )
            results[name] = sim_res
            metrics[name] = res_metrics

        return {
            "workload": workload,
            "duration_s": duration_s,
            "seed": seed,
            "results": results,
            "metrics": metrics
        }


# Type alias helper for run_single return
Tuple_SimMetric = Any
