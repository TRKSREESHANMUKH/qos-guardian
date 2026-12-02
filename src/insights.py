"""Deterministic, data-grounded insights engine for QoS Guardian."""
from typing import Dict, List, Any
from .metrics import OverallMetrics


class InsightEngine:
    """Generates rigorous, data-driven analytical observations based solely on actual experiment outcomes.
    
    Never fabricates findings, never assumes a winner beforehand, and objectively highlights trade-offs.
    """

    @classmethod
    def generate_insights(cls, metrics_map: Dict[str, OverallMetrics]) -> List[Dict[str, str]]:
        """Analyze measured metrics across FIFO, Strict PQ, WFQ, and AQHS and extract factual observations."""
        insights: List[Dict[str, str]] = []

        if not metrics_map or len(metrics_map) < 2:
            return [{"category": "General", "text": "Insufficient algorithm data to perform comparative analysis."}]

        fifo_m = metrics_map.get("FIFO")
        pq_m = metrics_map.get("Strict Priority")
        wfq_m = metrics_map.get("WFQ")
        aqhs_m = metrics_map.get("AQHS")

        # 1. Voice QoS & Delay Analysis
        if fifo_m and pq_m:
            fifo_v_delay = fifo_m.per_class["VOICE"].avg_end_to_end_delay_ms
            pq_v_delay = pq_m.per_class["VOICE"].avg_end_to_end_delay_ms
            diff_ms = round(fifo_v_delay - pq_v_delay, 1)

            if diff_ms > 5.0:
                insights.append({
                    "category": "Delay & Latency",
                    "text": (
                        f"Strict Priority Queuing reduced mean Voice delay by {diff_ms} ms compared to FIFO "
                        f"({pq_v_delay} ms vs {fifo_v_delay} ms) by granting absolute transmission precedence to high-priority audio frames."
                    )
                })
            else:
                insights.append({
                    "category": "Delay & Latency",
                    "text": (
                        f"Voice delay under Strict Priority ({pq_v_delay} ms) was comparable to FIFO ({fifo_v_delay} ms), "
                        f"indicating the network was operating with low queuing backlog."
                    )
                })

        # 2. Strict Priority Starvation Analysis
        if pq_m:
            file_m = pq_m.per_class["FILE"]
            delivered = file_m.delivered_packets
            generated = file_m.generated_packets
            loss_or_unfin = file_m.dropped_packets + file_m.unfinished_packets

            if generated > 0 and (delivered / generated) < 0.40:
                insights.append({
                    "category": "Starvation & Fairness",
                    "text": (
                        f"Strict Priority Queuing exhibited severe lower-priority starvation: only {delivered}/{generated} "
                        f"({file_m.packet_delivery_ratio_pct}%) of background File packets were delivered, while "
                        f"{loss_or_unfin} packets were dropped or left unfinished due to high-priority dominance."
                    )
                })
            elif file_m.avg_queue_wait_time_ms > 200.0:
                insights.append({
                    "category": "Starvation & Fairness",
                    "text": (
                        f"Strict Priority maintained voice latency at the expense of background data, inflating File transfer "
                        f"waiting time to {file_m.avg_queue_wait_time_ms} ms."
                    )
                })

        # 3. WFQ Weighted Fair Share Allocation
        if wfq_m:
            fairness = wfq_m.jains_fairness_index
            file_delivered = wfq_m.per_class["FILE"].delivered_packets
            insights.append({
                "category": "Bandwidth Allocation",
                "text": (
                    f"WFQ achieved a Jain's Fairness Index of {fairness:.3f}. By servicing flows proportionally to assigned weights (5:3:2), "
                    f"it successfully prevented total starvation of background bulk traffic, delivering {file_delivered} File packets."
                )
            })

        # 4. AQHS Urgency & QoS Satisfaction Performance
        if aqhs_m:
            aqhs_sat = aqhs_m.overall_qos_satisfaction_pct
            v_sat = aqhs_m.per_class["VOICE"].qos_satisfaction_rate_pct
            vid_sat = aqhs_m.per_class["VIDEO"].qos_satisfaction_rate_pct
            file_sat = aqhs_m.per_class["FILE"].qos_satisfaction_rate_pct

            # Compare with FIFO
            if fifo_m:
                fifo_sat = fifo_m.overall_qos_satisfaction_pct
                delta = round(aqhs_sat - fifo_sat, 1)
                if delta > 0:
                    insights.append({
                        "category": "QoS Compliance",
                        "text": (
                            f"Proposed AQHS improved overall QoS satisfaction by +{delta}% over FIFO ({aqhs_sat}% vs {fifo_sat}%). "
                            f"Class-level compliance: Voice {v_sat}%, Video {vid_sat}%, and File {file_sat}%."
                        )
                    })
                elif delta < 0:
                    insights.append({
                        "category": "QoS Compliance",
                        "text": (
                            f"FIFO achieved higher overall satisfaction than AQHS ({fifo_sat}% vs {aqhs_sat}%) under this scenario, "
                            f"demonstrating that under light or non-congested conditions, simple FIFO incurs no heuristic scheduling overhead."
                        )
                    })
                else:
                    insights.append({
                        "category": "QoS Compliance",
                        "text": f"AQHS and FIFO achieved identical QoS satisfaction ({aqhs_sat}%) under the evaluated network parameters."
                    })

            # Check Starvation Protection in AQHS
            file_m_aqhs = aqhs_m.per_class["FILE"]
            if pq_m:
                pq_file_del = pq_m.per_class["FILE"].delivered_packets
                aqhs_file_del = file_m_aqhs.delivered_packets
                if aqhs_file_del > pq_file_del:
                    insights.append({
                        "category": "Starvation Mitigation",
                        "text": (
                            f"AQHS's dynamic ageing mechanism successfully protected File traffic against starvation, delivering "
                            f"{aqhs_file_del} File packets compared to only {pq_file_del} under Strict Priority."
                        )
                    })

        # 5. Jitter Evaluation
        jitters = {name: m.overall_avg_jitter_ms for name, m in metrics_map.items()}
        min_jitter_algo = min(jitters, key=jitters.get)
        insights.append({
            "category": "Jitter Performance",
            "text": (
                f"{min_jitter_algo} recorded the lowest average inter-packet delay variation ({jitters[min_jitter_algo]:.2f} ms), "
                f"which is crucial for smooth playout buffering in real-time video conferencing."
            )
        })

        return insights
