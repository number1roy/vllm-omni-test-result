# Reused original720P-reference geometry result

This result is reused unchanged from the complete frozen-candidate encoder campaign. It is not a new NPU measurement. Candidate8c8cbaf63ee446a4aea88c3359789b2040136076; frozenmain6159c5029895cd22b531d0516909a7755d042ba5; vLLM0.34; eightAscend910B4ranks; fixedbatch1. Every original arm had two validated warmups and three formal calls. Timing is synchronized rankmax encode_video and excludes DiT,decode,startup.

| Original reference | Frames | Actual aligned encoder W x H | Native256/64 grid | Tuned288/16 grid | Native seconds | Tuned seconds | Component ratio | Latency reduction |
| --- | ---: | --- | --- | --- | ---: | ---: | ---: | ---: |
|720x1280|294|704x1280|7x4=28|5x3=15|15.354314|9.840319|1.560347x|35.91%|

Tile count falls46.43%, with a maximum of4 to2spatial tasks per rank per temporal clip. Exact checkpoint grid calculation is archived in expected-tile-grids.json. Geometry is lossy; the old paired original-reference PSNR/SSIM/videos remain input-specific. This result cannot be relabeled768P. All original evidence remains unchanged.
