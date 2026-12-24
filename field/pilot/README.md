# Pilot images (one system, before the field test)

The pilot used one duct system that is not part of the nine-system field test. Its images were used to set the annotation procedure (line thickness and image width) before the field test started. The results below were measured again later, after the procedure had been set, with the unmodified measuring code in `code/`, default settings, a reference bar of 5.00 m and clusters assigned to the nearest nominal hue, as for the field images.

Reference length per colour (from the drawing, starting at the unit face): red 3.259 m, green 3.076 m, blue 6.684 m, magenta 13.466 m; total 26.485 m.

## Images

| Image | Description | Width (px) |
|---|---|---|
| round1_annotator1 | round 1, thin lines, as received | 1415 |
| round1_annotator2 | round 1, as received, no reference line drawn | 1490 |
| round1_annotator3 | round 1, as received | 1383 |
| round2_annotator1 | round 2, thicker lines; scored as received and with the label box erased (rows 0-129, columns 0-259) | 1402 |
| round3_page | round 3, whole A4 page shared as PNG (3570 x 5033 px), rotated 90 degrees counter-clockwise and downscaled with area averaging to the widths listed in the files | 1200-5033 |

The five pilot images themselves are not included in this release. Only the measured lengths are given.

## Scoring

- Error of one colour: 100 x (measured - reference) / reference.
- Total error: the same formula on the sum of all colours.
- MAPE: mean of the absolute colour errors of one image and run.
- `mape_le_5` is 1 when MAPE is at most 5%.

## Seeds

The k-means step depends on the random number generator. Each image was run with seeds 1 to 20 (`cv2.setRNGSeed`), except the full-size round 3 page (5033 px), which was run with seeds 1 to 5. For round1_annotator2 the program found no reference line in any run, so no length is reported and the `note` column says so.

## Files

- `pilot_per_colour.csv`: one row per image, basis, width, seed and colour, with reference length, measured length and error (%). 740 rows.
- `pilot_per_run.csv`: one row per image, basis, width and seed, with total measured length, total error (%), MAPE (%), the MAPE <= 5% flag and a note. 205 rows.
