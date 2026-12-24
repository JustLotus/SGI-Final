"""Yöntem A maskesi ve A ile B'ye ortak son işlem. Sekans etiketi hiçbir fonksiyona girmez."""
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.feature import peak_local_max
from skimage.measure import label, regionprops
from skimage.segmentation import watershed

cv.setNumThreads(1)
ROOT = Path('data/Fluo-N2DH-GOWT1')
B_DIR = Path('data/final/31063/binary')


def read(path):
    with Image.open(path) as im:
        return np.array(im)


def raw(s, i): return read(ROOT/s/f't{i:03}.tif')
def st(s, i): return read(ROOT/f'{s}_ST/SEG/man_seg{i:03}.tif')
def tra(s, i): return read(ROOT/f'{s}_GT/TRA/man_track{i:03}.tif')
def binary_b(s, i): return read(B_DIR/s/f't{i:03}.png') > 0


def binary_a(x):
    """Vize E10: 5x5 Gauss, yerel Gauss eşiği (101, -3). Alan süzgeci son işlemdedir."""
    g = cv.GaussianBlur(x, (5, 5), 0)
    return cv.adaptiveThreshold(g, 1, cv.ADAPTIVE_THRESH_GAUSSIAN_C, cv.THRESH_BINARY, 101, -3) > 0


def disk(r): return cv.getStructuringElement(cv.MORPH_ELLIPSE, (2*r+1, 2*r+1))


def drop_small(lab, area):
    keep = np.bincount(lab.ravel()) >= area
    keep[0] = False
    return keep[lab]


def clean(m, close, open_, area):
    m = m.astype(np.uint8)
    if close: m = cv.morphologyEx(m, cv.MORPH_CLOSE, disk(close))
    m = ndi.binary_fill_holes(m).astype(np.uint8)
    if open_: m = cv.morphologyEx(m, cv.MORPH_OPEN, disk(open_))
    return drop_small(cv.connectedComponents(m, connectivity=8)[1], area)


def split_touching(m, min_distance, area):
    lab = label(m, connectivity=2)
    if min_distance:
        dist = ndi.gaussian_filter(ndi.distance_transform_edt(m), 2)
        dist[~m] = 0
        peaks = peak_local_max(dist, min_distance=min_distance, labels=lab, exclude_border=False)
        marks = np.zeros(m.shape, np.int32)
        marks[tuple(peaks.T)] = np.arange(1, len(peaks)+1)
        lab = watershed(-dist, marks, mask=m, connectivity=2)
        lab = np.where(drop_small(lab, area), lab, 0)
    u, inv = np.unique(lab, return_inverse=True)
    return inv.reshape(lab.shape).astype(np.uint16) if u[0] == 0 else (inv.reshape(lab.shape)+1).astype(np.uint16)


def postprocess(m, cfg):
    return split_touching(clean(m, cfg['close'], cfg['open'], cfg['area']), cfg['split'], cfg['area'])


def usable(lab, min_solidity=0.80):
    """Sınıra değen veya doluluğu düşük nesneler sayımda kalır, özniteliklerde kullanılmaz."""
    h, w = lab.shape
    out = {}
    for r in regionprops(lab):
        a, b, c, d = r.bbox
        out[r.label] = 'border' if a == 0 or b == 0 or c == h or d == w else 'solidity' if r.solidity < min_solidity else 'ok'
    return out


def pixel_scores(p, y):
    tp, fp, fn = int((p & y).sum()), int((p & ~y).sum()), int((~p & y).sum())
    div = lambda a, b: a/b if b else np.nan
    return dict(dice=div(2*tp, 2*tp+fp+fn), iou=div(tp, tp+fp+fn), precision=div(tp, tp+fp), recall=div(tp, tp+fn))


