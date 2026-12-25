from __future__ import annotations

from pathlib import Path
from queue import Queue
from unittest.mock import Mock

import pytest


@pytest.fixture
def benchmark(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from benchmarks import decoder_benchmark

    return decoder_benchmark


def test_opencv_reads_requested_frame_after_seeking(benchmark, monkeypatch):
    captures = [Mock(), Mock()]
    for cap in captures:
        cap.get.return_value = 0
        cap.read.return_value = (True, object())
    monkeypatch.setattr(benchmark.cv2, "VideoCapture", Mock(side_effect=captures))
    clock = Mock()
    clock.perf_counter.side_effect = [1.0, 2.0]
    monkeypatch.setattr(benchmark, "time", clock)
    results = Queue()
    benchmark.cv2_decoder_process(0, Path("test.mp4"), 2, 1, results)
    captures[0].grab.assert_not_called()
    captures[1].grab.assert_called_once()
    for cap in captures:
        cap.read.assert_called_once()
        cap.release.assert_called_once()
    assert results.get_nowait()["train_step"] == 1


def test_opencv_failed_read_does_not_report_throughput(benchmark, monkeypatch):
    cap = Mock()
    cap.get.return_value = 0
    cap.read.return_value = (False, None)
    monkeypatch.setattr(benchmark.cv2, "VideoCapture", Mock(return_value=cap))
    results = Queue()
    with pytest.raises(RuntimeError, match="frame 0"):
        benchmark.cv2_decoder_process(0, Path("bad.mp4"), 1, 0, results)
    cap.release.assert_called_once()
    assert results.empty()


@pytest.mark.parametrize("warmup", [-1, 1, 2])
def test_opencv_requires_a_measured_step(benchmark, warmup):
    with pytest.raises(ValueError, match="measured step"):
        benchmark.cv2_decoder_process(0, Path("test.mp4"), 1, warmup, Queue())


def test_decoder_benchmark_rejects_partial_results(benchmark, monkeypatch):
    worker = Mock(exitcode=1)
    monkeypatch.setattr(benchmark, "Process", Mock(return_value=worker))
    monkeypatch.setattr(benchmark, "Queue", Queue)
    with pytest.raises(RuntimeError, match="worker"):
        benchmark.main(Path("test.mp4"), 2, 1, 1, "cv2")
    worker.join.assert_called_once()
