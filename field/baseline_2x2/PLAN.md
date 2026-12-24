# Post hoc 2 x 2 comparison of length and scale estimators: plan

Written 2026-12-24 19:37 ICT, before any of the runs below. This is a post hoc analysis: the field results of configuration D were already known. It does not change the primary result, does not rerun historical versions and is not an independent validation.

| Configuration | measure | ref_method |
| --- | --- | --- |
| A | skeleton_count (skeleton pixels counted) | rect (long side of the reference bar) |
| B | skeleton (geometric skeleton length) | rect |
| C | skeleton_count | rect_minus_width (long side minus short side) |
| D | skeleton | rect_minus_width (default of version 1.3.0) |

- Fixed: the measurement code (version 1.3.0, called through its existing arguments), hue_peaks = circular, all other settings, reference bar 5 m, palette, nearest-hue grouping, software environment.
- Data: the 27 number-erased images (9 systems, 3 annotators), 99 per-color references, reducers by axial length; omitted ducts stay in the references.
- Seeds: cv2.setRNGSeed(seed) immediately before every call; seed 1 is the main comparison, seeds 1-20 show the spread; 4 x 27 x 20 = 2160 calls.
- Check first: configuration D must reproduce the stored results (seeds20_per_colour.csv).
- Outcomes: pooled per-color MAPE; mean and largest absolute error of the image total; images with MAPE <= 5% and no lost color; colors within 5%.
- Contrasts, per image, for image MAPE and absolute total error: geometry B-A and D-C, scale C-A and D-B, interaction (D-C)-(B-A). Negative favors the second method. Median, range and counts of better / unchanged / worse; per system; per seed. "Unchanged" means an absolute change below 0.005 percentage points.
- No significance test: images share drawings and annotators, colors share images, and repeated runs are not independent images.
- Every configuration, failed call and lost color is reported, whichever configuration does best.
