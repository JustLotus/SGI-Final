"""Kontrol ve bonus deneylerinin kare bazlı hesapları. Maskeler ve kayıtlı tahminler değişmez."""
import cv2 as cv
import numpy as np
import segmentasyon as sg
import ozellik as oz

GT_IOU = 0.50


def minmax(x):
    x = x.astype(float); a, b = x.min(), x.max()
    return ((x - a)/(b - a), 0) if b > a else (np.zeros_like(x), 1)


def clahe(u):
    y = cv.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(np.rint(u*255).astype(np.uint8))
    return y/255.0


def overlap(a, b):
    """a etiketleri x b etiketleri ortak piksel tablosu (0 dahil)."""
    na, nb = int(a.max())+1, int(b.max())+1
    return np.bincount(a.ravel().astype(np.int64)*nb + b.ravel(), minlength=na*nb).reshape(na, nb)


def greedy(score, ok):
    """En yüksek puandan başlayarak bire bir eşleştirme."""
    out, ua, ub = [], set(), set()
    ia, ib = np.nonzero(ok)
    for k in np.lexsort((ib, ia, -score[ia, ib])):
        a, b = int(ia[k]), int(ib[k])
        if a not in ua and b not in ub:
            out.append((a, b, float(score[a, b]))); ua.add(a); ub.add(b)
    return out


def match_iou(pred, ref):
    T = overlap(pred, ref)
    U = T.sum(1, keepdims=True) + T.sum(0, keepdims=True) - T
    iou = np.where(U > 0, T/np.maximum(U, 1), 0); iou[0] = 0; iou[:, 0] = 0
    return greedy(iou, iou >= GT_IOU)


def dense(lab):
    u = np.unique(lab)
    return np.searchsorted(u, lab) if u[0] == 0 else np.searchsorted(u, lab)+1, u[u > 0]


def frame_controls(job):
    s, i, lo, hi, has_gt, full = job
    x = sg.raw(s, i); u, const = minmax(x); c = clahe(u)
    labs = {m: oz.labels(m, s, i).astype(np.int64) for m in 'AB'}
    tra, tra_ids = dense(sg.tra(s, i)); st, st_ids = dense(sg.st(s, i))
    key = dict(sequence=s, frame=i)
    out = dict(pre=[], gt=[], track=[], error=[], bg=[])
    for m, lab in labs.items():
        for name, img in (('minmax', u), ('clahe', c)):
            out['pre'] += [dict(method=m, version=name, constant_frame=const, **key, **r) for r in oz.cell_features(lab, img, 0., 1., normalized=False)]
        # B4: TRA işareti ile en fazla örtüşen nesne, bire bir
        T = overlap(lab, tra).astype(float); T[0] = 0; T[:, 0] = 0
        hit = {b: a for a, b, _ in greedy(T, T > 0)}
        out['track'] += [dict(method=m, **key, track_id=int(tid), object_id=hit.get(k, -1)) for k, tid in enumerate(tra_ids, 1)]
        # Hata türleri: TRA bütün çekirdekleri işaretler, ST yalnızca parçaların yerini gösterir
        marks = (T >= 0.5*np.maximum(T.sum(0) + (overlap(lab, tra)[0]), 1)) & (T > 0)
        S = overlap(lab, st).astype(float); area = np.bincount(st.ravel(), minlength=len(st_ids)+1)
        big = (S >= 0.10*np.maximum(area, 1)); big[0] = False; big[:, 0] = False
        for a in range(1, int(lab.max())+1):
            ids = np.flatnonzero(marks[a]); on = S[a, 1:].argmax()+1 if len(st_ids) and S[a, 1:].max() > 0 else 0
            if len(ids) > 1: out['error'].append(dict(method=m, **key, kind='merged', object_id=a, detail=len(ids)))
            elif not T[a].any() and on == 0: out['error'].append(dict(method=m, **key, kind='extra', object_id=a, detail=0))
        for b in range(1, len(st_ids)+1):
            if big[:, b].sum() > 1: out['error'].append(dict(method=m, **key, kind='split', object_id=int(S[:, b][1:].argmax()+1), detail=int(big[:, b].sum())))
        for k, tid in enumerate(tra_ids, 1):
            if not T[:, k].any(): out['error'].append(dict(method=m, **key, kind='missed', object_id=-1, detail=int(tid)))
    # B3
    union = ((labs['A'] > 0) | (labs['B'] > 0)).astype(np.uint8)
    yy, xx = np.mgrid[-3:4, -3:4]
    bg = cv.dilate(union, (xx**2 + yy**2 <= 9).astype(np.uint8)) == 0
    out['bg'].append(dict(**key, frame_mean=float(x.mean()), bg_pixels=int(bg.sum()),
                          **dict(zip(['bg_'+f for f in oz.INTENSITY], oz.first_order(x[bg], lo, hi)))))
    if has_gt:
        gt, _ = dense(sg.read(sg.ROOT/f'{s}_GT/SEG/man_seg{i:03}.tif'))
        F = {'GT': {r['object_id']: r for r in oz.cell_features(gt, x, lo, hi, only_ok=False)}}
        M = {}
        for m, lab in labs.items():
            F[m] = {r['object_id']: r for r in oz.cell_features(lab, x, lo, hi, only_ok=False)}
            M[m] = {b: (a, v) for a, b, v in match_iou(lab, gt)}
        for g, r in F['GT'].items():
            row = dict(**key, gt_id=g, gt_full=full, gt_status=r['status'], **{f'GT_{f}': r[f] for f in oz.FEATURES})
            for m in 'AB':
                a, v = M[m].get(g, (-1, np.nan)); q = F[m].get(a)
                row |= {f'{m}_object': a, f'{m}_iou': v, f'{m}_status': q['status'] if q else 'unmatched'}
                row |= {f'{m}_{f}': q[f] if q else np.nan for f in oz.FEATURES}
                row[f'{m}_unmatched_pred'] = int(lab_n(labs[m]) - len(M[m])) if full else np.nan
            out['gt'].append(row)
    return out


def lab_n(lab): return int(lab.max())
