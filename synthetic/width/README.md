# Additional line-width test (48 images): target widths between 3.2 and 5.2 px

Made 2026-12-23. The plan (`PLAN.md`) was written before any length was measured and was not changed.
SHA-256 of PLAN.md: 458c567e064a971aed9a7d8059c18fa18b78237eb2a092d1f35940d10cee0ddf (fixed 2026-12-23 14:14 UTC).
Version 1.3.0 was used unmodified with default settings (SHA-256 of the source file as run: a80b931b16d35a56d1f87296aeb8fe471c037554b911ad83af4ac96041752920; the copy in `code/` differs only in comments and message text, see the top-level README). The images of the sensitivity set were not changed.

## Result
Criterion: MAPE <= 5% and no colour lost, per level (2 layouts, 12 colour values). Width = measured FWHM.

| Target px | Position | FWHM px | 2000 px wide: MAPE, seed 1 | seeds passing | 1000 px wide: MAPE, seed 1 | seeds passing |
|---|---|---|---|---|---|---|
| 3.2 | A | 3.0 | 16.15% FAIL | 0/20 | 15.92% FAIL | 0/20 |
| 3.2 | B | 3.3 | 34.75% FAIL | 0/20 | 34.57% FAIL | 0/20 |
| 3.5 | A | 3.3 | 1.55% pass | 19/20 | 1.74% pass | 18/20 |
| 3.5 | B | 3.6 | 32.14% FAIL | 0/20 | 14.66% FAIL | 0/20 |
| 4.0 | A | 3.9 | 1.92% pass | 20/20 | 1.96% pass | 20/20 |
| 4.0 | B | 4.0 | 1.97% pass | 20/20 | 2.15% pass | 20/20 |
| 4.5 | A | 4.6 | 2.02% pass | 20/20 | 2.14% pass | 20/20 |
| 4.5 | B | 4.3 | 2.03% pass | 20/20 | 2.21% pass | 20/20 |
| 5.0 | A | 5.0 | 1.94% pass | 20/20 | 2.25% pass | 20/20 |
| 5.0 | B | 4.9 | 2.29% pass | 20/20 | 2.37% pass | 20/20 |
| 5.2 | A | 5.0 | 1.86% pass | 20/20 | 2.32% pass | 20/20 |
| 5.2 | B | 5.3 | 2.45% pass | 20/20 | 2.41% pass | 20/20 |

Position A = original coordinates (main result); B = the same network moved by +0.5 px in x and y (secondary). Each MAPE is the mean of the 12 absolute per-colour errors computed from the measured and true lengths in `results_seeds.csv`, rounded once for display.
At and above the 4.0 px target, no colour was lost in any seed or position; the largest single-colour error over all seeds was 5.4% (1000 px wide) and 3.6% (2000 px wide).
At 3.5 px the outcome depends on where the line falls on the pixel grid, so 3.5 px is not a safe width although the main result passes.

## Comparison with the sensitivity set
- Same layouts, colours, order, geometry, reference line and scoring. The drawing method differs: exact-coverage edges here, `cv2.line(..., cv2.LINE_AA)` there, because `cv2.line` takes whole pixels only.
- Check at the low end: sensitivity set, nominal 2 px (FWHM 3.2) fails, MAPE 7.9% (2000) and 8.1% (1000); here 3.2 px fails too, with larger errors (16-35%). The verdict agrees, the size of the error does not.
- Check at the high end: sensitivity set, nominal 3 px (FWHM 5.2) MAPE 2.3% and 2.7%; here 5.2 px 1.86-2.45% and 2.32-2.41%.
- Use the two sets together for pass or fail, not for the size of the error near the limit.

## Limits
- FWHM is read in steps, so it can differ from the drawn width by up to about 0.3 px.
- Two layouts, six colours, two grid positions, sharp edges, white background. The field images generally showed broader edge transitions than these images (width at 20% minus width at 50%: median 1.95 px per piece in the field images; 0.6-1.2 px per image here). The two measures use different aggregation units and the lines were not matched by FWHM, so this result is not shown to hold for real images.

## Files
- `PLAN.md`: the plan, unchanged since it was fixed.
- `images/`: 48 PNG, named `W_w<image width>_t<target>_s<layout>_<position>.png`.
- `ground_truth.csv`: true length per image and color.
- `widths_fwhm.csv`: measured width per image (median, minimum and maximum FWHM over the line pieces, and the median width at 20% of the color strength).
- `results_seeds.csv`: every color for seeds 1 to 20, for the 48 images (`set` = new) and for the nominal 2, 3 and 4 px images of the sensitivity set (`set` = original).
- `summary.csv`: one row per level (image width, target, position).
- `scripts/`: `generate.py`, `measure_width.py`, `run_width.py`, `summarise.py`.

## Reproduction
Run from the top folder of the package, on a copy of this folder if the stored files should be kept, because the last three scripts write into the set folder:
```
python synthetic/width/scripts/generate.py <output folder>
python synthetic/width/scripts/measure_width.py <set folder> [file pattern] [half width of the cross-section in px, default 15]
python synthetic/width/scripts/run_width.py <set folder> synthetic/sensitivity
python synthetic/width/scripts/summarise.py <set folder>
```
The sensitivity-set run used no seed; here `cv2.setRNGSeed` is called before each run, outside the measuring function.
