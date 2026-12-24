from __future__ import annotations

from pathlib import Path
from queue import Queue
from unittest.mock import Mock

import pytest


@pytest.fixture
def benchmark(monkeypatch):
    # The benchmark lives outside the installed videodataset package.
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from benchmarks import dataset_benchmark

    return dataset_benchmark


@pytest.mark.parametrize(("limit", "measured"), [(3, 2), (4, 3), (50, 3)])
def test_worker_bounds_steps_by_available_frames(
    benchmark, monkeypatch, tmp_path, limit, measured
):
    seen = []

    class Dataset:
        video_keys = ("left", "right")

        def __len__(self):
            return 4

        def __getitem__(self, index):
            seen.append(index)

    monkeypatch.setattr(benchmark, "CustomDataset", Mock(return_value=Dataset()))
    clock = Mock()
    clock.perf_counter.side_effect = lambda: float(len(seen))
    clock.time = clock.perf_counter
    monkeypatch.setattr(benchmark, "time", clock)
    results = Queue()
    benchmark.worker_process(0, "", tmp_path, 1, limit, results)
    result = results.get_nowait()
    assert result["train_step"] == measured
    assert result["elapsed_time"] == measured
    assert len(set(seen)) == len(seen) == measured + 1


@pytest.mark.parametrize(("warmup", "limit"), [(2, 10), (1, 1), (-1, 1)])
def test_worker_requires_a_measured_step(
    benchmark, monkeypatch, tmp_path, warmup, limit
):
    monkeypatch.setattr(benchmark, "CustomDataset", Mock(return_value=[0, 1]))
    with pytest.raises(ValueError, match="warmup_steps"):
        benchmark.worker_process(0, "", tmp_path, warmup, limit, Queue())


def test_failed_worker_does_not_report_total(benchmark, monkeypatch, tmp_path):
    process = Mock(exitcode=1)
    monkeypatch.setattr(benchmark, "Process", Mock(return_value=process))
    monkeypatch.setattr(benchmark, "Queue", Queue)
    with pytest.raises(RuntimeError, match="worker"):
        benchmark.main("", tmp_path, 0, 1, 1)
    process.join.assert_called_once()
