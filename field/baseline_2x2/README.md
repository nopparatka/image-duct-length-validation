# Post hoc 2 x 2 comparison of length and scale estimators

Same 27 number-erased field images, 99 per-color references and version 1.3.0 code as the main field test; only two existing arguments of the measurement function change. The comparison was made after the field results were known. The primary result (configuration D) is unchanged. It is not a rerun of historical versions, not an independent validation, and says nothing about manual take-off, polyline tools or CAD. The plan is in `PLAN.md`.

2160 calls (4 configurations, 27 images, 20 seeds): no failed call and no lost color. Configuration D reproduces all 1980 stored values.

| Configuration | A | B | C | D (v1.3.0) |
| --- | --- | --- | --- | --- |
| Length | pixel count | geometric | pixel count | geometric |
| Reference bar | long side | long side | long minus short side | long minus short side |
| Per-color MAPE, seed 1 (range over 20 seeds) | 3.77% (3.77-3.97) | 2.71% (2.69-3.00) | 3.56% (3.53-3.75) | 2.51% (2.47-2.78) |
| Mean absolute error of total | 3.16% (3.14-3.58) | 1.82% (1.79-2.43) | 2.44% (2.42-2.86) | 1.45% (1.42-2.00) |
| Mean signed error of total | -3.15% | -1.62% | -2.17% | -0.63% |
| Largest absolute error of total | 7.35% (7.23-14.53) | 5.85% (5.71-16.16) | 6.61% (6.48-13.87) | 5.09% (4.95-15.51) |
| Images meeting the criterion, of 27 | 18 (16-18) | 23 (22-23) | 20 (19-20) | 24 (23-24) |
| Colors within 5%, of 99 | 75 (75) | 88 (87-88) | 77 (76-77) | 88 (87-89) |
| Images with every color within 5% | 11 (11) | 18 (17-18) | 11 (11) | 17 (17-18) |

Paired differences per image, seed 1, percentage points; negative favors the first-named configuration.

| Outcome | Contrast | Median | Range | Better / unchanged / worse |
| --- | --- | --- | --- | --- |
| Image MAPE | B-A (length) | -0.67 | -4.79 to +0.46 | 15 / 0 / 12 |
| Image MAPE | D-C (length) | -0.70 | -4.84 to +0.31 | 20 / 1 / 6 |
| Image MAPE | C-A (scale) | -0.23 | -0.75 to +0.52 | 18 / 0 / 9 |
| Image MAPE | D-B (scale) | -0.31 | -0.88 to +0.66 | 17 / 0 / 10 |
| Image MAPE | (D-C)-(B-A) | -0.01 | -0.50 to +0.66 | |
| Absolute total error | B-A (length) | -0.17 | -5.12 to +0.52 | 14 / 0 / 13 |
| Absolute total error | D-C (length) | -0.26 | -4.84 to +0.48 | 18 / 0 / 9 |
| Absolute total error | C-A (scale) | -0.77 | -1.25 to +1.08 | 25 / 0 / 2 |
| Absolute total error | D-B (scale) | -0.76 | -1.24 to +1.08 | 18 / 0 / 9 |
| Absolute total error | (D-C)-(B-A) | +0.00 | -0.78 to +2.06 | |

Reading the result:
- The gain from geometric length is uneven. It is large in FCU-211/2, 211/3, 211/4 and newR01 (mean change of image MAPE 1.2 to 4.1 points), which are the four systems with oblique lines (`oblique_share.csv`; 22-85% of the traced length is more than 5 degrees off the image axes). In four of the five systems without oblique lines the mean change is within 0.4 points and mostly in favor of pixel counting under the long-side scale. In FCU-211/1 it is 0.6-0.7 points. The link to line direction was looked for after the results were seen; pixel counting is expected to shorten oblique lines because a diagonal step counts as one pixel.
- The scale correction lengthens every reading by 0.8 to 1.3%. It helps mainly because most totals read short, so it can offset shortfall with other causes, such as omitted ducts, and it makes systems that already read long worse (FCU-211/2, 211/3 and 211/4 with geometric length).
- B is close to D: the same number of colors within 5% and one more image with every color within 5%, but one image fewer meets the criterion.
- The images share drawings and annotators, colors share images, and repeated runs are not independent, so no significance test is given.

Files: `per_colour_runs.csv` (7920 rows, unrounded), `per_image.csv`, `summary_by_configuration.csv`, `paired_differences.csv`, `paired_differences_by_system.csv`, `oblique_share.csv`, `summary.txt` (printed output).

Commands, from the top folder of the package, with the versions in `requirements.txt`:

    python field/scripts/measure_baseline_2x2.py <output csv> [number of processes]
    python field/scripts/analyse_baseline_2x2.py
    python field/scripts/oblique_share.py

`measure_baseline_2x2.py` runs the 2160 calls and writes one row per configuration, image, seed and color (same format as `per_colour_runs.csv`); with the stored images it reproduces `per_colour_runs.csv` byte for byte. `analyse_baseline_2x2.py` reads `field/baseline_2x2/per_colour_runs.csv`, prints the tables above, checks that configuration D equals the stored field results, and stops with an error unless the per-color MAPE (seed 1 and range over 20 seeds), the images meeting the criterion and the colors within 5% agree with the values reported in the paper. `analyse_baseline_2x2.py` and `oblique_share.py` write their output files into `field/baseline_2x2/`, replacing the stored files of the same name (with the stored inputs they are rewritten unchanged). `oblique_share.py` was written after the comparison had been seen; it is descriptive only.
