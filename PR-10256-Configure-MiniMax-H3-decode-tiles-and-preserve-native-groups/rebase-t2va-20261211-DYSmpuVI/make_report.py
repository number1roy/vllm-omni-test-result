"""Render the final report from retained full-campaign analysis records."""

import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def yes(value):
    return "yes" if value else "no"


def mean_sd(record, field):
    value = record["summary"][field]
    return f"{value['mean']:.6f} ± {value['stdev']:.6f}"


def main():
    data = json.loads((ROOT / "analysis/RESULTS.json").read_text())
    config = json.loads((ROOT / "experiment.json").read_text())
    records = data["records"]
    assert set(records) == set(config["cases"])
    lines = [
        "# Final-head MiniMax H3 T2VA validation",
        "",
        (
            f"Source head: `{config['sources']['head']['head']}`. Frozen main: "
            f"`{config['sources']['main']['head']}`. The decode-local patch and this report's "
            "predetermined versioned URL are absorbed into the existing final commit; the source retains two commits."
        ),
        "",
        "## Workload and measurement",
        "",
        (
            "All 16 arms use T2VA, the fixed balloon prompt, 20 DiT steps, seed 1101, 294 frames, "
            "24 fps and 12.25 seconds. The 480P canvas is 864×480; 768P is 1344×768. "
            "Each resolution is a separate complete eight-card medium-priority lease, with native-main "
            "controls before and after the candidates. Each resident service completes two full "
            "output-validated warmups and three formal requests. Cross-resolution timings are not compared."
        ),
        "",
        (
            f"Prompt SHA256: `{config['prompt_sha256']}`. Model file identities are in "
            "[MODEL-MANIFEST.json](MODEL-MANIFEST.json); launcher and capture hooks are in "
            "[reproduce](reproduce/). Offline comparison, report and figure scripts are at this report's root."
        ),
        "",
        (
            "The runtime pairs vLLM core `9d86a6a39254f81fc16a0d45b6c1c4c6162f9d27` and Ascend "
            "`d74134525104d95262a61d1970d44152cb2c281a`, Torch/NPU 2.13, CANN 9.0.1 and driver 25.5.0. "
            "Custom Ascend operators are disabled. Both sources use the exact upstream "
            "`pp_transport.AsyncIntermediateTensors` class re-exported at the inherited Omni import "
            "location. This compatibility is outside the frozen source and is identical for both sides."
        ),
        "",
        (
            "Video VAE latency is the maximum of eight per-rank pipeline stage durations per formal request. "
            "HTTP covers serving, generation, audio/video decoding and media encoding. Peak memory is the "
            "maximum across ranks. Warmup2 additionally decodes one canonical T2VA latent through the "
            "complete native and FP32 chunk entry points; formal requests perform no extra decode. "
            "A stable speedup requires separated sample ranges and a mean saving exceeding three times "
            "the larger within-arm range. All three samples and failed gates are retained."
        ),
        "",
        "## Formal timing and memory",
        "",
        "| Arm | Geometry | Stacked | VAE mean ± SD (s) | HTTP mean ± SD (s) | Peak allocated / reserved (MiB) | A/V |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for name in config["cases"]:
        record = records[name]
        geometry = record["schedule"][0]["geometry"]
        allocated = record["summary"]["peak_allocated_mib"]["max"]
        reserved = record["summary"]["peak_reserved_mib"]["max"]
        lines.append(
            f"| {name} | {geometry[0]}/{geometry[1]} | {yes(record['config']['stack'])} | "
            f"{mean_sd(record, 'video_vae_s')} | {mean_sd(record, 'http_s')} | "
            f"{allocated:.1f} / {reserved:.1f} | [MP4](media/{name}.mp4) |"
        )
    lines += [
        "",
        "## Stage attribution",
        "",
        "| Arm | Prompt encode (s) | Diffusion (s) | Video VAE (s) | Audio VAE (s) | Complete decode stage (s) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name in config["cases"]:
        record = records[name]
        values = []
        for suffix in (
            "encode_prompt",
            "diffuse",
            "video_vae.decode_latent",
            "audio_vae.decode_latent",
            "decode",
        ):
            durations = [
                max(
                    rank["stages"][f"MiniMaxH3Pipeline.{suffix}"]
                    for rank in row["rank_stages"]
                )
                for row in record["formal"]
            ]
            values.append(f"{statistics.mean(durations):.6f}")
        lines.append("| " + " | ".join([name, *values]) + " |")
    lines += [
        "",
        (
            "Each stage value is the mean of three formal per-request rank maxima. Decode contains both "
            "VAE stages and their surrounding work; these columns are not additive. Reserved-memory "
            "statistics describe the resident service after its two warmups, including the extra capture "
            "decode in warmup2; allocated peaks are reset and measured on each formal request. They are "
            "Torch allocator measurements, not total card HBM usage."
        ),
        "",
        (
            "Exact formal values, all eight rank records, server inference timing and configuration are in "
            "[RESULTS.json](RESULTS.json)."
        ),
        "",
        "## Independent comparisons and noise gates",
        "",
        "| Reference → candidate | VAE speedup | VAE reduction | VAE gain / threshold (s) | Stable VAE | HTTP reduction | Stable HTTP |",
        "|---|---:|---:|---:|---|---:|---|",
    ]
    for pair in data["comparisons"]:
        vae, http = (pair["timings"][key] for key in ("video_vae_s", "http_s"))
        lines.append(
            f"| {pair['reference']} → {pair['candidate']} | {vae['speedup']:.4f}× | "
            f"{vae['reduction_pct']:.3f}% | {vae['gain_s']:.6f} / {vae['noise_threshold_s']:.6f} | "
            f"{yes(vae['stable_speedup'])} | {http['reduction_pct']:.3f}% | {yes(http['stable_speedup'])} |"
        )
    lines += [
        "",
        (
            "A negative reduction denotes slower execution. Geometry and packing have separate controls; "
            "packing claims compare the same geometry and stacking mode. The baseline brackets must be "
            "considered when interpreting main-versus-head differences. Observed improvements that fail "
            "the gate are not described as stable speedups."
        ),
        "",
        "## Complete output parity and quality",
        "",
        "| Reference → candidate | Fixed latent | Native bytes | FP32 chunk bytes | Pre-codec PSNR / SSIM | Delivered PSNR / SSIM (3 pairs) | Audio PCM bytes |",
        "|---|---|---|---|---|---|---|",
    ]
    for pair in data["comparisons"]:
        quality = pair["fixed_latent_precodec_quality"]
        delivered = pair["delivered_video"]
        rows = "; ".join(f"{x['psnr']} / {x['ssim']:.6f}" for x in delivered)
        lines.append(
            f"| {pair['reference']} → {pair['candidate']} | {yes(pair['fixed_latent_identical'])} | "
            f"{yes(pair['native_output']['bit_exact'])} | {yes(pair['fp32_stream']['bit_exact'])} | "
            f"{quality['psnr']} / {quality['ssim']:.6f} | {rows} | "
            f"{yes(all(x['audio_pcm']['bit_exact'] for x in delivered))} |"
        )
    lines += [
        "",
        (
            "Parity checks cover all frames of the complete native uint8 output and all FP32 chunk "
            "output bytes, with a canonical latent shared within each resolution. Geometry changes are "
            "lossy. PSNR/SSIM are measured over all 294 aligned RGB frames, separately before codec "
            "and on delivered MP4s. Audio PCM compares the complete decoded AAC stream in float32; "
            "this does not claim bitwise identity of an uncaptured Audio VAE floating-point tensor."
        ),
        "",
        (
            "[Fixed-latent viewing copies](fixed-latent-previews/) and [per-frame quality logs](metrics/) "
            "retain the before/after comparisons. Original full delivered A/V outputs are in [runs](runs/), "
            "with viewing copies under 10 MB in [media](media/). "
            "The retained full raw outputs, requests, probes and logs are enumerated by the artifact manifest."
        ),
        "",
        "## Validation and limits",
        "",
        (
            "Final paired-runtime regression: 608 passed, 39 marker deselections and 15 warnings. Existing "
            "test assertions and thresholds were not weakened. Every successful formal request is checked "
            "for full 294-frame decode, 24 fps, the expected canvas, stereo 32 kHz audio and A/V "
            "start/duration differences at most 0.1 seconds; all eight memory and VAE rank records are required."
        ),
        "",
        (
            "Prior failed runtime/setup and capture synchronization attempts are preserved separately and "
            "excluded from the successful comparison groups. Results qualify this model, prompt, seed, "
            "shape, dtype, eight-rank topology and paired runtime. They do not establish universal speedups "
            "or an acceptance threshold for visual quality. Local media decoding and visual inspection "
            "are distinct from GitHub page playback verification."
        ),
        "",
    ]
    (ROOT / "analysis/REPORT.md").write_text("\n".join(lines))
    print(ROOT / "analysis/REPORT.md")


if __name__ == "__main__":
    main()
