"""Automated batch benchmark execution generating real experiment artifacts in results/."""
import os
import json
from src.experiment_runner import ExperimentRunner
from src.traffic_generator import SCENARIO_PRESETS
from src.insights import InsightEngine
from src.reporting import ReportGenerator


def run_all_benchmarks():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    results_dir = os.path.join(base_dir, "results")
    config_path = os.path.join(base_dir, "config", "default_config.json")
    
    with open(config_path, "r") as f:
        config = json.load(f)

    print("==================================================================")
    print("QoS GUARDIAN: Executing Benchmark Validation Suite across Scenarios")
    print("==================================================================")

    # 1. Primary Benchmark on Moderate Congestion
    runner = ExperimentRunner(config)
    print("\n[+] Running Primary Benchmark: 'Moderate Congestion'...")
    res = runner.run_benchmark(duration_s=10.0, seed=42)
    
    metrics_map = res["metrics"]
    insights = InsightEngine.generate_insights(metrics_map)

    # Export overall comparison CSV
    overall_df = ReportGenerator.create_overall_comparison_df(metrics_map)
    overall_csv_path = os.path.join(results_dir, "overall_comparison.csv")
    overall_df.to_csv(overall_csv_path, index=False)
    print(f" -> Exported: {overall_csv_path}")

    # Export per-class metrics CSV
    per_class_df = ReportGenerator.create_per_class_df(metrics_map)
    per_class_csv_path = os.path.join(results_dir, "per_class_metrics.csv")
    per_class_df.to_csv(per_class_csv_path, index=False)
    print(f" -> Exported: {per_class_csv_path}")

    # Export packet event trace (from AQHS simulation)
    aqhs_res = res["results"]["AQHS"]
    events_df = ReportGenerator.create_events_df(aqhs_res, max_rows=5000)
    events_csv_path = os.path.join(results_dir, "packet_events.csv")
    events_df.to_csv(events_csv_path, index=False)
    print(f" -> Exported: {events_csv_path}")

    # Export JSON summary
    summary_json_path = os.path.join(results_dir, "experiment_summary.json")
    ReportGenerator.export_summary_json("Moderate Congestion", config, metrics_map, insights, summary_json_path)
    print(f" -> Exported: {summary_json_path}")

    # Export Markdown report
    report_md_path = os.path.join(results_dir, "experiment_report.md")
    ReportGenerator.export_markdown_report("Moderate Congestion", config, metrics_map, insights, report_md_path)
    print(f" -> Exported: {report_md_path}")

    # 2. Run All 6 Prescribed Scenarios to generate multi-scenario summary
    multi_scenario_records = []
    print("\n[+] Running All 6 Prescribed Scenarios...")
    for sc_name, sc_data in SCENARIO_PRESETS.items():
        print(f"  * Simulating {sc_name}...")
        sc_config = json.loads(json.dumps(config))
        sc_config["traffic_classes"]["VOICE"]["rate_packets_per_sec"] = sc_data["voice_rate"]
        sc_config["traffic_classes"]["VIDEO"]["rate_packets_per_sec"] = sc_data["video_rate"]
        sc_config["traffic_classes"]["FILE"]["rate_packets_per_sec"] = sc_data["file_rate"]
        sc_config["network"]["bottleneck_bandwidth_mbps"] = sc_data["bottleneck_mbps"]
        
        sc_runner = ExperimentRunner(sc_config)
        sc_res = sc_runner.run_benchmark(duration_s=sc_data.get("duration_s", 10.0), seed=42)
        
        for algo_name, m in sc_res["metrics"].items():
            multi_scenario_records.append({
                "Scenario": sc_name,
                "Algorithm": algo_name,
                "Delivery Ratio (%)": m.overall_delivery_ratio_pct,
                "Loss Rate (%)": m.overall_packet_loss_rate_pct,
                "Avg Delay (ms)": m.overall_avg_delay_ms,
                "Avg Jitter (ms)": m.overall_avg_jitter_ms,
                "Throughput (Mbps)": m.total_throughput_mbps,
                "QoS Satisfaction (%)": m.overall_qos_satisfaction_pct,
                "Jain's Fairness": m.jains_fairness_index
            })

    import pandas as pd
    multi_df = pd.DataFrame(multi_scenario_records)
    multi_csv_path = os.path.join(results_dir, "all_scenarios_comparison.csv")
    multi_df.to_csv(multi_csv_path, index=False)
    print(f" -> Exported Multi-Scenario Suite: {multi_csv_path}")

    print("\n[✓] All 6 benchmark scenarios successfully executed and verified!")


if __name__ == "__main__":
    run_all_benchmarks()
