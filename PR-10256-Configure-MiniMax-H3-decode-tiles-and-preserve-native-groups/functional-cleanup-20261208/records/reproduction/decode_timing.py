"""Time synchronized resident P8 decode calls for the frozen T2VA20 case."""

import argparse
import hashlib
import json
import os
import time
from datetime import timedelta
from pathlib import Path

import torch
import torch.distributed as dist
import torch_npu
from vllm_omni.diffusion.models.minimax_h3 import vae as implementation
from vllm_omni.diffusion.utils.chunked_video import quantize_chunk
from vllm_omni.platforms import current_omni_platform

from precision_capture import tensor_sha256

ROOT = Path(__file__).resolve().parent


def digest(path):
    """Hash file bytes without reading a whole file into memory."""
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def run(args, device, rank, world):
    """Load the frozen decoder and verify each output beyond the timed boundary."""
    is_main = args.arm == "main-default"
    freeze_path = ROOT / ("timing-freeze-main.json" if is_main else "timing-freeze.json")
    freeze = json.loads(freeze_path.read_text())
    checkout = Path(freeze["checkout"])
    assert Path(implementation.__file__).resolve().is_relative_to(checkout.resolve())
    for name, identity in freeze["source_files"].items():
        assert digest(checkout / name) == identity, name
    for name, identity in freeze["harness_files"].items():
        assert digest(ROOT / name) == identity, name
    config = json.loads((ROOT / "timing-configurations.json").read_text())[args.arm]
    input_path = ROOT / "inputs/latents.pt"
    assert digest(input_path) == freeze["latent_file_sha256"]
    video, _ = torch.load(input_path, map_location="cpu", weights_only=True)
    signature = freeze["latent_tensor_signatures"]["video"]
    assert list(video.shape) == signature["shape"] and tensor_sha256(video) == signature["sha256"]
    latent = video.to(device)
    decoder_options = {} if is_main else {"decode_tiling": config["video_vae_decode"]}
    adapter = implementation.MiniMaxH3VideoVAE(
        freeze["model"] + "/video_vae",
        device=device,
        load_device=torch.device("cpu"),
        decode_only=True,
        trust_remote_code=True,
        stack_decode_tiles=True,
        **decoder_options,
    )
    try:
        adapter.set_parallel_size(world, process_group=dist.group.WORLD)
        adapter._load_part_to_device("decoder")
        assert world == adapter.parallel_size == 8
        assert adapter.decode_dtype == torch.float16
        assert adapter.model.decoder_tile_size == config["tile_size"]
        assert adapter.model.decoder_tile_overlap_min == config["tile_min_overlap"]
        assert getattr(adapter, "_h3_vae_reshape_installed", False) is config["active"]
        destination = Path(os.environ["NPUQ_PHASE_DIR"])
        samples = []
        for index in range(5 if args.phase == "formal" else 1):
            dist.barrier()
            torch.npu.reset_peak_memory_stats()
            with (
                torch.inference_mode(),
                current_omni_platform.create_autocast_context(
                    device_type="npu", dtype=adapter.decode_dtype, enabled=True
                ),
            ):
                torch.npu.synchronize()
                start = time.perf_counter()
                output = adapter.decode_latent(latent=latent)
                torch.npu.synchronize()
                elapsed = time.perf_counter() - start
            stats = dict(getattr(adapter.model, "_h3_vae_reshape_last_stats", {}))
            assert stats.get("active", False) is config["active"], stats
            sample = {
                "kind": "warmup" if index < 2 else "formal",
                "seconds": elapsed,
                "peak_allocated_bytes": torch.npu.max_memory_allocated(),
                "peak_reserved_bytes": torch.npu.max_memory_reserved(),
                "schedule": stats,
            }
            if rank == 0:
                host = output.contiguous().cpu()
                assert list(host.shape) == freeze["expected_output_shape"] and torch.isfinite(host).all()
                if host.dtype == torch.uint8:
                    rgb = host.permute(0, 2, 3, 4, 1).contiguous()
                else:
                    rgb = quantize_chunk(host, (0.0, 1.0)).contiguous()
                assert rgb.max() > rgb.min()
                sample["output"] = {
                    "shape": list(host.shape),
                    "dtype": str(host.dtype),
                    "bytes": host.numel() * host.element_size(),
                    "sha256": tensor_sha256(host),
                    "rgb_bytes": rgb.numel(),
                    "rgb_sha256": tensor_sha256(rgb),
                }
                if samples:
                    assert sample["output"] == samples[0]["output"], (args.arm, index)
                if index == 2:
                    rgb.numpy().tofile(destination / "frames.rgb")
                del host, rgb
            samples.append(sample)
            print(json.dumps({"arm": args.arm, "rank": rank, "index": index, **sample}), flush=True)
            del output
        assert tensor_sha256(latent.cpu()) == signature["sha256"]
        record = {
            "source_head": freeze["source_head"],
            "input_sha256": freeze["latent_file_sha256"],
            "arm": args.arm,
            "phase": args.phase,
            "config": config,
            "rank": rank,
            "world": world,
            "visible_devices": os.environ["ASCEND_RT_VISIBLE_DEVICES"],
            "samples": samples,
            "status": "complete",
        }
    finally:
        adapter.offload_to_cpu()
        torch.npu.empty_cache()
    (destination / f"rank-{rank}.json").write_text(json.dumps(record, indent=2) + "\n")


def main():
    """Use the scheduler-provided logical rank mapping."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", required=True)
    parser.add_argument("--phase", choices=("warmup", "formal"), required=True)
    args = parser.parse_args()
    rank, world, local_rank = (int(os.environ[key]) for key in ("RANK", "WORLD_SIZE", "LOCAL_RANK"))
    device = torch.device("npu", local_rank)
    torch_npu.npu.set_device(device)
    dist.init_process_group("hccl", timeout=timedelta(seconds=120))
    try:
        run(args, device, rank, world)
    finally:
        dist.destroy_process_group()


if __name__ == "__main__":
    main()
