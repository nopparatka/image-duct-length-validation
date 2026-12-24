import json
import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Union, Tuple

ALGO_VERSION = "1.3.0"

def _find_peaks_circular(hist, min_height, min_dist):
    n = len(hist)
    peaks = []
    for i in range(n):
        if hist[i] >= hist[(i-1) % n] and hist[i] >= hist[(i+1) % n] and hist[i] >= min_height:
            if all(min(abs(i - p), n - abs(i - p)) >= min_dist for p in peaks):
                peaks.append(i)
    return peaks

def _find_peaks(hist, min_height, min_dist):
    peaks = []
    for i in range(1, len(hist)-1):
        if hist[i] >= hist[i-1] and hist[i] >= hist[i+1] and hist[i] >= min_height:
            if all(abs(i - p) >= min_dist for p in peaks):
                peaks.append(i)
    if len(peaks) >= 2:
        peaks = sorted(peaks)
        if (peaks[0] + 180) - peaks[-1] < min_dist:
            peaks = peaks[:-1] if hist[peaks[0]] >= hist[peaks[-1]] else peaks[1:]
    return peaks

def _estimate_k_from_hue(H, mask, min_dist=5, hue_peaks="circular"):
    hue_vals = H[mask]
    if hue_vals.size == 0:
        return 0
    hist, _ = np.histogram(hue_vals, bins=180, range=(0, 180))
    min_height = max(int(0.008 * hue_vals.size), 15)
    if hue_peaks == "circular":
        peaks = _find_peaks_circular(hist, min_height=min_height, min_dist=min_dist)
    elif hue_peaks == "linear":
        peaks = _find_peaks(hist, min_height=min_height, min_dist=min_dist)
    else:
        raise ValueError("hue_peaks must be circular or linear")
    k = len(peaks)
    if k < 2:
        k = 8
    return int(max(8, min(20, k)))

def _kmeans_segment(hsv, color_mask, k, attempts=10):
    H, S, V = hsv[:,:,0], hsv[:,:,1], hsv[:,:,2]
    data = hsv[color_mask].astype(np.float32)
    if data.size == 0:
        raise RuntimeError("No colored pixels found (try lowering s_thr or v_thr).")

    theta = (data[:,0].astype(np.float32) / 180.0) * (2*np.pi)
    h_cos = np.cos(theta)
    h_sin = np.sin(theta)
    sv = data[:,1:3].astype(np.float32) / 255.0
    data_w = np.column_stack((h_cos, h_sin, sv[:,0], sv[:,1]))
    data_w *= np.array([5.0, 5.0, 1.0, 0.8], dtype=np.float32)

    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, 1e-3)
    _, labels, _ = cv2.kmeans(data_w, k, None, criteria, attempts, cv2.KMEANS_PP_CENTERS)

    label_map = np.full(H.shape, -1, dtype=np.int32)
    label_map[color_mask] = labels.flatten()
    return label_map

