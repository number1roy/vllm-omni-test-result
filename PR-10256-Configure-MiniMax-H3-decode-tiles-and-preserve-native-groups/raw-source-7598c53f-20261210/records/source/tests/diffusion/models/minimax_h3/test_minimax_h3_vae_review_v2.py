# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the vLLM-Omni project

import weakref
from types import SimpleNamespace

import pytest
import torch
from torch import nn

from tests.diffusion.models.minimax_h3.test_minimax_h3_vae_native_groups import _NativeAdapter, _NativeModel, _PlanModel
from tests.diffusion.models.minimax_h3.test_minimax_h3_vae_review_regressions import PreparedAdapter
from vllm_omni.diffusion.models.minimax_h3 import vae, vae_reshape
from vllm_omni.diffusion.models.minimax_h3.temporal_chunks import decode_temporal_chunks

pytestmark = [pytest.mark.core_model, pytest.mark.cpu, pytest.mark.diffusion]


@pytest.mark.parametrize(
    "lite,config,enabled",
    [
        (False, None, False),
        (True, {"tile_batch_size": 2}, False),
        (False, {"tile_batch_size": 2}, True),
        (False, {"tile_size": 256, "tile_min_overlap": 16}, False),
        (False, {"tile_batch_size": 1}, True),
    ],
)
def test_constructor_installs_explicit_packing_on_native_decoder_only(monkeypatch, lite, config, enabled):
    from vllm_omni.diffusion.models.minimax_h3 import lightvae

    remote = nn.Module()
    remote.model = _NativeModel()
    remote.model.vae_ratio = 16
    remote.model.decoder_tile_size = 256
    remote.model.decoder_tile_overlap_min = 64
    blocks = [remote.model.decoder.transformer_blocks[0]]
    remote.model.decoder.transformer_blocks = nn.ModuleList(blocks * 4)
    monkeypatch.setattr(vae, "_load_component_config", lambda path: {})
    monkeypatch.setattr(vae, "_check_trust_remote_code", lambda *args: None)
    monkeypatch.setattr(vae, "_load_remote_component", lambda *args, **kwargs: remote)
    monkeypatch.setattr(vae, "install_h3_vae_optimizations", lambda *args, **kwargs: None)
    monkeypatch.setattr(vae, "install_temporal_stream_patches", lambda *args, **kwargs: None)
    monkeypatch.setattr(vae.MiniMaxH3VideoVAE, "_build_residency_stagers", lambda *args: None)
    monkeypatch.setattr(lightvae, "read_h3_lite_decoder_checkpoint", lambda path: SimpleNamespace(kept_layers=(0, 2)))

    def install(model, checkpoint, **kwargs):
        model.decoder.transformer_blocks = nn.ModuleList(
            [model.decoder.transformer_blocks[index] for index in checkpoint.kept_layers]
        )

    monkeypatch.setattr(lightvae, "install_h3_lite_decoder", install)
    if lite and config:
        with pytest.raises(ValueError, match="requires the native MiniMax-H3 video decoder"):
            vae.MiniMaxH3VideoVAE(
                "loader-stand-in",
                device=SimpleNamespace(type="npu"),
                load_device=torch.device("cpu"),
                lightvae_decoder_path="lite-stand-in",
                decode_tiling=config,
            )
        assert len(remote.model.decoder.transformer_blocks) == 4
        return
    adapter = vae.MiniMaxH3VideoVAE(
        "loader-stand-in",
        device=SimpleNamespace(type="npu"),
        load_device=torch.device("cpu"),
        lightvae_decoder_path="lite-stand-in" if lite else None,
        decode_tiling=config,
    )
    assert len(adapter.model.decoder.transformer_blocks) == (2 if lite else 4)
    assert getattr(adapter, "_h3_vae_reshape_installed", False) is enabled


@pytest.mark.parametrize("tiles,fallback", [(9, True), (4, False)])
def test_stacked_equal_load_requires_fewer_waves(monkeypatch, tiles, fallback):
    adapter = SimpleNamespace(
        model=_PlanModel(tiles),
        _native_parallel_state=lambda: {"sp_size": 4, "sp_rank": 0},
        _h3_decode_tile_batch_size=4,
    )
    pool = vae_reshape._BalancedNativeStackTilePool(adapter, torch.zeros(1, 1, 12, 2, 1), all_outputs=True)
    pool._initialize_native_plan()
    planned = sum(max(sum(map(len, rank)) for rank in wave) for wave in pool.wave_plans)
    assert planned == max(map(len, pool.native_indices)) * pool.chunks
    assert pool.native_fallback is fallback
    assert len(pool.wave_plans) == (2 if fallback else 1)


@pytest.mark.parametrize("batch", [1, 2, 3, 4])
def test_packing_passes_actual_native_sample_groups_to_projection(monkeypatch, batch):
    adapter = _NativeAdapter()
    value = torch.arange(batch * 30, dtype=torch.float32).reshape(batch, 1, 10, 3, 1)
    projection = adapter.model.decoder.transformer_blocks[0].ff.w1
    expected = adapter.decode_latent(value)
    native_calls = list(projection.calls)
    projection.calls.clear()
    vae_reshape.install_cross_chunk_tiling(adapter, tile_batch_size=6)
    actual = adapter.decode_latent(latent=value)
    assert actual.shape == expected.shape and torch.equal(actual.view(torch.uint8), expected.view(torch.uint8))
    assert projection.calls == native_calls == [3 * batch] * 5
    stats = adapter.model._h3_vae_reshape_last_stats
    assert stats["active"] and stats["status"] == "complete"
    assert [size for wave in stats["reference_group_batches"] for size in wave] == projection.calls


