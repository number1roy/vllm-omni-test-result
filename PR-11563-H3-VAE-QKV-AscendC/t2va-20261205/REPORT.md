# MiniMax-H3 Video VAE AscendC QKV fusion on T2VA

The new input was captured on vLLM-Omni `c8e0e0cfdfd17e07416f0a86dd5f3af5416fad2b` rebased onto `6e60b01c28fc1a6a46fad1c38e5c09399aafe863`. The paired operator is MindIE-SD `d0b5120dbf0938941a9dafdbe49a630aeadcf87c` on `dbf6fb2c1bddd6e43f0d670751aa20c8c4e7b2cd`. Its tested canonical device object has SHA256 `0cc112d5d466b7947691ac80e92aec0c6b461de7179f9102ff9ed36411759db2`. All eight Omni patches are identical to the versions previously published, including the targeted regressions.

## Workload

MiniMax-H3-Whole FL2VA, eight Ascend 910B4 ranks, CANN 9.3, vLLM 0.34, torch-npu 2.10.0.post7. The exact input file and HTTP request are included in the reproduction archive. Seed 42, 20 steps, 480×864, 24 fps and 294 frames.

> Two red balloons float up past a brick building at dawn.

The capture used the stock companion runtime for end-to-end T2VA. The final captured response is 7,067,462 bytes with stereo 32 kHz audio. The fixed T2VA latent is replayed in all decoder arms with FIA enabled. The model stays loaded during each contiguous ABBA window. Each elapsed sample is the maximum of synchronized host times across eight ranks. Two full output-validated scheduler warmups preceded formal timing. Latency excludes DiT, model staging, audio and video encoding.

## Resident Video VAE decode

| Same-window control | Control (s) | Candidate (s) | Mean reduction | Paired blocks |
| --- | ---: | ---: | ---: | ---: |
| FIA only | 3.207857 | 2.814132 | 12.274% | 8/8 positive |
| Previous r8 with FIA | 2.800743 | 2.794217 | 0.233% | 25/32 positive |

The incremental gain versus r8 is 6.526 ms. The paired 99% interval is [3.087, 9.965] ms and the 32-block A/A noise floor is 2.433 ms. The r8 comparison passes the preregistered timing gate.

## Exactness and invocation

Complete FP32 and RGB output storage was compared byte for byte for FIA-only, r8 and the candidate with two repeats per arm. It was identical. In each of the two tensor archives, the `off-0` file contains the complete value shared by all six corresponding samples. The readback JSON maps every arm and repeat to that value and records the file and tensor hashes of all 12 originals. The decoded pair has identical MP4 bytes and the previews were visually inspected.

There are 2,400 raw formal-phase rank records including its local warmups and parity runs. The candidate used deep QKV fusion for every checked attention invocation and FIA had zero fallbacks. Entire-repository tests, CUDA and other devices are outside the verification scope.

## Other executed checks

Focused Omni CPU 116, focused Omni NPU fallback 3, MindIE CPU 24, and MindIE NPU operator 35 passed. All applicable Omni changed-file pre-commit hooks passed. Two earlier T2VA capture attempts returned HTTP 500 due to a missing CANN cache directory and a DiT runtime missing an Eagle operator. These attempts were retained locally and excluded from the table.