_N8=[(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
def _skeleton_length_px(sk, eps=1.5):
    sk=(sk>0).astype(np.uint8)
    if sk.sum()==0: return 0.0
    k=np.ones((3,3),np.uint8); k[1,1]=0
    nb=cv2.filter2D(sk,-1,k,borderType=cv2.BORDER_CONSTANT)*sk
    junc=(nb>=3)&(sk>0)
    br=(sk>0)&~junc
    n,lab=cv2.connectedComponents(br.astype(np.uint8),connectivity=8)
    total=0.0
    jy,jx=np.nonzero(junc); jset=set(zip(jy.tolist(),jx.tolist()))
    for c in range(1,n):
        ys,xs=np.nonzero(lab==c); pts=set(zip(ys.tolist(),xs.tolist()))
        def nbrs(p,S):
            return [(p[0]+dy,p[1]+dx) for dy,dx in _N8 if (p[0]+dy,p[1]+dx) in S]
        ends=[p for p in pts if len(nbrs(p,pts))<=1]
        start=ends[0] if ends else next(iter(pts))
        order=[start]; seen={start}; cur=start
        while True:
            cand=[q for q in nbrs(cur,pts) if q not in seen]
            if not cand: break
            cand.sort(key=lambda q:abs(q[0]-cur[0])+abs(q[1]-cur[1]))
            cur=cand[0]; order.append(cur); seen.add(cur)
        for idx in (0,-1):
            j=nbrs(order[idx],jset)
            if j:
                if idx==0: order.insert(0,j[0])
                else: order.append(j[0])
        arr=np.array([[x,y] for y,x in order],np.float32).reshape(-1,1,2)
        if len(arr)>2: arr=cv2.approxPolyDP(arr,eps,False)
        a=arr.reshape(-1,2); total+=float(np.sqrt((np.diff(a,axis=0)**2).sum(1)).sum())
        total+=len(pts-seen)
    return total

def _measure_lengths(mask, method="skeleton", min_area=30):
    results, total_len_px = [], 0.0
    _, bw = cv2.threshold(mask, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    kernel = np.ones((3,3), np.uint8)
    bw = cv2.morphologyEx(bw, cv2.MORPH_OPEN, kernel, iterations=1)
    contours, _ = cv2.findContours(bw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if method in ("skeleton", "skeleton_count"):
        try:
            from skimage.morphology import skeletonize
            sk = skeletonize((bw > 0).astype(np.uint8)).astype(np.uint8)
            num_labels, labeled = cv2.connectedComponents(sk, connectivity=8)
            for comp_id in range(1, num_labels):
                if method == "skeleton_count":
                    length_px = float((labeled == comp_id).sum())
                else:
                    length_px = _skeleton_length_px(labeled == comp_id)
                total_len_px += length_px
                results.append({"length_px": length_px})
            return results, total_len_px
        except Exception:
            print("scikit-image is required: pip install scikit-image")

    for c in contours:
        area = cv2.contourArea(c)
        if area < float(min_area):
            continue
        (w, h) = cv2.minAreaRect(c)[1]
        length = float(max(w, h))
        total_len_px += length
        results.append({"length_px": length})
    return results, total_len_px

def _compute_ref_m_per_px(
    img_bgr,
    ref_length_m: float,
    *,
    roi_ratio: float = 0.30,
    ref_method: str = "rect_minus_width"
) -> float:
    if img_bgr is None or img_bgr.size == 0:
        raise ValueError("Image is empty or could not be loaded")

    H, W = img_bgr.shape[:2]
    if H <= 0 or W <= 0:
        raise ValueError("Invalid image size")

    y1 = int(max(0, round((1.0 - float(roi_ratio)) * H)))
    y2 = H
    x1, x2 = 0, W
    roi = img_bgr[y1:y2, x1:x2].copy()
    if roi.size == 0:
        raise ValueError("Reference region is empty (check roi_ratio and image size)")

    hsv  = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (0, 0, 0), (179, 255, 50))

    k = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k, iterations=1)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        raise RuntimeError("No black reference line found in the bottom region of the image (adjust lighting or threshold)")

    cnt = max(contours, key=cv2.contourArea)
    (w_ref, h_ref) = cv2.minAreaRect(cnt)[1]
    if ref_method == "rect":
        pix_len = max(float(w_ref), float(h_ref))
    elif ref_method == "rect_minus_width":
        pix_len = max(float(w_ref), float(h_ref)) - min(float(w_ref), float(h_ref))
    elif ref_method == "skeleton":
        from skimage.morphology import skeletonize
        filled = np.zeros(mask.shape, np.uint8)
        cv2.drawContours(filled, [cnt], -1, 255, thickness=-1)
        pix_len = _skeleton_length_px(skeletonize(filled > 0))
    else:
        raise ValueError("ref_method must be rect_minus_width, rect or skeleton")

    if pix_len <= 0:
        raise RuntimeError("Reference line length in pixels is zero (check the reference region and image)")

    return float(ref_length_m) / pix_len

def analyze_single_image(
    image: Union[str, Path, np.ndarray],
    ref_length_m: float,
    *,
    k: int = None,
    s_thr: int = 60,
    v_thr: int = 40,
    min_dist: int = 8,
    measure: str = "skeleton",
    ref_method: str = "rect_minus_width",
    hue_peaks: str = "circular",
    min_area: int = 30,
    return_json: bool = True,
    json_indent: int = 2
):
    if isinstance(image, (str, Path)):
        img_bgr = cv2.imread(str(image))
        if img_bgr is None:
            raise FileNotFoundError(f"Image not found: {image}")
    elif isinstance(image, np.ndarray):
        img_bgr = image.copy()
        if img_bgr.ndim != 3 or img_bgr.shape[2] != 3:
            raise ValueError("Expected a 3-channel BGR image")
    else:
        raise TypeError("image must be a path or a numpy.ndarray")

    m_per_px = _compute_ref_m_per_px(img_bgr, ref_length_m, roi_ratio=0.25, ref_method=ref_method)

    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    H, S, V = hsv[:,:,0], hsv[:,:,1], hsv[:,:,2]
    color_mask = (S > s_thr) & (V > v_thr)

    if k is None:
        k_auto = _estimate_k_from_hue(H, color_mask, min_dist=5, hue_peaks=hue_peaks)
        if k_auto == 0:
            raise RuntimeError("Cannot estimate K because no colored pixels were found")
        k = k_auto
    else:
        k = int(max(2, min(30, k)))

    label_map = _kmeans_segment(hsv, color_mask, k)

    clusters = []
    for i in range(k):
        mask = (label_map == i).astype(np.uint8) * 255

        kernel = np.ones((3,3), np.uint8)
        k_h = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 3))
        k_v = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 25))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel, iterations=1)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k_h,    iterations=1)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k_v,    iterations=1)

        _, total_len_px = _measure_lengths(mask, method=measure, min_area=min_area)

        cluster_pixels = img_bgr[mask > 0]

        if cluster_pixels.size == 0:
            continue

        rgb = np.median(cluster_pixels[:, ::-1], axis=0)
        rgb = np.clip(np.round(rgb), 0, 255).astype(np.uint8)

        if all(rgb < 50):
            continue

        dominant_hex = f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"

        clusters.append({
            "cluster_id": int(i + 1),
            "sum_length_m": float(total_len_px) * float(m_per_px),
            "dominant_hex": str(dominant_hex)
        })

    result = {
        "m_per_px": float(m_per_px),
        "k": int(k),
        "measure": str(measure),
        "ref_method": str(ref_method),
        "hue_peaks": str(hue_peaks),
        "algo_version": (ALGO_VERSION if (measure == "skeleton" and ref_method == "rect_minus_width" and hue_peaks == "circular")
                         else "1.2.0" if (measure == "skeleton" and ref_method == "rect_minus_width" and hue_peaks == "linear")
                         else "1.1.0" if (measure == "skeleton" and ref_method == "rect" and hue_peaks == "linear")
                         else "1.0.0" if (measure == "skeleton_count" and ref_method == "rect" and hue_peaks == "linear")
                         else "custom"),
        "clusters": clusters
    }

    if return_json:
        return json.dumps(result, ensure_ascii=False, indent=json_indent)
    else:
        return result
