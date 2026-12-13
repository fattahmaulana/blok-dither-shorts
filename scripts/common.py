"""Shared constants and tiny helpers for the low-res (216x384) pixel layer."""
import numpy as np
W, H, S, FPS = 216, 384, 5, 30          # logical canvas, upscale factor (-> 1080x1920), frame rate
def hx(h): return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))
def ss(a, b, t):
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return x * x * (3 - 2 * x)
BAY4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
BAY = np.tile(BAY4, (H // 4, W // 4)).astype(np.float32)
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
def dmix(arr, prob, col, mask=None):
    """dithered mix: set pixels where the Bayer threshold is below prob."""
    m = BAY < prob
    if mask is not None: m &= mask
    arr[m] = hx(col) if isinstance(col, str) else col
