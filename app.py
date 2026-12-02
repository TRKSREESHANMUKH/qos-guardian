"""QoS GUARDIAN: Streamlit Dashboard Application.

An Adaptive QoS-Aware Video Conferencing Network Simulator.
"""
import streamlit as st
import json
import os
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any

from src.models import TrafficType
from src.traffic_generator import TrafficGenerator, SCENARIO_PRESETS
from src.experiment_runner import ExperimentRunner
from src.insights import InsightEngine
from src.reporting import ReportGenerator

# Page Configuration
st.set_page_config(
    page_title="QoS GUARDIAN: Adaptive Network Simulator",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling (Dark Slate & Navy Academic Theme)
st.markdown("""
<style>
    .reportview-container {
        background: #0f172a;
        color: #f8fafc;
    }
    .metric-card {
        background: #1e293b;
        border-radius: 8px;
        padding: 16px;
        border-left: 4px solid #38bdf8;
        margin-bottom: 12px;
    }
    .metric-val {
        font-size: 24px;
        font-weight: 700;
        color: #f8fafc;
    }
    .metric-lbl {
        font-size: 13px;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #1e293b;
        border-radius: 6px;
        color: #cbd5e1;
        padding: 8px 16px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #0284c7 !important;
        color: #ffffff !important;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_default_config() -> Dict[str, Any]:
    cfg_path = os.path.join(os.path.dirname(__file__), "config", "default_config.json")
    with open(cfg_path, "r") as f:
        return json.load(f)


config = load_default_config()

# Initialize Session State
if "benchmark_results" not in st.session_state:
    st.session_state.benchmark_results = None
if "generated_workload" not in st.session_state:
    st.session_state.generated_workload = None
if "playback_step" not in st.session_state:
    st.session_state.playback_step = 0

# App Header
st.title("🛡️ QoS GUARDIAN")
st.subheader("Adaptive QoS-Aware Video Conferencing Network Simulator")
st.caption("CBIT AI&DS Computer Networks Mini-Project | Research Case Study 1: Adaptive QoS Packet Scheduling")

# Sidebar Controls
st.sidebar.header("⚙️ Simulation Settings")
selected_scenario = st.sidebar.selectbox(
    "Preset Scenario",
    list(SCENARIO_PRESETS.keys()),
    index=1,
    help="Select an academic workload scenario to test queuing and starvation dynamics."
)
preset_info = SCENARIO_PRESETS[selected_scenario]
st.sidebar.info(f"**Scenario Profile:** {preset_info['description']}")

sim_duration = st.sidebar.slider("Simulation Duration (s)", 3.0, 30.0, float(preset_info.get("duration_s", 10.0)), 1.0)
bottleneck_bw = st.sidebar.slider("Bottleneck Bandwidth (Mbps)", 1.0, 50.0, float(preset_info.get("bottleneck_mbps", 10.0)), 1.0)
queue_cap = st.sidebar.slider("Queue Capacity (Packets/class)", 10, 200, 60, 10)
random_seed = st.sidebar.number_input("Random Seed", min_value=1, max_value=999999, value=42, step=1)

with st.sidebar.expander("Traffic Flow Rates (Packets/sec)"):
    voice_rate = st.number_input("Voice Flow Rate", value=float(preset_info["voice_rate"]), step=10.0)
    video_rate = st.number_input("Video Flow Rate", value=float(preset_info["video_rate"]), step=20.0)
    file_rate = st.number_input("File Transfer Rate", value=float(preset_info["file_rate"]), step=10.0)

with st.sidebar.expander("Traffic Class Weights & Targets"):
    st.markdown("**Weights (WFQ / AQHS):**")
    w_voice = st.slider("Voice Weight", 1.0, 10.0, 5.0, 0.5)
    w_video = st.slider("Video Weight", 1.0, 10.0, 3.0, 0.5)
    w_file = st.slider("File Weight", 1.0, 10.0, 2.0, 0.5)

with st.sidebar.expander("Proposed AQHS Parameters"):
    w1_dead = st.slider("Deadline Urgency Weight (w1)", 0.0, 1.0, 0.45, 0.05)
    w2_wait = st.slider("Waiting Time Urgency Weight (w2)", 0.0, 1.0, 0.35, 0.05)
    w3_cong = st.slider("Congestion Factor Weight (w3)", 0.0, 1.0, 0.20, 0.05)
    starve_thresh = st.slider("Starvation Protection Threshold (ms)", 100, 2000, 600, 50)
    starve_boost = st.slider("Starvation Priority Boost", 1.0, 10.0, 2.5, 0.5)

# Build dynamic configuration dictionary
active_config = {
    "simulation": {"duration_seconds": sim_duration, "seed": int(random_seed)},
    "network": {
        "bottleneck_bandwidth_mbps": bottleneck_bw,
        "propagation_delay_ms": 10.0,
        "queue_capacity_packets": int(queue_cap)
    },
    "traffic_classes": {
        "VOICE": {"rate_packets_per_sec": voice_rate, "mean_size_bytes": 160, "size_std_bytes": 20, "priority": 1, "default_weight": w_voice, "delay_target_ms": 150.0},
        "VIDEO": {"rate_packets_per_sec": video_rate, "mean_size_bytes": 1000, "size_std_bytes": 200, "priority": 2, "default_weight": w_video, "delay_target_ms": 250.0},
        "FILE": {"rate_packets_per_sec": file_rate, "mean_size_bytes": 1400, "size_std_bytes": 100, "priority": 3, "default_weight": w_file, "delay_target_ms": 1000.0}
    },
    "aqhs_parameters": {
        "deadline_weight_w1": w1_dead,
        "waiting_weight_w2": w2_wait,
        "congestion_weight_w3": w3_cong,
        "starvation_threshold_ms": float(starve_thresh),
        "starvation_boost": starve_boost
    }
}

# Main Application Tabs
tab_overview, tab_controls, tab_playback, tab_comparison, tab_analytics, tab_report = st.tabs([
    "🌐 Network Overview",
    "🎮 Simulation Control",
    "🎞️ Packet Playback",
    "⚖️ Algorithm Comparison",
    "📊 Performance Analytics",
    "📑 Experiment Report"
])

# -------------------------------------------------------------
# TAB 1: NETWORK OVERVIEW
# -------------------------------------------------------------
with tab_overview:
    st.markdown("### Simulated Network Architecture & Topology")
    st.markdown(
        """
        **Core Research Question:**  
        *Can adaptive QoS-aware packet scheduling improve the quality of real-time video conferencing traffic during network congestion while maintaining fair service for background data traffic?*
        """
    )

    col_topo1, col_topo2 = st.columns([3, 2])
    with col_topo1:
        # Structured Topology Diagram using Graphviz
        st.graphviz_chart(f"""
        digraph QoS_Network {{
            rankdir=LR;
            node [shape=box, style="filled,rounded", fontname="Helvetica", fontsize=11];
            edge [fontname="Helvetica", fontsize=9];

            subgraph cluster_sources {{
                label = "Traffic Sources";
                style = dashed;
                color = "#475569";
                src_voice [label="Voice Client (RTP)\\nPriority: 1 | Delay: 150ms", fillcolor="#fee2e2", color="#ef4444"];
                src_video [label="Video Client (RTSP)\\nPriority: 2 | Delay: 250ms", fillcolor="#fef3c7", color="#f59e0b"];
                src_file  [label="File Client (FTP)\\nPriority: 3 | Delay: 1000ms", fillcolor="#e0e7ff", color="#6366f1"];
            }}

            subgraph cluster_router {{
                label = "QoS Edge Gateway / Router";
                style = solid;
                color = "#38bdf8";
                classifier [label="Classifier &\\nAdmission Control", fillcolor="#0284c7", fontcolor="#ffffff"];
                q_voice [label="Voice Queue\\n[Cap: {queue_cap}]", fillcolor="#fca5a5"];
                q_video [label="Video Queue\\n[Cap: {queue_cap}]", fillcolor="#fde68a"];
                q_file  [label="File Queue\\n[Cap: {queue_cap}]", fillcolor="#c7d2fe"];
                scheduler [label="Scheduling Engine\\n(FIFO / PQ / WFQ / AQHS)", fillcolor="#0284c7", fontcolor="#ffffff"];
            }}

            dst [label="Destination Server\\n(MCU Media Bridge)", fillcolor="#10b981", fontcolor="#ffffff", shape=ellipse];

            src_voice -> classifier [label="Access 100Mbps"];
            src_video -> classifier [label="Access 100Mbps"];
            src_file  -> classifier [label="Access 100Mbps"];

            classifier -> q_voice [label="Classify Voice"];
            classifier -> q_video [label="Classify Video"];
            classifier -> q_file  [label="Classify File"];

            q_voice -> scheduler;
            q_video -> scheduler;
            q_file  -> scheduler;

            scheduler -> dst [label="Bottleneck Link\\n{bottleneck_bw} Mbps | 10ms", color="#ef4444", penwidth=2.5];
        }}
        """)

    with col_topo2:
        st.markdown("#### Configured Link & Node Parameters")
        st.write(f"- **Bottleneck Bandwidth:** `{bottleneck_bw} Mbps`")
        st.write(f"- **Propagation Delay:** `10.0 ms`")
        st.write(f"- **Logical Buffer Size:** `{queue_cap} packets per class`")
        st.write(f"- **Active Scenario:** `{selected_scenario}`")
        
        st.markdown("#### Traffic Flow Profiles")
        st.dataframe(pd.DataFrame([
            {"Class": "VOICE", "Priority": "1 (Highest)", "Weight": w_voice, "Delay Budget": "150 ms", "Avg Size": "160 B", "Rate": f"{voice_rate} pkt/s"},
            {"Class": "VIDEO", "Priority": "2 (Medium)", "Weight": w_video, "Delay Budget": "250 ms", "Avg Size": "1000 B", "Rate": f"{video_rate} pkt/s"},
            {"Class": "FILE", "Priority": "3 (Lowest)", "Weight": w_file, "Delay Budget": "1000 ms", "Avg Size": "1400 B", "Rate": f"{file_rate} pkt/s"},
        ]), hide_index=True)

# -------------------------------------------------------------
# TAB 2: SIMULATION CONTROL
# -------------------------------------------------------------
with tab_controls:
    st.markdown("### Execution & Benchmarking Suite")
    st.write("Generate a reproducible immutable workload trace and execute the 4 scheduling algorithms.")

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("🚀 Run 4-Algorithm Benchmark", type="primary", use_container_width=True):
            with st.spinner("Generating workload & simulating FIFO, PQ, WFQ, AQHS..."):
                runner = ExperimentRunner(active_config)
                st.session_state.benchmark_results = runner.run_benchmark(duration_s=sim_duration, seed=int(random_seed))
                st.session_state.generated_workload = st.session_state.benchmark_results["workload"]
                st.success("Benchmark completed across all 4 algorithms!")

    with c2:
        if st.button("📦 Generate Workload Only", use_container_width=True):
            gen = TrafficGenerator(seed=int(random_seed))
            st.session_state.generated_workload = gen.generate_trace(active_config, duration_s=sim_duration)
            st.info(f"Generated {len(st.session_state.generated_workload)} immutable packets for seed {random_seed}.")

    with c3:
        if st.button("🔄 Reset Environment", use_container_width=True):
            st.session_state.benchmark_results = None
            st.session_state.generated_workload = None
            st.session_state.playback_step = 0
            st.warning("Simulation workspace reset.")

    if st.session_state.benchmark_results is not None:
        st.markdown("---")
        st.markdown("#### Quick Benchmark Overview")
        b_metrics = st.session_state.benchmark_results["metrics"]
        overview_df = ReportGenerator.create_overall_comparison_df(b_metrics)
        st.dataframe(overview_df.style.highlight_max(axis=0, subset=["QoS Satisfaction (%)", "Jain's Fairness", "Throughput (Mbps)"]), use_container_width=True)

# Auto-run moderate congestion on initial load if no results present
if st.session_state.benchmark_results is None:
    runner = ExperimentRunner(active_config)
    st.session_state.benchmark_results = runner.run_benchmark(duration_s=sim_duration, seed=int(random_seed))
    st.session_state.generated_workload = st.session_state.benchmark_results["workload"]

# -------------------------------------------------------------
# TAB 3: PACKET PLAYBACK
# -------------------------------------------------------------
with tab_playback:
    st.markdown("### Deterministic Event-Driven Packet Playback")
    st.caption("Step through the exact simulated packet transitions through the classifier, queues, and bottleneck link.")

    selected_algo_playback = st.selectbox("Select Algorithm for Playback", ["AQHS", "Strict Priority", "WFQ", "FIFO"])
    sim_res = st.session_state.benchmark_results["results"][selected_algo_playback]
    events = sim_res.events_log

    if events:
        max_idx = len(events) - 1
        col_ctrl1, col_ctrl2 = st.columns([1, 4])
        with col_ctrl1:
            step = st.number_input("Event Index", min_value=0, max_value=max_idx, value=min(st.session_state.playback_step, max_idx), step=1)
            st.session_state.playback_step = step
        with col_ctrl2:
            st.slider("Event Timeline Scrubber", min_value=0, max_value=max_idx, value=step, key="slider_step", on_change=lambda: setattr(st.session_state, 'playback_step', st.session_state.slider_step))

        cur_evt = events[st.session_state.playback_step]
        
        # Display Current State
        c_kpi1, c_kpi2, c_kpi3, c_kpi4 = st.columns(4)
        c_kpi1.metric("Simulated Time", f"{cur_evt.timestamp:.4f} s")
        c_kpi2.metric("Active Packet", f"#{cur_evt.packet_id} ({cur_evt.traffic_type.value})")
        c_kpi3.metric("Event Type", cur_evt.event_type)
        c_kpi4.metric("Packet Size", f"{cur_evt.packet_size_bytes} Bytes")

        # Visual Queue Occupancy Gauges
        st.markdown("#### Real-Time Queue Backlog at Event")
        q_cols = st.columns(3)
        q_cols[0].metric("Voice Queue", f"{cur_evt.queue_lengths.get('VOICE', 0)} / {queue_cap} pkts")
        q_cols[1].metric("Video Queue", f"{cur_evt.queue_lengths.get('VIDEO', 0)} / {queue_cap} pkts")
        q_cols[2].metric("File Queue", f"{cur_evt.queue_lengths.get('FILE', 0)} / {queue_cap} pkts")

        st.markdown(f"**Event Log Context:** `{cur_evt.details}`")

        # Event History Table
        st.markdown("#### Surrounding Event Log (± 10 events)")
        start_win = max(0, st.session_state.playback_step - 5)
        end_win = min(len(events), st.session_state.playback_step + 10)
        window_events = events[start_win:end_win]
        
        win_rows = []
        for e in window_events:
            win_rows.append({
                "Time (s)": e.timestamp,
                "Packet ID": e.packet_id,
                "Class": e.traffic_type.value,
                "Event": e.event_type,
                "Size (B)": e.packet_size_bytes,
                "Voice Q": e.queue_lengths.get("VOICE", 0),
                "Video Q": e.queue_lengths.get("VIDEO", 0),
                "File Q": e.queue_lengths.get("FILE", 0),
                "Details": e.details
            })
        st.dataframe(pd.DataFrame(win_rows), use_container_width=True)

# -------------------------------------------------------------
# TAB 4: ALGORITHM COMPARISON
# -------------------------------------------------------------
with tab_comparison:
    st.markdown("### Comparative Performance Evaluation")
    b_metrics = st.session_state.benchmark_results["metrics"]

    # Comparative Summary Table
    overall_df = ReportGenerator.create_overall_comparison_df(b_metrics)
    st.dataframe(overall_df, use_container_width=True)

    # Class-Level Detailed Table
    st.markdown("#### Per-Class Performance Breakdown")
    per_class_df = ReportGenerator.create_per_class_df(b_metrics)
    st.dataframe(per_class_df, use_container_width=True)

    # Trade-off & Starvation Explanation
    st.markdown("#### Analytical Observations & Trade-Offs")
    insights = InsightEngine.generate_insights(b_metrics)
    for ins in insights:
        st.info(f"**[{ins['category']}]** {ins['text']}")

# -------------------------------------------------------------
# TAB 5: PERFORMANCE ANALYTICS
# -------------------------------------------------------------
with tab_analytics:
    st.markdown("### Multi-Dimensional Performance Charts")
    b_metrics = st.session_state.benchmark_results["metrics"]
    per_class_df = ReportGenerator.create_per_class_df(b_metrics)

    row1_c1, row1_c2 = st.columns(2)
    with row1_c1:
        # End-to-End Delay by Algorithm and Class
        fig_delay = px.bar(
            per_class_df,
            x="Algorithm",
            y="Avg Delay (ms)",
            color="Traffic Class",
            barmode="group",
            title="Average End-to-End Delay by Class (ms)",
            color_discrete_map={"VOICE": "#ef4444", "VIDEO": "#f59e0b", "FILE": "#3b82f6"}
        )
        st.plotly_chart(fig_delay, use_container_width=True)

    with row1_c2:
        # Jitter by Algorithm and Class
        fig_jitter = px.bar(
            per_class_df,
            x="Algorithm",
            y="Jitter (ms)",
            color="Traffic Class",
            barmode="group",
            title="Inter-Packet Delay Variation / Jitter (ms)",
            color_discrete_map={"VOICE": "#ef4444", "VIDEO": "#f59e0b", "FILE": "#3b82f6"}
        )
        st.plotly_chart(fig_jitter, use_container_width=True)

    row2_c1, row2_c2 = st.columns(2)
    with row2_c1:
        # QoS Satisfaction Rate
        fig_qos = px.bar(
            overall_df,
            x="Algorithm",
            y="QoS Satisfaction (%)",
            color="Algorithm",
            title="Overall QoS Satisfaction Rate (%)",
            color_discrete_sequence=px.colors.qualitative.Prism
        )
        st.plotly_chart(fig_qos, use_container_width=True)

    with row2_c2:
        # Jain's Fairness Index
        fig_fair = px.bar(
            overall_df,
            x="Algorithm",
            y="Jain's Fairness",
            color="Algorithm",
            title="Jain's Fairness Index across Traffic Flows",
            color_discrete_sequence=px.colors.qualitative.Safe
        )
        st.plotly_chart(fig_fair, use_container_width=True)

    # Queue Length Dynamics Over Time
    st.markdown("#### Buffer Queue Dynamics Over Simulated Time")
    algo_for_dynamics = st.selectbox("Select Algorithm to View Queue Occupancy:", ["AQHS", "Strict Priority", "WFQ", "FIFO"], key="ts_select")
    res_ts = st.session_state.benchmark_results["results"][algo_for_dynamics]
    ts_df = pd.DataFrame(res_ts.time_series)
    
    if not ts_df.empty:
        fig_ts = go.Figure()
        fig_ts.add_trace(go.Scatter(x=ts_df["timestamp"], y=ts_df["voice_queue"], mode="lines", name="Voice Queue", line=dict(color="#ef4444")))
        fig_ts.add_trace(go.Scatter(x=ts_df["timestamp"], y=ts_df["video_queue"], mode="lines", name="Video Queue", line=dict(color="#f59e0b")))
        fig_ts.add_trace(go.Scatter(x=ts_df["timestamp"], y=ts_df["file_queue"], mode="lines", name="File Queue", line=dict(color="#3b82f6")))
        fig_ts.update_layout(title=f"Queue Length Evolution - {algo_for_dynamics}", xaxis_title="Time (s)", yaxis_title="Queued Packets")
        st.plotly_chart(fig_ts, use_container_width=True)

# -------------------------------------------------------------
# TAB 6: EXPERIMENT REPORT
# -------------------------------------------------------------
with tab_report:
    st.markdown("### Exportable Academic Benchmark Report")
    b_metrics = st.session_state.benchmark_results["metrics"]
    insights = InsightEngine.generate_insights(b_metrics)

    # Markdown Summary Preview
    report_text = ReportGenerator.export_markdown_report(
        selected_scenario,
        active_config,
        b_metrics,
        insights,
        os.path.join(os.path.dirname(__file__), "results", "experiment_report.md")
    )
    st.markdown(report_text)

    st.markdown("#### Download Benchmark Artifacts")
    dl_c1, dl_c2, dl_c3 = st.columns(3)
    
    overall_csv = overall_df.to_csv(index=False).encode('utf-8')
    dl_c1.download_button("📥 Download Overall CSV", overall_csv, "overall_comparison.csv", "text/csv")
    
    per_class_csv = per_class_df.to_csv(index=False).encode('utf-8')
    dl_c2.download_button("📥 Download Per-Class CSV", per_class_csv, "per_class_metrics.csv", "text/csv")

    summary_json_data = json.dumps({
        "scenario": selected_scenario,
        "metrics": {name: vars(m) for name, m in b_metrics.items()}
    }, default=lambda o: vars(o), indent=2).encode('utf-8')
    dl_c3.download_button("📥 Download JSON Summary", summary_json_data, "experiment_summary.json", "application/json")
