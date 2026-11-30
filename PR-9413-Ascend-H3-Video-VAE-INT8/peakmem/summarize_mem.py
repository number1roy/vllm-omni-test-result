"""Summarize per-arm HBM peaks and subtract the pre-service baseline."""

import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def vae_windows(server_log):
    spans = []
    for line in server_log.read_text(errors="ignore").splitlines():
        match = re.search(
            r"INFO (\d{2}-\d{2} \d{2}:\d{2}:\d{2}).*video_vae\.decode_latent took ([\d.]+)s", line
        )
        if match:
            end = datetime.strptime("2026-" + match.group(1), "%Y-%m-%d %H:%M:%S").timestamp()
            spans.append((end - float(match.group(2)), end))
    if not spans:
        return []
    spans.sort()
    windows = [list(spans[0])]
    for start, end in spans[1:]:
        if start - windows[-1][1] <= 30:
            windows[-1][1] = max(windows[-1][1], end)
        else:
            windows.append([start, end])
    return [tuple(window) for window in windows]


def peak_wall(samples, start, end, cards):
    selected = [row["hbm_mb"] for row in samples if start <= row["wall"] <= end and cards <= set(row["hbm_mb"])]
    if not selected:
        return None
    return {
        "per_card_mb": {str(card): max(row[card] for row in selected) for card in sorted(cards)},
        "max_card_mb": max(row[card] for row in selected for card in cards),
        "sum_cards_mb": max(sum(row[card] for card in cards) for row in selected),
    }


def hbm_from_npu_smi(path):
    text = path.read_text()
    usage = {}
    for block in re.split(r"\+={20,}\+", text):
        if "910B4" not in block:
            continue
        lines = [line for line in block.splitlines() if line.strip().startswith("|")]
        if len(lines) < 2:
            continue
        card = re.match(r"\|\s*(\d+)\s+", lines[0])
        pairs = re.findall(r"(\d+)\s*/\s*(\d+)", lines[1])
        if card and pairs:
            usage[int(card.group(1))] = int(pairs[-1][0])
    return usage


def peak(samples, cards):
    selected = [row["hbm_mb"] for row in samples if cards <= set(row["hbm_mb"])]
    if not selected:
        return None
    return {
        "per_card_mb": {str(card): max(row[card] for row in selected) for card in sorted(cards)},
        "max_card_mb": max(row[card] for row in selected for card in cards),
        "sum_cards_mb": max(sum(row[card] for card in cards) for row in selected),
    }


def subtract(peak_row, baseline):
    if peak_row is None:
        return None
    per_card = {card: peak_row["per_card_mb"][str(card)] - baseline.get(int(card), 0) for card in sorted(baseline)}
    return {
        "per_card_mb": {str(card): value for card, value in per_card.items()},
        "max_card_mb": max(per_card.values()),
        "sum_cards_mb": sum(per_card.values()),
    }


def main():
    summary = {}
    for arm_dir in sorted((ROOT / "service").iterdir()):
        if not arm_dir.is_dir():
            continue
        launch = json.loads((arm_dir / "launch.json").read_text())
        cards = set(map(int, launch["visible"].split(",")))
        baseline = hbm_from_npu_smi(arm_dir / "npu-before.log")
        samples = json.loads((arm_dir / "memory-samples.json").read_text())["samples"]
        for sample in samples:
            sample["hbm_mb"] = {int(card): value for card, value in sample["hbm_mb"].items()}
        whole = peak(samples, cards)
        windows = vae_windows(arm_dir / "server.log")
        vae_rows = [
            {
                "start": window[0],
                "end": window[1],
                "seconds": window[1] - window[0],
                "peak": peak_wall(samples, *window, cards),
            }
            for window in windows
        ]
        formal_vae = vae_rows[-1] if vae_rows else None
        requests = {}
        for request_path in sorted(arm_dir.glob("request-*.json")):
            row = json.loads(request_path.read_text())
            requests[row["kind"]] = row
        formal = requests.get("formal", {})
        summary[arm_dir.name] = {
            "cards": sorted(cards),
            "baseline_mb": {str(card): baseline.get(card) for card in sorted(cards)},
            "whole_service": whole,
            "whole_service_attributed": subtract(whole, baseline),
            "formal_request": formal.get("memory"),
            "formal_request_attributed": subtract(formal.get("memory"), baseline),
            "warmup_request": requests.get("warmup", {}).get("memory"),
            "vae_decode_windows": vae_rows,
            "vae_decode_formal": formal_vae,
            "vae_decode_formal_attributed": subtract(formal_vae["peak"], baseline) if formal_vae else None,
        }
    (ROOT / "memory-summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")

    lines = [
        "| Arm | Baseline max (MB) | Whole-service peak max (MB) | Attributed whole max (MB) | Formal peak max (MB) | Attributed formal max (MB) | Formal 8-card sum (MB) | Attributed formal sum (MB) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for arm, row in summary.items():
        baseline_max = max(row["baseline_mb"].values())
        whole = row["whole_service"]["max_card_mb"]
        whole_attr = row["whole_service_attributed"]["max_card_mb"]
        formal = row["formal_request"]["max_card_mb"]
        formal_attr = row["formal_request_attributed"]["max_card_mb"]
        formal_sum = row["formal_request"]["sum_cards_mb"]
        formal_attr_sum = row["formal_request_attributed"]["sum_cards_mb"]
        lines.append(
            f"| {arm} | {baseline_max} | {whole} | {whole_attr} | {formal} | {formal_attr} | {formal_sum} | {formal_attr_sum} |"
        )
    (ROOT / "memory-summary.md").write_text("\n".join(lines) + "\n")

    vae_lines = [
        "| Arm | VAE window (s) | VAE-window peak max (MB) | Attributed VAE peak max (MB) | VAE-window 8-card sum (MB) | Attributed VAE sum (MB) |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for arm, row in summary.items():
        formal_vae = row["vae_decode_formal"]
        vae_attr = row["vae_decode_formal_attributed"]
        if not formal_vae:
            vae_lines.append(f"| {arm} | n/a | n/a | n/a | n/a | n/a |")
            continue
        vae_lines.append(
            f"| {arm} | {formal_vae['seconds']:.3f} | {formal_vae['peak']['max_card_mb']} | "
            f"{vae_attr['max_card_mb']} | {formal_vae['peak']['sum_cards_mb']} | {vae_attr['sum_cards_mb']} |"
        )
    (ROOT / "memory-summary-vae.md").write_text("\n".join(vae_lines) + "\n")
    print("\n".join(vae_lines))


if __name__ == "__main__":
    main()
