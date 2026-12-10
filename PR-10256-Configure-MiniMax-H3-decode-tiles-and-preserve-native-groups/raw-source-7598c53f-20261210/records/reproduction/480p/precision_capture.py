"""Preserve complete pre-quantization video streams and their byte identity."""

import hashlib
from pathlib import Path

import torch


def tensor_sha256(value: torch.Tensor) -> str:
    """Hash the contiguous raw bytes of a CPU tensor, including signed zero."""
    return hashlib.sha256(value.contiguous().view(torch.uint8).numpy()).hexdigest()


class ChunkCapture:
    """Own FP32 chunks until a complete BCTHW video is verified and saved."""

    def __init__(self, expected_shape: tuple[int, ...]) -> None:
        """Set the complete video shape and start an empty owned chunk stream."""
        self.expected_shape = expected_shape
        self.chunks: list[torch.Tensor] = []

    def __call__(self, value: torch.Tensor) -> None:
        """Copy one finite FP32 BCTHW chunk before its producer reuses storage."""
        assert value.ndim == 5 and value.dtype == torch.float32
        host = value.detach().to(device="cpu", copy=True).contiguous()
        assert torch.isfinite(host).all()
        self.chunks.append(host)

    def finish(self, path: Path | None = None) -> dict:
        """Verify completeness and return raw identities, optionally saving FP32."""
        video = torch.cat(self.chunks, dim=2).contiguous()
        assert tuple(video.shape) == self.expected_shape
        result = {
            "shape": list(video.shape),
            "dtype": str(video.dtype),
            "bytes": video.numel() * video.element_size(),
            "sha256": tensor_sha256(video),
            "chunks": [
                {
                    "shape": list(chunk.shape),
                    "dtype": str(chunk.dtype),
                    "sha256": tensor_sha256(chunk),
                }
                for chunk in self.chunks
            ],
        }
        if path is not None:
            torch.save(video, path)
        return result


def assert_stream_equal(reference: dict, current: dict) -> None:
    """Reject changed FP32 bytes, shape, dtype, or native chunk boundaries."""
    assert reference == current, "The pre-quantization video streams differ"
