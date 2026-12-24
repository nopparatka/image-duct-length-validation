# Changelog: Image_based_measure_function.py

## [1.3.0] - 2026-12-16
### Fixed
- The estimate of the number of colors K (`_estimate_k_from_hue`) did not count hue-histogram peaks at bin 0 and bin 179. Pure red (hue = 0, for example #E60000) was therefore not counted. With 10 colors in an image, K was estimated as 9 and k-means merged two colors (in the test set, orange disappeared and its length was added to yellow).
- Fixed by adding `_find_peaks_circular`, which treats hue as circular (bin 179 is adjacent to bin 0) both when finding peaks and when measuring the distance between peaks.
- New parameter `hue_peaks="circular"` (default). The JSON result has an additional field `hue_peaks`.
### Kept
- The previous method is available with `hue_peaks="linear"` (identical to 1.2.0; checked to give the same result on every image).
- The length calculation and the reference line were not changed.
### Test
| Test set | 1.2.0 | 1.3.0 |
|---|---|---|
| Original synthetic set, 41 images (MAPE) | 4.53% | 4.53% (every value unchanged) |
| Ten-color palette (red #E61700), 41 images (MAPE) | 2.73% | 2.73% |
| Pure red #E60000, 41 images (MAPE) | 9.87% (a color lost 12 times) | 2.74% (no color lost) |
| Ten-color image containing pure red (estimated K) | 9 | 10 |
| Example image of the web service | - | every color length unchanged (K = 8, unchanged) |

## [1.2.0] - 2026-12-16
### Changed
- The reference line is measured as the long side minus the short side of the minAreaRect (`ref_method="rect_minus_width"`, default). This removes the line caps and gives the end-to-end center-line length, which is the same definition as the duct length.
- The JSON result has an additional field `ref_method`.
### Kept
- The previous method is available with `ref_method="rect"` (identical to 1.1.0).
- `ref_method="rect"` together with `measure="skeleton_count"` gives the same result as 1.0.0.
- `ref_method="skeleton"` is an experimental option.
### Test (synthetic set, 41 images)
| Case | 1.1.0 | 1.2.0 |
|---|---|---|
| Single lines at all angles (group A) | -3.3 to -4.2% | -0.0 to -0.8% |
| Short reference line, 100 px | -15.1% | -3.2% |
| Line thickness 30 px | -11.3% | -4.6% |
| Duct networks (group E) | -5.8 to -6.5% | -2.5 to -3.2% |
| MAPE over 41 images | 7.9% | 4.5% |

Example image of the web service: every color became about 9% longer, because the reference line is about 16 px thick and 188 px long. This image has no true values, so it cannot show whether accuracy improved.
### Known issues
- The method assumes round caps on the reference line. If the caps are square, duct lengths are overestimated by about the line thickness divided by the line length. Users should be advised to draw a thin, long reference line.
- Duct networks are still measured about 3% short. This is thought to come from junctions and from joints between colors (not verified).

## [1.1.0] - 2026-12-16
### Changed
- The duct length from the skeleton is computed as a geometric distance instead of a pixel count (`_skeleton_length_px`). Steps: split the skeleton into branches at junctions, order the pixels along each branch, simplify to a polyline with Douglas-Peucker (epsilon = 1.5 px), and sum the Euclidean distances between vertices.
- The JSON result has an additional field `algo_version`.
### Kept
- The previous method (1.0.0) is available with `measure="skeleton_count"` for comparison.
### Test (synthetic set, 41 images)
| Case | Previous | New |
|---|---|---|
| Straight line at 45 degrees, 1,000 px long | -29.1% | +0.1% |
| Straight line at 30 degrees, 1,000 px long | -12.9% | +0.4% |
| Straight line at 0 degrees, 1,000 px long | +0.5% | +0.4% |
| Whole image at 45 degrees (including the reference line) | -31.4% | -3.3% |
| MAPE over 41 images | 9.0% | 7.9% |

Example image of the web service: no color changed by more than 0.6%.
### Known issues (not fixed in this version)
- All images were measured about 3.5% short. The likely cause is the reference line measured with minAreaRect, which includes the line caps.
- Colors of the same hue that differ only in darkness are merged into one group.
- Low-quality JPEG images produce spurious color groups.

## [1.0.0]
- Length = number of skeleton pixels (version before 2026-12-16).
