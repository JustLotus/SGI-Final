"""24 çekirdek özniteliği. A ve B aynı fonksiyonları kullanır; sekans, kare, konum ve kimlik hesaba girmez."""
from pathlib import Path
import numpy as np
from scipy import stats
from skimage.measure import regionprops
import segmentasyon as sg

INTENSITY = ['int_mean', 'int_median', 'int_std', 'int_min', 'int_max', 'int_skewness', 'int_kurtosis', 'int_entropy']
SHAPE = ['shape_area', 'shape_perimeter', 'shape_circularity', 'shape_eccentricity', 'shape_solidity',
         'shape_major_axis', 'shape_minor_axis', 'shape_axis_ratio']
GLCM = ['contrast', 'dissimilarity', 'homogeneity', 'energy', 'asm', 'correlation', 'joint_entropy', 'max_probability']
TEXTURE = ['tex_' + g for g in GLCM]          # ortak aralık
NTEXTURE = ['ntex_' + g for g in GLCM]        # D15: çekirdek içi min-maks
FEATURES = INTENSITY + SHAPE + TEXTURE
NAN8 = np.full(8, np.nan)


def quantize(v, lo, hi, levels):
    x = np.clip((np.asarray(v, float) - lo)/(hi - lo), 0, 1)
    return np.minimum(levels - 1, np.floor(levels*x)).astype(np.int64)


def first_order(v, lo, hi, bins=256):
    v = np.asarray(v, float)
    p = np.bincount(quantize(v, lo, hi, bins), minlength=bins)/len(v)
    p = p[p > 0]
    const = v.min() == v.max()
    skew = np.nan if const or len(v) < 3 else float(stats.skew(v, bias=False))
    kurt = np.nan if const or len(v) < 4 else float(stats.kurtosis(v, fisher=True, bias=False))
    return [v.mean(), np.median(v), v.std(ddof=0), v.min(), v.max(), skew, kurt, float(-(p*np.log2(p)).sum() + 0.0)]


def shape(r):
    div = lambda a, b: a/b if b > 0 else np.nan
    return [float(r.area), r.perimeter, div(4*np.pi*r.area, r.perimeter**2), r.eccentricity, r.solidity,
            r.axis_major_length, r.axis_minor_length, div(r.axis_major_length, r.axis_minor_length)]


def glcm_directions(q, mask, levels, d):
    """0, 45, 90, 135 derece için 8 ölçü; geçerli çifti olmayan yön NaN satırıdır."""
    I, J = np.indices((levels, levels))
    H, W = q.shape
    out = []
    for dr, dc in ((0, d), (-d, d), (-d, 0), (-d, -d)):
        r0, r1, c0, c1 = max(0, -dr), min(H, H-dr), max(0, -dc), min(W, W-dc)
        if r1 <= r0 or c1 <= c0:
            out.append(NAN8); continue
        a, b = np.s_[r0:r1, c0:c1], np.s_[r0+dr:r1+dr, c0+dc:c1+dc]
        ok = mask[a] & mask[b]                      # iki uç da çekirdek içinde
        if not ok.any():
            out.append(NAN8); continue
        P = np.bincount(q[a][ok]*levels + q[b][ok], minlength=levels**2).reshape(levels, levels).astype(float)
        P += P.T
        P /= P.sum()
        mu = (I*P).sum()
        var = ((I - mu)**2*P).sum()
        nz, asm = P[P > 0], (P**2).sum()
        out.append(np.array([((I-J)**2*P).sum(), (abs(I-J)*P).sum(), (P/(1+(I-J)**2)).sum(), np.sqrt(asm), asm,
                             ((I-mu)*(J-mu)*P).sum()/var if var > 1e-15 else np.nan, -(nz*np.log2(nz)).sum() + 0.0, P.max()]))
    return np.array(out)


def glcm(img, mask, lo, hi, levels=32, d=1):
    """Dört yönün geçerli değerlerinin eşit ağırlıklı ortalaması."""
    m = glcm_directions(quantize(img, lo, hi, levels), mask, levels, d)
    n = np.isfinite(m).sum(0)
    return np.where(n > 0, np.nansum(m, 0)/np.maximum(n, 1), np.nan)


def cell_features(lab, img, lo, hi, normalized=True, only_ok=True):
    """Kullanılabilir her çekirdek için bir satır. bbox yalnızca kayıt içindir."""
    status, rows = sg.usable(lab), []
    for r in regionprops(lab):
        if only_ok and status[r.label] != 'ok': continue
        crop, mask = img[r.slice], r.image
        v = crop[mask]
        row = dict(object_id=r.label, bbox=' '.join(map(str, r.bbox)))
        row |= dict(zip(INTENSITY, first_order(v, lo, hi))) | dict(zip(SHAPE, shape(r))) | dict(zip(TEXTURE, glcm(crop, mask, lo, hi)))
        if normalized:
            m, M = float(v.min()), float(v.max())
            row |= dict(nucleus_min=m, nucleus_max=M, constant=int(m == M))
            row |= dict(zip(NTEXTURE, NAN8 if m == M else glcm(crop, mask, m, M)))
        if not only_ok: row['status'] = status[r.label]
        rows.append(row)
    return rows


def labels(method, s, i): return sg.read(Path('data/labels')/method/s/f't{i:03}.png')


def frame_job(job):
    s, i, lo, hi = job
    x = sg.raw(s, i)
    return [dict(method=m, sequence=s, frame=i, **row) for m in 'AB' for row in cell_features(labels(m, s, i), x, lo, hi)]


def pilot_job(job):
    s, i, lo, hi = job
    x, rows = sg.raw(s, i), []
    for m in 'AB':
        lab = labels(m, s, i); status = sg.usable(lab)
        for r in regionprops(lab):
            if status[r.label] != 'ok': continue
            for L in (16, 32):
                for d in (1, 2):
                    g = glcm(x[r.slice], r.image, lo, hi, L, d)
                    rows.append(dict(method=m, sequence=s, frame=i, object_id=r.label, levels=L, distance=d, **dict(zip(GLCM, g))))
    return rows


def summarize_frames(cells, cols=FEATURES):
    """Kare başına ortalama, popülasyon sapması ve medyan (72 sütun); eksik değerler atlanır."""
    g = cells.groupby(['method', 'sequence', 'label', 'split', 'frame'])[cols]
    parts = [g.mean().add_suffix('__mean'), g.std(ddof=0).add_suffix('__std'), g.median().add_suffix('__median')]
    out = parts[0].join(parts[1:])
    return g.size().rename('n_cells').to_frame().join(out).reset_index()
