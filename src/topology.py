"""Network Topology representation for QoS Guardian."""
from dataclasses import dataclass, field
from typing import List, Dict, Any


@dataclass
class NetworkNode:
    """Represents a node in the simulated network topology."""
    node_id: str
    name: str
    node_type: str  # SOURCE, ROUTER, DESTINATION
    description: str
    traffic_class: str = ""  # For source nodes (VOICE, VIDEO, FILE)


@dataclass
class NetworkLink:
    """Represents a directed link between nodes with physical transmission properties."""
    link_id: str
    source_id: str
    destination_id: str
    bandwidth_bps: float
    propagation_delay_s: float
    is_bottleneck: bool = False
    state: str = "IDLE"  # IDLE, TRANSMITTING, CONGESTED


class NetworkTopology:
    """Encapsulates the simulated network graph: Sources -> Router -> Bottleneck Link -> Destination Server."""

    def __init__(
        self,
        bottleneck_bandwidth_mbps: float = 10.0,
        propagation_delay_ms: float = 10.0,
        access_link_mbps: float = 100.0,
        access_delay_ms: float = 1.0
    ):
        self.bottleneck_bandwidth_bps = bottleneck_bandwidth_mbps * 1_000_000.0
        self.propagation_delay_s = propagation_delay_ms / 1000.0
        self.access_link_bps = access_link_mbps * 1_000_000.0
        self.access_delay_s = access_delay_ms / 1000.0

        # Construct nodes
        self.nodes: Dict[str, NetworkNode] = {
            "src_voice": NetworkNode(
                node_id="src_voice",
                name="Voice Client",
                node_type="SOURCE",
                description="Real-time interactive voice RTP stream (High priority, small packets)",
                traffic_class="VOICE"
            ),
            "src_video": NetworkNode(
                node_id="src_video",
                name="Video Client",
                node_type="SOURCE",
                description="Real-time video conferencing stream (Medium priority, medium/large frames)",
                traffic_class="VIDEO"
            ),
            "src_file": NetworkNode(
                node_id="src_file",
                name="File Transfer Client",
                node_type="SOURCE",
                description="Background file transfer / bulk data FTP stream (Low priority, large MTU packets)",
                traffic_class="FILE"
            ),
            "router": NetworkNode(
                node_id="router",
                name="QoS Edge Router",
                node_type="ROUTER",
                description="Edge gateway performing multi-queue admission, traffic classification, and packet scheduling"
            ),
            "dst_server": NetworkNode(
                node_id="dst_server",
                name="Destination Server",
                node_type="DESTINATION",
                description="Central video conference MCU / Media Bridge terminating all media and data flows"
            )
        }

        # Construct links
        self.links: Dict[str, NetworkLink] = {
            "link_voice_router": NetworkLink(
                link_id="link_voice_router",
                source_id="src_voice",
                destination_id="router",
                bandwidth_bps=self.access_link_bps,
                propagation_delay_s=self.access_delay_s,
                is_bottleneck=False
            ),
            "link_video_router": NetworkLink(
                link_id="link_video_router",
                source_id="src_video",
                destination_id="router",
                bandwidth_bps=self.access_link_bps,
                propagation_delay_s=self.access_delay_s,
                is_bottleneck=False
            ),
            "link_file_router": NetworkLink(
                link_id="link_file_router",
                source_id="src_file",
                destination_id="router",
                bandwidth_bps=self.access_link_bps,
                propagation_delay_s=self.access_delay_s,
                is_bottleneck=False
            ),
            "link_bottleneck": NetworkLink(
                link_id="link_bottleneck",
                source_id="router",
                destination_id="dst_server",
                bandwidth_bps=self.bottleneck_bandwidth_bps,
                propagation_delay_s=self.propagation_delay_s,
                is_bottleneck=True
            )
        }

    def update_bottleneck(self, bandwidth_mbps: float, propagation_delay_ms: float) -> None:
        """Update bottleneck link parameters."""
        self.bottleneck_bandwidth_bps = bandwidth_mbps * 1_000_000.0
        self.propagation_delay_s = propagation_delay_ms / 1000.0
        self.links["link_bottleneck"].bandwidth_bps = self.bottleneck_bandwidth_bps
        self.links["link_bottleneck"].propagation_delay_s = self.propagation_delay_s

    def calculate_transmission_time(self, packet_size_bytes: int) -> float:
        """Calculate transmission time across the bottleneck link: (S * 8) / B."""
        return (packet_size_bytes * 8.0) / self.bottleneck_bandwidth_bps

    def to_dict(self) -> Dict[str, Any]:
        """Serialize topology for dashboard visualization."""
        return {
            "nodes": [
                {
                    "id": n.node_id,
                    "name": n.name,
                    "type": n.node_type,
                    "description": n.description,
                    "traffic_class": n.traffic_class
                } for n in self.nodes.values()
            ],
            "links": [
                {
                    "id": l.link_id,
                    "source": l.source_id,
                    "destination": l.destination_id,
                    "bandwidth_mbps": l.bandwidth_bps / 1_000_000.0,
                    "delay_ms": l.propagation_delay_s * 1000.0,
                    "is_bottleneck": l.is_bottleneck
                } for l in self.links.values()
            ]
        }
