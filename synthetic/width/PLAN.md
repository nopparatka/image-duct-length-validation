# Plan: synthetic line widths between 3.2 and 5.2 px

Written before any length measurement of these images. Not changed afterwards; any deviation is listed in README.md.

**Why.** The original thickness set commanded 2, 3 and 4 px with `cv2.LINE_AA`. Measured widths (FWHM) were 3.2, 5.2 and 5.2 px. The method failed at 3.2 px and passed at 5.2 px; nothing between was tested.

**Images**
- Target true widths: 3.2, 3.5, 4.0, 4.5, 5.0, 5.2 px. The two end levels repeat the measured widths of the original set, to check that the new drawing method is comparable.
- Same as the original set: network layouts (seeds 701 and 702), six colours, joint order, geometry, reference line (same `cv2.line` call), white background, PNG. Widths 2000 and 1000 px.
- Drawing method differs: `cv2.line` accepts whole-pixel thickness only, so each duct line is drawn by exact distance to the segment, coverage = clip(w/2 - distance + 0.5, 0, 1), round ends, blended in the original order.
- Two sub-pixel positions: A = original coordinates (main), B = network shifted by +0.5 px in x and y (secondary). Thin lines may depend on this.
- 6 widths x 2 image sizes x 2 layouts x 2 positions = 48 images.

**Measurement**
- v1.3.0, default settings, reference 10 m, clusters assigned to the nearest true colour in RGB, as in `scripts/run_benchmark.py`.
- FWHM of every image with the script used for the field images.
- Main result: position A, one run per image, `cv2.setRNGSeed(1)`. The original run set no seed.
- Secondary: seeds 1 to 20 for positions A and B, and for the original 2, 3 and 4 px images (read only).

**Criterion (unchanged).** A level passes when the MAPE over all colours and both layouts is <= 5% and no colour is lost (every colour has at least one cluster). The largest single-colour error is reported but not used to decide.

**Reporting.** All levels are reported, including failures. For the 20 seeds: number of seeds in which the level passes, and the median and range of MAPE.
