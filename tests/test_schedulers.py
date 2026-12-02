"""Tests for all 4 packet schedulers (FIFO, PQ, WFQ, AQHS)."""
from collections import deque
import pytest

from src.schedulers import FIFOScheduler, PriorityQueueScheduler, WFQScheduler, AQHSScheduler
from src.models import Packet, TrafficType


def make_pkt(pid: int, ttype: TrafficType, arrival: float, size: int, delay_req: float = 0.200) -> Packet:
    prio = 1 if ttype == TrafficType.VOICE else (2 if ttype == TrafficType.VIDEO else 3)
    w = 5.0 if ttype == TrafficType.VOICE else (3.0 if ttype == TrafficType.VIDEO else 2.0)
    p = Packet(
        packet_id=pid,
        source="src",
        destination="dst",
        traffic_type=ttype,
        packet_size_bytes=size,
        arrival_time=arrival,
        priority=prio,
        weight=w,
        delay_requirement_s=delay_req
    )
    p.mark_enqueued(arrival)
    return p


def test_fifo_ordering():
    fifo = FIFOScheduler()
    queues = {
        TrafficType.VOICE: deque([make_pkt(2, TrafficType.VOICE, arrival=1.5, size=100)]),
        TrafficType.VIDEO: deque([make_pkt(1, TrafficType.VIDEO, arrival=1.0, size=500)]),
        TrafficType.FILE: deque([make_pkt(3, TrafficType.FILE, arrival=2.0, size=1000)])
    }

    # Packet 1 arrived earliest (1.0)
    p_sel1 = fifo.select_next_packet(queues, 2.0)
    assert p_sel1 is not None and p_sel1.packet_id == 1

    # Packet 2 arrived next (1.5)
    p_sel2 = fifo.select_next_packet(queues, 2.0)
    assert p_sel2 is not None and p_sel2.packet_id == 2

    # Packet 3 arrived last (2.0)
    p_sel3 = fifo.select_next_packet(queues, 2.0)
    assert p_sel3 is not None and p_sel3.packet_id == 3


def test_strict_priority_ordering_and_starvation():
    pq = PriorityQueueScheduler()
    # File arrived earlier than voice and video
    queues = {
        TrafficType.VOICE: deque([make_pkt(2, TrafficType.VOICE, arrival=1.5, size=100)]),
        TrafficType.VIDEO: deque([make_pkt(3, TrafficType.VIDEO, arrival=1.2, size=500)]),
        TrafficType.FILE: deque([make_pkt(1, TrafficType.FILE, arrival=0.5, size=1000)])
    }

    # Strict PQ should pick Voice first despite late arrival
    p_sel1 = pq.select_next_packet(queues, 2.0)
    assert p_sel1.traffic_type == TrafficType.VOICE

    # Next Video
    p_sel2 = pq.select_next_packet(queues, 2.0)
    assert p_sel2.traffic_type == TrafficType.VIDEO

    # Finally File
    p_sel3 = pq.select_next_packet(queues, 2.0)
    assert p_sel3.traffic_type == TrafficType.FILE


def test_wfq_virtual_finish_tags():
    weights = {TrafficType.VOICE: 5.0, TrafficType.VIDEO: 3.0, TrafficType.FILE: 2.0}
    wfq = WFQScheduler(weights=weights)

    # 3 packets arriving at time 0
    pv = make_pkt(1, TrafficType.VOICE, arrival=0.0, size=500)   # tag = 0 + 500/5 = 100
    pvid = make_pkt(2, TrafficType.VIDEO, arrival=0.0, size=500) # tag = 0 + 500/3 = 166.7
    pf = make_pkt(3, TrafficType.FILE, arrival=0.0, size=500)    # tag = 0 + 500/2 = 250

    wfq.on_packet_admitted(pv, 0.0)
    wfq.on_packet_admitted(pvid, 0.0)
    wfq.on_packet_admitted(pf, 0.0)

    queues = {
        TrafficType.VOICE: deque([pv]),
        TrafficType.VIDEO: deque([pvid]),
        TrafficType.FILE: deque([pf])
    }

    # Voice has lowest finish tag (100)
    sel1 = wfq.select_next_packet(queues, 0.0)
    assert sel1.packet_id == 1

    # Video has next lowest finish tag (166.7)
    sel2 = wfq.select_next_packet(queues, 0.0)
    assert sel2.packet_id == 2

    # File has highest finish tag (250)
    sel3 = wfq.select_next_packet(queues, 0.0)
    assert sel3.packet_id == 3


def test_aqhs_urgency_and_starvation_protection():
    aqhs = AQHSScheduler(
        w1_deadline=0.5,
        w2_waiting=0.3,
        w3_congestion=0.2,
        starvation_threshold_s=0.50,  # 500ms
        starvation_boost=5.0
    )

    # A voice packet that just arrived
    pv = make_pkt(1, TrafficType.VOICE, arrival=1.0, size=200, delay_req=0.150)
    pv.mark_enqueued(1.0)

    # A file packet that has been waiting for 0.8 seconds (> 0.5s starvation threshold)
    pf = make_pkt(2, TrafficType.FILE, arrival=0.2, size=1000, delay_req=1.0)
    pf.mark_enqueued(0.2)

    queues = {
        TrafficType.VOICE: deque([pv]),
        TrafficType.VIDEO: deque(),
        TrafficType.FILE: deque([pf])
    }

    # At current_time = 1.0, File has been waiting 0.8s and should get massive starvation boost
    selected = aqhs.select_next_packet(queues, current_time=1.0, buffer_occupancy_ratio=0.5)
    assert selected is not None
    assert selected.packet_id == 2  # File packet was protected and served!
