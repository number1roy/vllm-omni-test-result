# Targeted NPU parity for the doc-only head

- Head: `1482788e7399c02c890fd141de9b8808d60ffa6f`
- Parent: `48acaa5413c7d721dded3fb2c74daca04be8c20e`
- Job: `npuq-4d311de76a7b4ee0b0f9ed985c755fc9` (8 Ascend 910B4 ranks, succeeded/drained, 172.5 s)
- Arms: native 256/16 and K2 256/16, complete frozen latent `[1,24,87,30,54]`
- Parity: full uint8, stream FP32 and RGB hashes are identical:
  - full `4067ea3d1d9689cc16c6832c200e0736a3d5f9799e6a63a62180f7794b1b033a`
  - stream `c75a212a11b79fb3688b9a0490869e29927a0bfa67364f22989e9cfad1c54c4e`
  - frames `05319b14bb709aea8778df6e258de13691f5a5f1c5274c8170ba1ffec640dd24`

This is a targeted reinforcement, not a full NPU campaign rerun. After stripping docstrings, the modified Python files have the same AST as `48acaa54`; see `AST-EQUIVALENCE.json`. The full 48acaa54 evidence remains in the parent evidence folder and release.
