# Open-Source Image-Based Quantity Take-Off of HVAC Duct Lengths from Color-Annotated Drawings: code and data

This package contains the image-measuring code, the synthetic test images, the field-test images and the scripts that reproduce the reported results of the paper "Open-Source Image-Based Quantity Take-Off of HVAC Duct Lengths from Color-Annotated Drawings".

## Contents

| Folder | What it holds |
|---|---|
| `code/` | `Image_based_measure_function.py`, version 1.3.0 of the measuring algorithm, and its change log |
| `synthetic/development/` | 41 synthetic images used during development of the algorithm, with ground truth and results of versions 1.0.0 to 1.3.0 |
| `synthetic/sensitivity/` | 188 synthetic images for line width, hue gap, brightness and parallel lines, with ground truth and results of version 1.3.0 |
| `synthetic/width/` | 48 synthetic images of the additional line-width test (target widths 3.2 to 5.2 px), with the plan, widths and results for seeds 1 to 20 |
| `field/` | Field-test images of the nine analyzed duct systems, each traced by three annotators, reference lengths per color, measured lengths, line widths and the analysis scripts |
| `field/pilot/` | Measured lengths of the pilot images of one further system, used to set the annotation procedure before the field test (images not included) |

Each folder has its own README with the file formats.

## Software

Python 3.13 with the packages in `requirements.txt`. The reported results were produced with Python 3.13.18, NumPy 2.5.3, OpenCV 5.1.0, scikit-image 0.26.0 and SciPy 1.18.1. The algorithm uses k-means clustering with random initialization. The measuring function itself sets no random seed; where a seed was used, `cv2.setRNGSeed` was called before each image. Other OpenCV versions may give different clusters for the same seed.

```
pip install -r requirements.txt
```

## The measuring function

```python
import sys
sys.path.insert(0, "code")
from Image_based_measure_function import analyze_single_image

result = analyze_single_image("image.png", ref_length_m=5.0, return_json=False)
```

Input: a color image (path or BGR array) with ducts traced in colors and a black reference line of known length (`ref_length_m`, meters) in the bottom quarter of the image. Output: the scale in meters per pixel, the number of clusters `k`, the settings used, the version label, and one entry per color cluster with `sum_length_m` and `dominant_hex`. Clusters whose median color is dark (R, G and B all below 50) are not reported.

Defaults are those of version 1.3.0: `measure="skeleton"`, `ref_method="rect_minus_width"`, `hue_peaks="circular"`. Earlier versions can be reproduced with `measure="skeleton_count"`, `ref_method="rect"` and `hue_peaks="linear"`, as listed in `code/CHANGELOG.md`.

The function returns clusters, not duct sizes. In this study the clusters were assigned to the colors used in each image by the scripts in this package (nearest RGB color for synthetic images, nearest hue for field images), and the lengths of clusters assigned to the same color were summed.

## Relation to the code used in the study

`code/Image_based_measure_function.py` is the version 1.3.0 source used for all reported results, with comments and docstrings removed and the error and warning messages written in English. The program logic is unchanged: the syntax tree of this file is identical to that of the file as run (SHA-256 a80b931b16d35a56d1f87296aeb8fe471c037554b911ad83af4ac96041752920) apart from docstrings and message strings, and both files return identical results on every image in this package with the same seed.

The analysis scripts in this package are tidied versions of the working scripts. They read the stored images and give the same numbers; this was checked for every result listed in the folder READMEs.

## Reproducing the results

Run all commands from the top folder of the package.

Field test (main result, nine systems):

```
python field/scripts/analyse_field.py
python field/scripts/measure_field.py 1-20 field_remeasured.csv
python field/scripts/analyse_field.py field_remeasured.csv
python field/scripts/posthoc_sensitivity.py
python field/scripts/analyse_baseline_2x2.py
python field/scripts/measure_line_width.py field <output folder>
```

The first command computes all field-test statistics from the stored measurements. `posthoc_sensitivity.py` reproduces the post hoc sensitivity analyses of the supplement (Section S12) from the stored measurements. `analyse_baseline_2x2.py` reproduces the post hoc 2 x 2 comparison of length and scale estimators (`field/baseline_2x2/`, also post hoc); its measurement step is `field/scripts/measure_baseline_2x2.py <output csv>`. The second re-measures the 54 field images (both bases, seeds 1 to 20) and the third repeats the analysis on the new measurements. The analysis applies an explicit list of the nine included systems and stops with an error unless it finds 9 systems, 27 images, 99 per-color values and 203 line-width pieces.

Synthetic sets:

```
python synthetic/development/scripts/generate.py <output folder>
python synthetic/development/scripts/run_benchmark.py synthetic/development results_rerun.csv
python synthetic/sensitivity/scripts/generate.py <output folder>
python synthetic/sensitivity/scripts/run_benchmark.py synthetic/sensitivity results_rerun.csv
python synthetic/sensitivity/scripts/summarise.py synthetic/sensitivity results_rerun.csv summary_rerun.csv
python synthetic/width/scripts/generate.py <output folder>
python synthetic/width/scripts/measure_width.py synthetic/width
python synthetic/width/scripts/run_width.py synthetic/width synthetic/sensitivity
python synthetic/width/scripts/summarise.py synthetic/width
```

Sheet-metal area estimation (Section 5 and Section S8 of the paper; propagation of the length errors under a fixed estimating rule, not a validation of real sheet consumption or cost):

```
python field/scripts/area_estimation.py
```

It uses the seven systems with one duct size per color (21 images), prints Tables S8a to S8d and the mean absolute total-length error of the same images, and stops with an error unless the values agree with the paper. All nine systems remain in the length analysis.

Line width (FWHM) of the synthetic images. `measure_width.py` takes the set folder, a file pattern and the half width of the cross-section in px (default 15). It always writes `widths_fwhm.csv` into the set folder, so run it on a copy that holds only the `images/` folder:

```
mkdir -p tmp_width tmp_sensitivity
cp -r synthetic/width/images tmp_width/
cp -r synthetic/sensitivity/images tmp_sensitivity/
python synthetic/width/scripts/measure_width.py tmp_width
python synthetic/width/scripts/measure_width.py tmp_sensitivity "T_*.png" 25
```

The first gives `tmp_width/widths_fwhm.csv`, identical to `synthetic/width/widths_fwhm.csv` (half width 15 px). The second gives `tmp_sensitivity/widths_fwhm.csv`, identical to `synthetic/sensitivity/widths_fwhm_T.csv`; it needs the half width of 25 px because the cross-section of plus or minus 15 px cuts the nominal 30 px lines off at 30.0 px (31.2 px with 25 px; all other widths are the same with both settings). The field line widths use `field/scripts/measure_line_width.py` (half width 15 px), shown above.

The generators recreate the stored images pixel for pixel. Note that `measure_width.py`, `run_width.py` and `summarise.py` in `synthetic/width/` write their output files into the set folder, replacing the stored files of the same name; run them on a copy if the stored files should be kept.

## License

The code (`code/` and all scripts) is released under the MIT License (`LICENSE`). The data and images are released under the Creative Commons Attribution 4.0 International License (`LICENSE-DATA`).
