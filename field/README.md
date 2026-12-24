# Field test

Ten duct systems from four drawings were traced in color on a tablet by three annotators (sets 1, 2 and 3), who worked separately. All ten systems were measured. After the results had been seen, one system was excluded because its annotators had not been instructed on ducts that the drawing shows interrupted where other ducts cross them. This package contains the nine systems used in the analysis: 27 images, 99 per-color lengths and a reference length of 274.60 m in total. The images and rows of the excluded system are not included. `scripts/analyse_field.py` also applies an explicit list of the nine systems.

System names: `ME1_AHU2` (ME1 AHU/2), `newR01` (M&E-newR01 A/C), `F-110`, `F-111-1`, `F-111-2` (AIR COND plan), `FCU-211-1` to `FCU-211-4` (drawing 211).

## Images
- `images_as_sent/`: the images given to the measuring function, 2000 px wide (2000 x 1419 px). Each export from the tablet application was rotated to landscape where needed and reduced to 2000 px width with OpenCV `INTER_AREA`. Every image carries the handwritten annotator number in a duct color.
- `images_number_erased/`: the same images with a box around the annotator number painted white (main basis). The boxes are listed in `results/erased_boxes.csv` (pixel rows y0 to y1 and columns x0 to x1, end exclusive).
- Each image has a black reference bar of 5 m.

## Reference lengths
Reference lengths were computed from the DWG geometry as the duct center-line starting at the face of the unit. The discharge taper and any flexible connector attached to the unit are included, elbows are measured on the arc, and reducers and transitions are included. Terminal flexible ducts before the diffusers, grilles and collars are excluded. At a tee the branch is measured to the center-line of the main duct, and the main duct is counted through the junction. The length of a reducer was assigned to a color by hand for each system. The reference of each color includes all duct routes of that color, also segments that an annotator did not draw. The source CAD drawings are not part of this package.

## Files in `results/`
| File | Content |
|---|---|
| `reference_per_colour.csv` | Reference length per system and color, m, as used in scoring |
| `omitted_ducts.csv` | Ducts that an annotator did not draw: system, set, color, length in m. Used only in the secondary analysis, in which this length is subtracted from the reference of that color in that image |
| `erased_boxes.csv` | Box painted white in each image |
| `per_colour.csv` | Measured length and error per image and color, seed 1, both bases |
| `per_image.csv` | Total length, error and per-color MAPE per image, seed 1, both bases (`mape_le_5` = 1 when the MAPE is 5% or less) |
| `seeds20_per_colour.csv`, `seeds20_per_image.csv` | The same for seeds 1 to 20 |

Bases: `number_erased` (main) and `as_sent` (before number removal; the colored number is measured as duct where its color matches).

Some per-color references are stored to three decimals, so sums can differ by about 0.01 m from totals given to two decimals.

## Line width, `line_width/`
- `line_width_pieces.csv`: one row per line piece in the 27 number-erased images of the nine systems (203 pieces): `fwhm_50_px` and `width_20_px` are the median widths at 50% and 20% of the color strength; `centreline_px` is the number of center-line pixels; `profiles` is the number of cross-sections used; `x_min` to `y_max` locate the piece.
- `line_width_per_image.csv`: summary per image.

Method (`scripts/measure_line_width.py`, separate from the measuring function and without effect on any length result):
1. For each color, pixels within 10 OpenCV hue units (20 degrees) of the nominal color and with chroma (maximum minus minimum of R, G, B) above 25. Color strength = chroma divided by its 90th percentile for that color in that image. Colors with fewer than 200 such pixels are skipped.
2. Center line = skeleton of the area at or above 50% strength, cut 7 px around every junction. Pieces shorter than 30 px are dropped.
3. At every fourth center-line pixel with at least 13 center-line pixels within 10 px, a cross-section of plus or minus 15 px is sampled every 0.05 px across the local direction. The width is the unbroken run at or above 50% (or 20%) strength around the center. A piece needs at least 4 cross-sections; its width is their median.

A piece is a stretch of line between junctions, bends of the skeleton or gaps, not a duct, so percentages are of pieces, not of length. On lines of known width between 2 and 8 px the measurement was within 0.3 px; that check is not part of this package.

## Scripts
- `scripts/measure_field.py <seeds> <output csv>`: measures every image of both bases (54 images) with the given seeds (for example `1` or `1-20`) and writes one row per system, set, basis, seed and color (same format as `seeds20_per_colour.csv`). Each cluster returned by the measuring function is assigned to the nearest hue among the colors of that system, using the nominal colors red (245, 10, 10), green (10, 165, 15), blue (15, 10, 225), magenta (240, 10, 185), yellow (230, 200, 10) and cyan (10, 205, 215), and lengths are summed per color.
- `scripts/analyse_field.py [measured csv]`: computes all field statistics for the nine included systems from `results/seeds20_per_colour.csv` or from a re-measured file. It stops with an error unless it finds 9 systems, 27 images, 99 per-color values and 203 line-width pieces.
- `scripts/measure_line_width.py <field folder> <output folder>`: recomputes the line-width tables.

## Measures
- Percentage error = 100 x (measured - reference) / reference, computed in this form. One per-color value lies at exactly 5% in some seeds, so a different but algebraically equal form, such as 100 x (measured / reference - 1), can change the count of colors within 5% by one through floating-point rounding.
- Per-color MAPE of an image = mean absolute percentage error over its colors. The pooled MAPE is the mean over all 99 per-color values. An image meets the criterion when its MAPE is 5% or less and no color is lost.
- Coefficient of variation between annotators = standard deviation (n - 1) of the three totals of a system divided by their mean.
- Bland-Altman limits of agreement of the total length, with three annotators per system as replicates: bias = mean error; SD squared = variance of the nine system mean errors plus two thirds of the mean within-system variance; limits = bias plus or minus 1.96 SD. The 27 images are not independent observations.
