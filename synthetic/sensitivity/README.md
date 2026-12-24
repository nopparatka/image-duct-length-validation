# Sensitivity set (188 images)

Synthetic images for the operating limits of version 1.3.0: line width, hue gap, brightness difference and parallel lines. One factor is varied at a time. The algorithm was run with its default settings.

## Images
- White background, anti-aliased lines (`cv2.LINE_AA`, sub-pixel coordinates), black reference line of 10 m. Image width 2000 px (1400 px high) or, in the line-width group, also 1000 px (700 px high); the geometry is drawn directly at the smaller size, not resampled.
- Ground truth per color = center-line length of the drawn polylines.
- The thickness in `line_px` is the value passed to `cv2.line` (nominal). The measured width is in `widths_fwhm_T.csv`.

| Group | Factor | Levels | Images |
|---|---|---|---|
| T | Line thickness (nominal px), 6 colors, 2 layouts | 2000 px wide: 2, 3, 4, 6, 8, 12, 16, 20, 30; 1000 px wide: 1, 2, 3, 4, 6, 8, 10, 15 | 34 |
| H | Hue gap (degrees) with 2, 4 or 6 colors, 3 layouts | 4, 6, 8, 10, 12, 15, 20, 25 | 72 |
| H | Hue gap (degrees) with 9 or 10 colors, 3 layouts | 6, 8, 10, 12, 15, 20, 25, 30, 36 | 54 |
| V | Same hue, different brightness (V = 0.9 against 0.75, 0.60 or 0.45) with 2, 6 or 10 colors, 2 layouts | | 18 |
| P | Parallel lines, 10 px, same or different color, clear gap 0, 0.5, 1, 2 or 3 times the thickness; three pairs per image (horizontal, vertical, 45 degrees) | | 10 |

Colors in groups H and V are defined in HSV with S = 1 and V = 0.9 unless stated otherwise.

## Files
- `images/`: 188 PNG images.
- `ground_truth.csv`: one row per image and color (1,128 rows), with line_px, line_ratio_pct (100 x line_px / image width), n_segments and, where relevant, hue_gap_deg, n_colours, base_hue, gap_factor.
- `results_v1.3.0.csv`: measured length per image and color (same columns as in the development set).
- `summary_v1.3.0.csv`: one row per group and level: mean error, MAPE, largest absolute error, share of colors within 5%, colors lost.
- `widths_fwhm_T.csv`: measured line width (FWHM) of the 34 images of group T, made for this package from the stored images with `synthetic/width/scripts/measure_width.py` and a cross-section of plus or minus 25 px (columns as in `synthetic/width/widths_fwhm.csv`). With the default of plus or minus 15 px, the width of the nominal 30 px lines is cut off at 30.0 px; all other values are the same with both settings.
- `scripts/generate.py`, `scripts/run_benchmark.py`, `scripts/summarise.py`.

## Scoring
Clusters are assigned to the true color with the smallest RGB distance and summed. A level meets the criterion when the MAPE over all colors of its images is 5% or less and no color is lost.

## Reproduction
```
python synthetic/sensitivity/scripts/generate.py <output folder>
python synthetic/sensitivity/scripts/run_benchmark.py synthetic/sensitivity <results file name>
python synthetic/sensitivity/scripts/summarise.py synthetic/sensitivity <results file name> <summary file name>
python synthetic/width/scripts/measure_width.py <copy of this folder> "T_*.png" 25
```
The stored results come from one run per image without a fixed seed, so a re-run can differ slightly. `summarise.py` recomputes the summary from the rounded errors in the results file; values can differ from the stored summary by 0.001 in the last digit.

## Limits
Synthetic images with uniform solid colors. Interactions between factors and seven or eight colors were not tested. The results apply to version 1.3.0 only.
