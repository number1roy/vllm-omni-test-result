"""Capture one untimed T2VA warmup and per-request NPU memory."""

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import torch
import torch.distributed as dist


def dump(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def marker():
    return json.loads(Path(os.environ["PR10256_REQUEST_MARKER"]).read_text())


def rank():
    return dist.get_rank() if dist.is_initialized() else 0


def install():
    from vllm_omni.diffusion.models.minimax_h3.pipeline_minimax_h3 import MiniMaxH3Pipeline
    from vllm_omni.diffusion.models.minimax_h3.vae import MiniMaxH3VideoVAE

    native_decode = MiniMaxH3VideoVAE.decode_latent
    native_forward = MiniMaxH3Pipeline.forward

    def decode(self, latent):
        result = native_decode(self, latent)
        request = marker()
        output = Path(request["output"])
        stats = getattr(self.model, "_h3_vae_reshape_last_stats", None)
        dump(
            output / f"vae-rank-{rank()}.json",
            {
                "geometry": [self.model.decoder_tile_size, self.model.decoder_tile_overlap_min],
                "parallel_size": self.parallel_size,
                "stack_decode_tiles": self.stack_decode_tiles,
                "latent_shape": list(latent.shape),
                "result_shape": list(result.shape),
                "result_dtype": str(result.dtype),
                "scheduler": stats,
            },
        )
        if not request["capture"]:
            return result
        reference_path = Path(request["reference_latent"])
        assert reference_path.exists() or request["is_reference"]
        if reference_path.exists():
            fixed = torch.load(reference_path, map_location="cpu", weights_only=True).to(latent.device)
            with torch.inference_mode():
                reference_result = native_decode(self, fixed)
        else:
            fixed, reference_result = latent, result
        shape = (1, 3, 294, request["height"], request["width"])
        stream_file = output / "video-float.raw"
        stream = np.memmap(stream_file, mode="w+", dtype=np.float32, shape=shape) if rank() == 0 else None
        cursor = 0
        chunks = []

        def collect(value):
            nonlocal cursor
            host = value.detach().to(device="cpu", dtype=torch.float32, copy=True).contiguous()
            assert torch.isfinite(host).all()
            assert host.shape[0] == 1 and host.shape[1] == 3 and tuple(host.shape[-2:]) == shape[-2:]
            end = cursor + host.shape[2]
            assert end <= shape[2]
            stream[:, :, cursor:end] = host.numpy()
            chunks.append(
                {"shape": list(host.shape), "sha256": hashlib.sha256(host.view(torch.uint8).numpy()).hexdigest()}
            )
            cursor = end

        with torch.inference_mode():
            self.decode_with_chunks(fixed, on_chunk=collect)
        if rank() == 0:
            assert cursor == shape[2]
            stream.flush()
            del stream
            host = reference_result.detach().to(device="cpu", copy=True).contiguous()
            assert tuple(host.shape) == shape
            assert torch.isfinite(host).all()
            video_path = output / "video-native.raw"
            host.numpy().tofile(video_path)
            latent_host = latent.detach().to(device="cpu", copy=True).contiguous()
            latent_path = output / "video-latent.pt"
            torch.save(latent_host, latent_path)
            delivered_path = output / "video-delivered-native.raw"
            result.detach().to(device="cpu", copy=True).contiguous().numpy().tofile(delivered_path)
            dump(
                output / "capture.json",
                {
                    "head": request["head"],
                    "shape": list(shape),
                    "native_dtype": str(host.numpy().dtype),
                    "native_sha256": digest(video_path),
                    "float_dtype": "float32",
                    "float_sha256": digest(stream_file),
                    "latent_dtype": str(latent_host.dtype),
                    "latent_shape": list(latent_host.shape),
                    "latent_sha256": digest(latent_path),
                    "reference_latent": str(reference_path),
                    "fixed_latent_value_sha256": hashlib.sha256(
                        fixed.detach().cpu().contiguous().view(torch.uint8).numpy()
                    ).hexdigest(),
                    "delivered_native_sha256": digest(delivered_path),
                    "chunks": chunks,
                    "scope": (
                        "Original T2VA output is unchanged; warmup2 additionally decodes the canonical "
                        "T2VA latent through complete and FP32 chunk entry points"
                    ),
                },
            )
        return result

    def forward(self, request):
        current = marker()
        torch.npu.reset_peak_memory_stats()
        result = native_forward(self, request)
        torch.npu.synchronize()
        dump(
            Path(current["output"]) / f"memory-rank-{rank()}.json",
            {
                "head": current["head"],
                "rank": rank(),
                "peak_allocated_bytes": torch.npu.max_memory_allocated(),
                "peak_reserved_bytes": torch.npu.max_memory_reserved(),
                "stages": dict(getattr(self, "_stage_durations", {})),
            },
        )
        return result

    MiniMaxH3VideoVAE.decode_latent = decode
    MiniMaxH3Pipeline.forward = forward
