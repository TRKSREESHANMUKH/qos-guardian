"""Reporting and export utilities for benchmark outputs (CSV, JSON, Markdown)."""
import os
import json
import pandas as pd
from typing import Dict, List, Any
from .metrics import OverallMetrics
from .network_simulator import SimulationResult


class ReportGenerator:
    """Exports structured simulation metrics and packet event traces to CSV, JSON, and Markdown formats."""

    @classmethod
    def create_overall_comparison_df(cls, metrics_map: Dict[str, OverallMetrics]) -> pd.DataFrame:
        """Create a consolidated summary DataFrame across all evaluated algorithms."""
        rows = []
        for name, m in metrics_map.items():
            rows.append({
                "Algorithm": name,
                "Duration (s)": m.duration_s,
                "Total Generated": m.total_generated,
                "Total Delivered": m.total_delivered,
                "Total Dropped": m.total_dropped,
                "Delivery Ratio (%)": m.overall_delivery_ratio_pct,
                "Loss Rate (%)": m.overall_packet_loss_rate_pct,
                "Avg Delay (ms)": m.overall_avg_delay_ms,
                "P95 Delay (ms)": m.overall_p95_delay_ms,
                "Avg Wait (ms)": m.overall_avg_wait_time_ms,
                "Avg Jitter (ms)": m.overall_avg_jitter_ms,
                "Throughput (Mbps)": m.total_throughput_mbps,
                "Bandwidth Util (%)": m.bandwidth_utilisation_pct,
                "QoS Satisfaction (%)": m.overall_qos_satisfaction_pct,
                "Jain's Fairness": m.jains_fairness_index,
                "Sim Runtime (s)": m.runtime_s
            })
        return pd.DataFrame(rows)

    @classmethod
    def create_per_class_df(cls, metrics_map: Dict[str, OverallMetrics]) -> pd.DataFrame:
        """Create a detailed breakdown DataFrame grouped by algorithm and traffic class."""
        rows = []
        for name, m in metrics_map.items():
            per_class_dict = m.per_class if hasattr(m, "per_class") else m.get("per_class", {})
            for t_class, cm in per_class_dict.items():
                if hasattr(cm, "generated_packets"):
                    gen = cm.generated_packets
                    deliv = cm.delivered_packets
                    drop = cm.dropped_packets
                    unfin = cm.unfinished_packets
                    pdr = cm.packet_delivery_ratio_pct
                    loss = cm.packet_loss_rate_pct
                    delay = cm.avg_end_to_end_delay_ms
                    p95 = cm.p95_end_to_end_delay_ms
                    wait = cm.avg_queue_wait_time_ms
                    jitter = cm.avg_jitter_ms
                    tput = cm.throughput_mbps
                    qos = cm.qos_satisfaction_rate_pct
                else:
                    gen = cm.get("generated_packets", 0)
                    deliv = cm.get("delivered_packets", 0)
                    drop = cm.get("dropped_packets", 0)
                    unfin = cm.get("unfinished_packets", 0)
                    pdr = cm.get("packet_delivery_ratio_pct", 0.0)
                    loss = cm.get("packet_loss_rate_pct", 0.0)
                    delay = cm.get("avg_end_to_end_delay_ms", 0.0)
                    p95 = cm.get("p95_end_to_end_delay_ms", 0.0)
                    wait = cm.get("avg_queue_wait_time_ms", 0.0)
                    jitter = cm.get("avg_jitter_ms", 0.0)
                    tput = cm.get("throughput_mbps", 0.0)
                    qos = cm.get("qos_satisfaction_rate_pct", 0.0)

                rows.append({
                    "Algorithm": name,
                    "Traffic Class": t_class,
                    "Generated": gen,
                    "Delivered": deliv,
                    "Dropped": drop,
                    "Unfinished": unfin,
                    "Delivery Ratio (%)": pdr,
                    "Loss Rate (%)": loss,
                    "Avg Delay (ms)": delay,
                    "P95 Delay (ms)": p95,
                    "Avg Wait (ms)": wait,
                    "Jitter (ms)": jitter,
                    "Throughput (Mbps)": tput,
                    "QoS Satisfaction (%)": qos
                })
        return pd.DataFrame(rows)

    @classmethod
    def create_events_df(cls, sim_result: SimulationResult, max_rows: int = 10000) -> pd.DataFrame:
        """Export simulation event trace to DataFrame."""
        rows = []
        for evt in sim_result.events_log[:max_rows]:
            rows.append({
                "Timestamp (s)": evt.timestamp,
                "Packet ID": evt.packet_id,
                "Traffic Class": evt.traffic_type.value,
                "Event Type": evt.event_type,
                "Size (Bytes)": evt.packet_size_bytes,
                "Voice Queue": evt.queue_lengths.get("VOICE", 0),
                "Video Queue": evt.queue_lengths.get("VIDEO", 0),
                "File Queue": evt.queue_lengths.get("FILE", 0),
                "Details": evt.details
            })
        return pd.DataFrame(rows)

    @classmethod
    def export_summary_json(
        cls,
        scenario_name: str,
        config: Dict[str, Any],
        metrics_map: Dict[str, OverallMetrics],
        insights: List[Dict[str, str]],
        output_path: str
    ) -> None:
        """Save structured JSON representation of the experiment."""
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        data = {
            "scenario": scenario_name,
            "config": config,
            "overall_metrics": {name: (vars(m).copy() if hasattr(m, "__dict__") else dict(m)) for name, m in metrics_map.items()},
            "insights": insights
        }
        for algo_dict in data["overall_metrics"].values():
            if "per_class" in algo_dict and isinstance(algo_dict["per_class"], dict):
                algo_dict["per_class"] = {
                    k: (vars(v) if hasattr(v, "__dict__") else v)
                    for k, v in algo_dict["per_class"].items()
                }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @staticmethod
    def _df_to_markdown_table(df: pd.DataFrame) -> str:
        """Convert a pandas DataFrame to standard GitHub-Flavored Markdown table without tabulate."""
        headers = list(df.columns)
        header_line = "| " + " | ".join(str(h) for h in headers) + " |"
        sep_line = "| " + " | ".join("---" for _ in headers) + " |"
        row_lines = []
        for _, row in df.iterrows():
            row_lines.append("| " + " | ".join(str(val) for val in row.values) + " |")
        return "\n".join([header_line, sep_line] + row_lines)

    @classmethod
    def export_markdown_report(
        cls,
        scenario_name: str,
        config: Dict[str, Any],
        metrics_map: Dict[str, OverallMetrics],
        insights: List[Dict[str, str]],
        output_path: str
    ) -> str:
        """Generate a complete academic markdown report."""
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        overall_df = cls.create_overall_comparison_df(metrics_map)
        per_class_df = cls.create_per_class_df(metrics_map)

        lines = [
            f"# QoS GUARDIAN: Experimental Evaluation Report",
            f"**Scenario:** {scenario_name}  ",
            f"**Bottleneck Bandwidth:** {config.get('network', {}).get('bottleneck_bandwidth_mbps', 10.0)} Mbps  ",
            f"**Queue Capacity:** {config.get('network', {}).get('queue_capacity_packets', 60)} packets per class  ",
            f"**Simulation Duration:** {config.get('simulation', {}).get('duration_seconds', 10.0)} s  ",
            f"**Random Seed:** {config.get('simulation', {}).get('seed', 42)}  ",
            "",
            "## 1. Overall Algorithm Benchmark",
            "",
            cls._df_to_markdown_table(overall_df),
            "",
            "## 2. Per-Class QoS Breakdown",
            "",
            cls._df_to_markdown_table(per_class_df),
            "",
            "## 3. Data-Driven Insights & Findings",
            ""
        ]

        for ins in insights:
            lines.append(f"- **[{ins.get('category', 'Finding')}]**: {ins.get('text', '')}")

        lines.extend([
            "",
            "## 4. Evaluation Methodology & Ground Rules",
            "- **Fairness Guarantee:** All 4 schedulers were evaluated against the identical immutable workload trace.",
            "- **Units:** Delays and jitter in milliseconds (ms), throughput in Megabits per second (Mbps).",
            "- **QoS Satisfaction Definition:** Ratio of delivered packets satisfying their traffic class delay budget (Voice <= 150ms, Video <= 250ms, File <= 1000ms).",
            "- **Jitter Definition:** Mean absolute inter-packet arrival delay difference among consecutively delivered class packets.",
            "- **Starvation Protection:** AQHS applies adaptive ageing to prevent background flows from being locked out during sustained high-priority traffic.",
            ""
        ])

        report_md = "\n".join(lines)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report_md)
        return report_md
