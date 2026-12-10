"""Keep the real VAE resident across scheduler-validated warmup and formal calls."""

import argparse
import hashlib
import importlib
import json
import os
import time
from pathlib import Path

import numpy as np
import torch
import torch.distributed as dist
import torch_npu

from vllm_omni.diffusion.distributed.parallel_state import (
    destroy_distributed_environment,
    get_world_group,
    init_distributed_environment,
)
from vllm_omni.diffusion.models.minimax_h3 import vae


ROOT = Path(__file__).resolve().parent


def fingerprint(value):
    value = value.detach().contiguous().cpu()
    return {"shape": list(value.shape), "dtype": str(value.dtype),
            "bytes": value.numel() * value.element_size(),
            "sha256": hashlib.sha256(value.view(torch.uint8).numpy().tobytes()).hexdigest()}


def write(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2) + "\n")
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", required=True)
    args = parser.parse_args()
    config = json.loads((ROOT / "config.json").read_text())
    arm = config["arms"][args.arm]
    folder = ROOT / "io" / args.arm
    rank, world = int(os.environ["RANK"]), int(os.environ["WORLD_SIZE"])
    device = torch.device("npu", int(os.environ["LOCAL_RANK"]))
    torch.npu.set_device(device)
    init_distributed_environment(world_size=world, rank=rank, local_rank=device.index, backend="hccl")
    group = get_world_group()
    assert Path(vae.__file__).resolve().is_relative_to(ROOT / "sources" / arm["source"])
    options = {} if arm["source"] == "main" else {"additional_config": {
        "video_vae_encode": {"tile_batch_size": arm["batch"], "tile_size": arm["geometry"][0],
                             "tile_min_overlap": arm["geometry"][1]}}}
    model = vae.MiniMaxH3VideoVAE(config["model"], device=device, encode_only=True,
                                trust_remote_code=True, **options)
    model.set_parallel_size(world, process_group=group.device_group)
    native = model.model
    package = model.remote.__class__.__module__.rsplit(".", 1)[0]
    distribution = importlib.import_module(package + ".vae_module").DiagonalGaussianDistribution
    references, last = {}, None
    dist.barrier(group=group.cpu_group)
    if rank == 0:
        write(folder / "ready.json", {"arm": args.arm, "world": world, "source": vae.__file__,
                                      "torch": torch.__version__, "torch_npu": torch_npu.__version__,
                                      "devices": os.environ["ASCEND_RT_VISIBLE_DEVICES"]})
    try:
        while True:
            request_path = folder / "request.json"
            if not request_path.exists():
                time.sleep(0.02)
                continue
            request = json.loads(request_path.read_text())
            if request["id"] == last:
                time.sleep(0.02)
                continue
            last = request["id"]
            if request["operation"] == "stop":
                break
            rows = []
            for case in config["cases"]:
                frames = np.memmap(case["file"], mode="r", dtype=np.uint8, shape=tuple(case["shape"]))
                captured, forward_shapes, captured_layout = {}, [], {}
                temporal, sample = native.encode_temporal, distribution.sample
                capture = request["capture"]

                def capture_temporal(value):
                    assert (native.tile_size, native.tile_overlap_min) == tuple(arm["geometry"])
                    row_tiles, row_lengths, row_overlaps = native.split_tiles(int(value.shape[-2]), False)
                    column_tiles, column_lengths, column_overlaps = native.split_tiles(int(value.shape[-1]), False)
                    captured_layout.update(
                        height=int(value.shape[-2]), width=int(value.shape[-1]),
                        rows=len(row_tiles), columns=len(column_tiles),
                        tile_count=len(row_tiles) * len(column_tiles),
                        tile_size=native.tile_size, minimum_overlap=native.tile_overlap_min,
                        row_starts=row_tiles, column_starts=column_tiles,
                        row_lengths=row_lengths, column_lengths=column_lengths,
                        row_overlaps=row_overlaps, column_overlaps=column_overlaps,
                        parallel_tiling=bool(native.parallel_tiling),
                    )
                    result = temporal(value)
                    captured["moments"] = result.detach().cpu()
                    return result

                def capture_sample(self, generator=None):
                    result = sample(self, generator)
                    captured["sampled_latent"] = result.detach().cpu()
                    return result

                def count_forward(module, values):
                    forward_shapes.append(list(values[0].shape))

                hook = None
                if capture:
                    native.encode_temporal, distribution.sample = capture_temporal, capture_sample
                    hook = native.encoder.register_forward_pre_hook(count_forward)
                try:
                    dist.barrier(group=group.cpu_group)
                    torch.npu.synchronize()
                    torch.npu.reset_peak_memory_stats(device)
                    start = time.perf_counter()
                    value, shape = model.encode_video(frames)
                    torch.npu.synchronize()
                    seconds = time.perf_counter() - start
                    peak = torch.npu.max_memory_allocated(device)
                finally:
                    if hook is not None:
                        hook.remove()
                        native.encode_temporal, distribution.sample = temporal, sample
                assert torch.isfinite(value).all() and value.numel() > 0 and value.shape[1] == 96
                repeat = case["name"] not in references or torch.equal(value, references[case["name"]])
                if capture:
                    captured["conditioning"] = value
                    assert all(torch.isfinite(v).all() for v in captured.values())
                    references[case["name"]] = value.clone()
                    if rank == 0:
                        torch.save(captured, folder / (case["name"] + "-raw.pt"))
                metadata = {"case": case["name"], "rank": rank, "seconds": seconds,
                            "peak_allocated_bytes": peak, "finite": True, "repeat_bitwise": repeat,
                            "conditioning": fingerprint(value), "latent_shape": list(shape),
                            "forward_shapes": forward_shapes}
                if capture:
                    metadata["raw"] = {key: fingerprint(v) for key, v in captured.items()}
                    metadata["tile_layout"] = captured_layout
                gathered = [None] * world
                dist.all_gather_object(gathered, metadata, group=group.cpu_group)
                if rank == 0:
                    assert len({v["conditioning"]["sha256"] for v in gathered}) == 1
                    rows.append({"case": case["name"], "rank_max_seconds": max(v["seconds"] for v in gathered),
                                 "ranks": gathered})
            if rank == 0:
                write(folder / (request["id"] + ".json"), {"arm": args.arm, "request": request, "cases": rows})
    finally:
        destroy_distributed_environment()


if __name__ == "__main__":
    main()