def tune_frame(job):
    """Tek doğrulama karesinde bütün son işlem adayları."""
    method, s, i, grid = job
    m = binary_a(raw(s, i)) if method == 'A' else binary_b(s, i)
    y, n = st(s, i) > 0, len(np.unique(tra(s, i))) - 1
    rows, cache = [], {}
    base = [dict(close=0, open=0, area=1, split=0, stage='ham'), dict(close=0, open=0, area=100, split=0, stage='E10')]
    for c in base:
        l = cv.connectedComponents(m.astype(np.uint8), connectivity=8)[1]
        b = drop_small(l, c['area'])
        rows.append(dict(c, method=method, sequence=s, frame=i, dice=pixel_scores(b, y)['dice'], error=int(label(b, connectivity=2).max())-n))
    for c in grid:
        k = (c['close'], c['open'], c['area'])
        if k not in cache:
            b = clean(m, *k)
            cache[k] = b
        l = split_touching(cache[k], c['split'], c['area'])
        rows.append(dict(c, stage='aday', method=method, sequence=s, frame=i, dice=pixel_scores(l > 0, y)['dice'], error=int(l.max())-n))
    return rows


GRIDS = [((0, 3), (0, 2, 4), (100, 300, 500), (0, 10, 15, 20)),   # ilk tarama
         ((3, 5, 7), (0,), (50, 100, 200), (0, 20)),               # kenar genişletmesi 1
         ((9, 11), (0,), (100, 200), (0,))]                        # kenar genişletmesi 2
KEYS = ['close', 'open', 'area', 'split']


def candidates():
    from itertools import product
    return [dict(zip(KEYS, v)) for v in dict.fromkeys(v for g in GRIDS for v in product(*g))]


def summarize(d):
    """Aday başına A ve B ortalamaları. d: tune_frame satırları."""
    d = d.assign(ae=d.error.abs())
    g = d.groupby(['stage', *KEYS, 'method']).agg(dice=('dice', 'mean'), mae=('ae', 'mean'), bias=('error', 'mean')).unstack()
    g.columns = [f'{a}_{b}' for a, b in g.columns]
    g['mean_dice'], g['mean_mae'] = g[['dice_A', 'dice_B']].mean(axis=1), g[['mae_A', 'mae_B']].mean(axis=1)
    return g.reset_index()


def choose(summary):
    """Ortalama Dice'ı en iyinin 0,01 yakınında olan adaylardan ortalama sayım MAE'si en düşük olan."""
    c = summary[summary.stage == 'aday']
    c = c[c.mean_dice >= c.mean_dice.max() - 0.01].sort_values(['mean_mae', 'mean_dice'], ascending=[True, False])
    return {k: int(c.iloc[0][k]) for k in KEYS}


def segment_frame(job):
    """Bir karenin iki yöntemle etiketlenmesi ve ölçümü."""
    s, i, cfg, gt_ok = job
    x, y, n = raw(s, i), st(s, i) > 0, len(np.unique(tra(s, i))) - 1
    refs = {'ST': y}
    if gt_ok: refs['GT'] = read(ROOT/f'{s}_GT/SEG/man_seg{i:03}.tif') > 0
    rows = []
    for method, m in (('A', binary_a(x)), ('B', binary_b(s, i))):
        lab = postprocess(m, cfg)
        out = Path('data/labels')/method/s
        out.mkdir(parents=True, exist_ok=True)
        Image.fromarray(lab).save(out/f't{i:03}.png')
        status = list(usable(lab).values())
        for stage, mask in (('before', m), ('after', lab > 0)):
            count = int(label(mask, connectivity=2).max()) if stage == 'before' else int(lab.max())
            for ref in ('ST', 'GT'):
                sc = pixel_scores(mask, refs[ref]) if ref in refs else dict.fromkeys(('dice', 'iou', 'precision', 'recall'), np.nan)
                rows.append(dict(method=method, sequence=s, frame=i, stage=stage, reference=ref, **sc,
                                 count_pred=count, count_ref=n, count_error=count-n,
                                 n_border=status.count('border') if stage == 'after' else np.nan,
                                 n_low_solidity=status.count('solidity') if stage == 'after' else np.nan))
    return rows