class TemporalModel(_NativeModel):
    def __init__(self):
        super().__init__()
        self.vae_ratio_t = 1
        self.frame_pre_padding = self.frame_overlap = 0
        self.native_calls = 0

    def split_tiles(self, length, latent_space):
        return list(range(length)), [1] * length, [0] * length

    def decode(self, value):
        return value + 1

    def tiled_decode(self, clip):
        self.native_calls += 1
        tiles = [clip[..., row : row + 1, :] for row in range(clip.shape[-2])]
        outputs = self._run_tile_tasks(tiles, list(range(len(tiles))), self.decode, self.stack_tiling)
        return torch.cat(outputs, dim=-2)

    def _adaptive_decode(self, clip):
        return self.tiled_decode(clip)


class TemporalAdapter(PreparedAdapter):
    def __init__(self):
        super().__init__()
        self.model = TemporalModel()
        self.model._decode_temporal_output_frame_plan = self.frame_plan
        self.stack_decode_tiles = True
        self.max_stacked_decode_tiles = 7
        self.parallel_state = {"sp_size": 1, "sp_rank": 0, "sp_process_group": None}
        self.converted: weakref.ReferenceType[torch.UntypedStorage] | None = None

    def _native_parallel_state(self):
        return self.parallel_state

    def _denormalize_latent(self, latent):
        value = super()._denormalize_latent(latent)
        self.converted = weakref.ref(value.untyped_storage())
        return value

    def frame_plan(self, latent, *args):
        padding = args[-1]
        return latent.shape[2], padding, latent.shape[2] - padding

    def decode_latent(self, latent):
        return decode_temporal_chunks(self.model, self._denormalize_latent(latent), None)

    def decode_with_chunks(self, z, *, on_chunk):
        decode_temporal_chunks(self.model, self._denormalize_latent(z), on_chunk)


@pytest.mark.parametrize("tokens", [9, 10])
def test_streaming_releases_replaced_latent_before_callbacks(monkeypatch, tokens):
    adapter = TemporalAdapter()
    value = torch.arange(tokens * 3, dtype=torch.float32).reshape(1, 1, tokens, 3, 1)
    expected = adapter.decode_latent(value)
    chunks, alive = [], []

    def collect(chunk):
        chunks.append(chunk)
        reference = adapter.converted
        alive.append(reference is not None and reference() is not None)

    vae_reshape.install_cross_chunk_tiling(adapter, tile_batch_size=8)
    adapter.decode_with_chunks(z=value, on_chunk=collect)
    actual = torch.cat(chunks, dim=2)
    assert actual.shape == value.shape
    assert torch.equal(actual.view(torch.uint8), expected.view(torch.uint8))
    assert len(alive) == 5 and alive == [tokens == 10] * 5
    assert adapter.model._h3_vae_reshape_last_stats["active"]


def test_unstacked_one_tile_limit_keeps_native_calls(monkeypatch):
    adapter = TemporalAdapter()
    adapter.model.stack_tiling = adapter.stack_decode_tiles = False
    adapter.model.parallel_tiling = True
    adapter.parallel_state = {"sp_size": 2, "sp_rank": 0, "sp_process_group": None}
    value = torch.arange(40, dtype=torch.float32).reshape(1, 1, 10, 4, 1)
    expected = adapter.decode_latent(value)
    adapter.model.native_calls = 0

    def unexpected_wave(pool):
        pytest.fail("K1 unstacked decode entered a scheduler wave")

    monkeypatch.setattr(vae_reshape._TilePool, "_wave", unexpected_wave)
    vae_reshape.install_cross_chunk_tiling(adapter, tile_batch_size=1)
    actual = adapter.decode_latent(latent=value)
    assert actual.shape == value.shape and torch.equal(actual.view(torch.uint8), expected.view(torch.uint8))
    assert adapter.model.native_calls == 5
    assert adapter.model._h3_vae_reshape_last_stats["active"] is False
    assert adapter.model._h3_vae_reshape_last_stats["status"] == "native-unstacked-no-gain"


@pytest.mark.parametrize(("tiles", "gathers"), [(3, [2, 2, 2, 2, 2, 2]), (1, [])])
def test_unstacked_one_tile_limit_requires_rank_coverage_and_less_tile_load(monkeypatch, tiles, gathers):
    adapter = TemporalAdapter()
    adapter.model.stack_tiling = adapter.stack_decode_tiles = False
    adapter.model.parallel_tiling = True
    adapter.parallel_state = {"sp_size": 2, "sp_rank": 0, "sp_process_group": None}
    value = torch.arange(8 * tiles, dtype=torch.float32).reshape(1, 1, 8, tiles, 1)
    expected = adapter.decode_latent(value)
    observed = []

    def gather(pool, outputs, count):
        observed.append(count)
        return [pool.model.decode(pool._tile(index)) for index in range(pool.next_item, pool.next_item + count)]

    monkeypatch.setattr(vae_reshape.dist, "barrier", lambda **kwargs: None)
    monkeypatch.setattr(vae_reshape._TilePool, "_gather", gather)
    vae_reshape.install_cross_chunk_tiling(adapter, tile_batch_size=1)
    actual = adapter.decode_latent(latent=value)
    assert actual.shape == value.shape and torch.equal(actual.view(torch.uint8), expected.view(torch.uint8))
    assert observed == gathers
    assert adapter.model._h3_vae_reshape_last_stats["active"] is bool(gathers)
