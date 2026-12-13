import numpy as np
from PIL import Image
B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
def down(img):
    a = np.asarray(img.convert('RGB')).astype(np.float32) / 255.0
    h, w = a.shape[0] // 2, a.shape[1] // 2
    return a[:h * 2, :w * 2].reshape(h, 2, w, 2, 3).mean((1, 3))
def make_palette(imgs, n=28):
    arr = np.concatenate([(down(i) * 255).astype(np.uint8).reshape(-1, 3) for i in imgs])
    im = Image.fromarray(arr[None])
    q = im.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = np.array(q.getpalette()[:n * 3]).reshape(-1, 3) / 255.0
    return pal
def dither(img, pal, spread=0.09, sat=1.12, pre=None):
    a = down(img) if pre is None else pre
    l = a.mean(2, keepdims=True); a = np.clip(l + (a - l) * sat, 0, 1)
    h, w = a.shape[:2]
    by = np.tile(B4, (h // 4 + 1, w // 4 + 1))[:h, :w][..., None]
    a2 = np.clip(a + (by - 0.5) * spread, 0, 1)
    d = ((a2[:, :, None, :] - pal[None, None]) ** 2).sum(-1)
    return (pal[d.argmin(-1)] * 255).astype(np.uint8)
