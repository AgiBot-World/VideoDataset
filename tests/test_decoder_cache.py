from __future__ import annotations

from unittest.mock import Mock

import torch

from videodataset.dataset import base_dataset


def test_decoder_key_reused_with_another_codec(monkeypatch):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "current_device", lambda: 0)
    first = Mock()
    first.codec.return_value = "h265"
    second = Mock()
    second.codec.return_value = "h264"
    factory = Mock(side_effect=[first, second])
    monkeypatch.setattr(base_dataset, "VideoDecoder", factory)

    dataset = base_dataset.BaseVideoDataset()
    assert dataset.get_decoder("front", "h265") is first
    assert dataset.get_decoder("front", "h265") is first
    assert dataset.get_decoder("front", "h264") is second
    assert dataset.get_decoder("front", "h264") is second
    factory.assert_called_with(0, "h264")
    assert dataset.num_decoders == 1
