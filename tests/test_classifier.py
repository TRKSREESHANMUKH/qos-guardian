"""Tests for QoS traffic classifier and buffer admission control."""
import pytest
from src.classifier import TrafficClassifier
from src.models import Packet, TrafficType, DeliveryStatus, DropReason


def create_dummy_packet(pid: int, ttype: TrafficType) -> Packet:
    return Packet(
        packet_id=pid,
        source="client",
        destination="server",
        traffic_type=ttype,
        packet_size_bytes=500,
        arrival_time=1.0,
        priority=1 if ttype == TrafficType.VOICE else (2 if ttype == TrafficType.VIDEO else 3),
        weight=5.0 if ttype == TrafficType.VOICE else (3.0 if ttype == TrafficType.VIDEO else 2.0),
        delay_requirement_s=0.150
    )


def test_classification_and_buffer_limit():
    classifier = TrafficClassifier(queue_capacity_per_class=3)
    
    # Admit 3 voice packets
    p1 = create_dummy_packet(1, TrafficType.VOICE)
    p2 = create_dummy_packet(2, TrafficType.VOICE)
    p3 = create_dummy_packet(3, TrafficType.VOICE)
    assert classifier.classify_and_admit(p1, 1.0) is True
    assert classifier.classify_and_admit(p2, 1.1) is True
    assert classifier.classify_and_admit(p3, 1.2) is True
    assert len(classifier.queues[TrafficType.VOICE]) == 3

    # 4th voice packet should overflow buffer and drop
    p4 = create_dummy_packet(4, TrafficType.VOICE)
    assert classifier.classify_and_admit(p4, 1.3) is False
    assert p4.delivery_status == DeliveryStatus.DROPPED
    assert p4.drop_reason == DropReason.QUEUE_OVERFLOW
    assert classifier.stats[TrafficType.VOICE]["dropped"] == 1


def test_independent_class_queues():
    classifier = TrafficClassifier(queue_capacity_per_class=2)
    pv = create_dummy_packet(1, TrafficType.VOICE)
    pvid = create_dummy_packet(2, TrafficType.VIDEO)
    pf = create_dummy_packet(3, TrafficType.FILE)

    classifier.classify_and_admit(pv, 1.0)
    classifier.classify_and_admit(pvid, 1.0)
    classifier.classify_and_admit(pf, 1.0)

    lens = classifier.get_queue_lengths()
    assert lens["VOICE"] == 1
    assert lens["VIDEO"] == 1
    assert lens["FILE"] == 1
    assert classifier.get_total_backlog() == 3
