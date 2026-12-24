# Synthetic development set (41 images)

Synthetic images with exact ground truth, used while the measuring algorithm was developed (versions 1.0.0 to 1.3.0).

## Images
- 2000 x 1400 px, white background, anti-aliased lines drawn with OpenCV (`cv2.LINE_AA`), no black or grey on the duct lines.
- Scale: a black reference line at the bottom right, `ref_px_true` pixels long end to end, is defined as `ref_length_m` meters. The default is 400 px = 10 m, that is 0.025 m/px.
- Ground truth per color = the center-line length between the drawn end points, summed over all segments of that color.
- One factor is varied at a time. Defaults: line thickness 12 px (nominal), reference line 400 px, PNG.

| Group | Factor | Levels |
|---|---|---|
| A | Line angle (degrees) | 0, 15, 30, 45, 60, 75, 90 |
| B | Line thickness (px, nominal) | 4, 8, 12, 20, 30 |
| C | Resolution (long side, px) | 500, 700, 1000, 1500, 2000 |
| D | Number of colors | 2, 4, 6, 8, 10 |
| E | Duct network layout with tees and bends | 5 layouts |
| F | Reference line length (px) | 100, 200, 400, 800 |
| G | JPEG quality | 95, 75, 50, 30 |
| H | Hand-drawn wobble (amplitude, px) | 2, 5, 10 |
| I | Similar hues | 3 sets |

Thicknesses are the values passed to `cv2.line`; with anti-aliasing the measured width (FWHM) is larger.

## Files
- `images/`: 41 images (37 PNG, 4 JPEG).
- `ground_truth.csv`: one row per image and color (226 rows): image, group, param, color, hex, true_length_m, ref_length_m, ref_px_true, img_w, img_h.
- `results_v1.0.0.csv` to `results_v1.3.0.csv`: measured length per image and color for each algorithm version: true_length_m, measured_length_m, error_pct = 100 x (measured - true) / true, n_clusters_for_colour (0 = color lost), m_per_px, k_used, error (message if the image could not be measured).
- `scripts/generate.py`: creates the images and `ground_truth.csv`.
- `scripts/run_benchmark.py`: measures every image and writes a results file.

## Scoring
Each cluster returned by the measuring function is assigned to the true color with the smallest RGB distance, and the lengths of clusters assigned to the same color are summed.

## Reproduction
```
python synthetic/development/scripts/generate.py <output folder>
python synthetic/development/scripts/run_benchmark.py synthetic/development <results file name> [seed or none] [options as JSON]
```
Version 1.3.0 is the default. Earlier versions: `'{"measure": "skeleton_count", "ref_method": "rect", "hue_peaks": "linear"}'` (1.0.0), `'{"ref_method": "rect", "hue_peaks": "linear"}'` (1.1.0), `'{"hue_peaks": "linear"}'` (1.2.0).

The stored results were produced in one run per image without a fixed seed. A re-run without a seed can therefore differ slightly from the stored values.

## Limits
The images are cleaner than real drawings: there are no architectural lines, text or perspective distortion. The set shows the limits of the algorithm, not the accuracy on real drawings.
