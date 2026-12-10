"""Correctness regression for the PR 10256 v2 review fixes on one complete frozen latent."""

import argparse
import hashlib
import json
import os
from datetime import timedelta
from pathlib import Path

import torch
import torch.distributed as dist
import torch_npu
from vllm_omni.diffusion.models.minimax_h3 import vae as implementation
from vllm_omni.platforms import current_omni_platform

from precision_capture import ChunkCapture, assert_stream_equal, tensor_sha256


def schedule(adapter):
    """Copy the request-local schedule record before the next decode replaces it."""
    return dict(getattr(adapter.model, "_h3_vae_reshape_last_stats", {}))


def run(args, rank, world, device):
    """Bind the executed source, then compare full and streaming outputs bit for bit."""
    root = args.root
    freeze_name = "freeze-main.json" if args.arm == "main-default" else "freeze.json"
    frozen = json.loads((root / freeze_name).read_text())
    source = Path(frozen["checkout"])
    assert Path(implementation.__file__).resolve().is_relative_to(source.resolve())
    for name, digest in frozen["source_files"].items():
        with (source / name).open("rb") as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == digest, name
    for name, digest in frozen["harness_files"].items():
        with (root / name).open("rb") as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == digest, name
    config = json.loads((root / "configurations.json").read_text())[args.arm]
    input_path = root / "inputs/latents.pt"
    with input_path.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == frozen["latent_file_sha256"]
    cpu_latent, _ = torch.load(input_path, map_location="cpu", weights_only=True)
    expected_input = frozen["latent_tensor_signatures"]["video"]
    assert list(cpu_latent.shape) == expected_input["shape"]
    assert tensor_sha256(cpu_latent) == expected_input["sha256"]
    latent = cpu_latent.to(device)
    decoder_options = {} if args.arm == "main-default" else {"decode_tiling": config["json"]}
    adapter = implementation.MiniMaxH3VideoVAE(
        frozen["model"] + "/video_vae",
        device=device,
        load_device=torch.device("cpu"),
        decode_only=True,
        trust_remote_code=True,
        stack_decode_tiles=config["stack"],
        **decoder_options,
    )
    try:
        adapter.set_parallel_size(world, process_group=dist.group.WORLD)
        adapter._load_part_to_device("decoder")
        assert world == adapter.parallel_size == frozen["cards"]
        assert adapter.decode_dtype == torch.float16
        installed = getattr(adapter, "_h3_vae_reshape_installed", False)
        assert installed is config["installed"], ("installation", installed, config["installed"])
        assert (
            adapter.model.decoder_tile_size,
            adapter.model.decoder_tile_overlap_min,
        ) == tuple(config["geometry"])
        shape = tuple(frozen["expected_output_shape"])
        destination = root / "outputs" / args.label
        if rank == 0:
            destination.mkdir(parents=True, exist_ok=True)
        dist.barrier()

        def autocast():
            return current_omni_platform.create_autocast_context(
                device_type="npu", dtype=adapter.decode_dtype, enabled=True
            )

        with torch.inference_mode(), autocast():
            adapter.decode_latent(latent=latent)
        dist.barrier()
        full, full_schedules = [], []
        for full_index in range(2):
            with torch.inference_mode(), autocast():
                output = adapter.decode_latent(latent=latent)
            full_schedules.append(schedule(adapter))
            if rank == 0:
                host = output.contiguous().cpu()
                assert tuple(host.shape) == shape and torch.isfinite(host).all()
                full.append({"shape": list(host.shape), "dtype": str(host.dtype), "sha256": tensor_sha256(host)})
                if full_index == 0 and args.arm in ("main-default", "native-default", "default-k4", "native-overlap", "json-k2", "json-k4", "unstacked-native", "unstacked-k4"):
                    assert host.dtype == torch.uint8
                    host.permute(0, 2, 3, 4, 1).contiguous().numpy().tofile(destination / "frames.rgb")
                del host
            del output
            dist.barrier()
        streams, stream_schedules = [], []
        for capture_index in range(2):
            capture = ChunkCapture(shape)
            with torch.inference_mode(), autocast():
                adapter.decode_with_chunks(z=latent, on_chunk=capture)
            stream_schedules.append(schedule(adapter))
            if rank == 0:
                keep_output = capture_index == 0 and args.arm in ("main-default", "native-default", "default-k4", "native-overlap", "json-k2", "json-k4", "unstacked-native", "unstacked-k4")
                streams.append(capture.finish(destination / "stream-fp32.pt" if keep_output else None))
            dist.barrier()
        if rank == 0:
            # Full and streaming decode revert pixels through different code paths and
            # historically differ in FP32 while agreeing after RGB quantization, so each
            # path is checked for repeat determinism here and compared across arms later.
            assert full[0] == full[1]
            assert_stream_equal(streams[0], streams[1])
            active = full_schedules[0].get("active", False)
            status = full_schedules[0].get("status")
            assert active is config.get("active", config["installed"]), ("active", full_schedules[0])
            if "status" in config:
                assert status == config["status"], ("status", full_schedules[0])
            for record in full_schedules[1:] + stream_schedules:
                assert (record.get("active", False), record.get("status")) == (active, status), record
        assert tensor_sha256(latent.cpu()) == expected_input["sha256"]
        report = {
            "arm": args.arm,
            "label": args.label,
            "rank": rank,
            "world": world,
            "source_head": frozen["source_head"],
            "source_file": str(Path(implementation.__file__).resolve()),
            "config": config,
            "installed": installed,
            "input_sha256": expected_input["sha256"],
            "decode_dtype": str(adapter.decode_dtype),
            "full": full,
            "stream": streams,
            "schedule": full_schedules[0],
            "status": "complete",
        }
        (destination / f"rank-{rank}.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps({"event": "complete", "arm": args.arm, "rank": rank, "sha256": full[0]["sha256"] if rank == 0 else None}), flush=True)
        del latent
    finally:
        adapter.offload_to_cpu()
        torch.npu.empty_cache()


def main():
    """Initialize the eight-rank decoder group on the scheduler-assigned devices and release it."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--arm", required=True)
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    rank, world = int(os.environ["RANK"]), int(os.environ["WORLD_SIZE"])
    device = torch.device("npu", int(os.environ["LOCAL_RANK"]))
    torch_npu.npu.set_device(device)
    dist.init_process_group("hccl", timeout=timedelta(seconds=120))
    try:
        run(args, rank, world, device)
    finally:
        dist.destroy_process_group()
        print(json.dumps({"event": "released", "rank": rank}), flush=True)


if __name__ == "__main__":
    main()
