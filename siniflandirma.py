"""Seçim ve karar kuralları. Bütün parametreler yalnızca geliştirme satırlarından hesaplanır."""
import numpy as np
import pandas as pd


class Prep:
    """inf -> NaN, geliştirme medyanıyla doldurma, z-puanı (ddof=0). Eksik/sabit sütunlar atılır."""
    def __init__(self, train, cols):
        X = train[cols].astype(float).replace([np.inf, -np.inf], np.nan)
        self.missing = [c for c in cols if X[c].isna().all()]
        self.constant = [c for c in cols if c not in self.missing and X[c].nunique() <= 1]
        self.cols = [c for c in cols if c not in self.missing + self.constant]
        self.median = X[self.cols].median()
        X = X[self.cols].fillna(self.median)
        self.mean, self.std = X.mean(), X.std(ddof=0)

    def impute(self, d): return d[self.cols].astype(float).replace([np.inf, -np.inf], np.nan).fillna(self.median)
    def __call__(self, d): return (self.impute(d) - self.mean)/self.std


def rank_features(train, cols, k=10, rho=0.90, eps=1e-12):
    """Fisher sırası ve Spearman elemesi. Dönen tablo selection.csv satırlarıdır."""
    prep, y = Prep(train, cols), train.label.to_numpy()
    X = prep.impute(train)
    raw = train[cols].astype(float).replace([np.inf, -np.inf], np.nan)
    rows = []
    for c in cols:
        r = dict(feature=c, n0_valid=int(raw.loc[y == 0, c].notna().sum()), n1_valid=int(raw.loc[y == 1, c].notna().sum()),
                 status='missing' if c in prep.missing else 'constant' if c in prep.constant else 'ok')
        if c in prep.cols:
            a, b = X.loc[y == 0, c], X.loc[y == 1, c]
            s0, s1, n0, n1 = a.std(ddof=1), b.std(ddof=1), len(a), len(b)
            sp = np.sqrt(((n0-1)*s0**2 + (n1-1)*s1**2)/(n0+n1-2))
            r |= dict(mean0=a.mean(), sd0=s0, median0=a.median(), mean1=b.mean(), sd1=s1, median1=b.median(),
                      fisher=(b.mean()-a.mean())**2/(s1**2+s0**2+eps), cohen_d=(b.mean()-a.mean())/sp if sp > 0 else np.nan)
        rows.append(r)
    t = pd.DataFrame(rows).sort_values('fisher', ascending=False, kind='stable', na_position='last').reset_index(drop=True)
    t['fisher_rank'] = np.where(t.status == 'ok', t.index + 1, np.nan)
    corr = X.corr(method='spearman').abs()
    chosen, deferred = [], {}
    for c in t.loc[t.status == 'ok', 'feature']:
        hit = next((s for s in chosen if corr.loc[c, s] >= rho), None)
        if hit is None: chosen.append(c)
        else: deferred[c] = hit
    order = chosen + list(deferred)                 # ertelenenler Fisher sırasını korur
    pos = {c: n for n, c in enumerate(order, 1)}
    t['selection_order'] = t.feature.map(pos)
    t['deferred_by'] = t.feature.map(deferred)
    t['readded'] = [int(c in deferred and pos[c] <= k) for c in t.feature]
    for n in (10, 5, 3, 1): t[f'top{n}'] = [int(pos.get(c, 10**9) <= n) for c in t.feature]
    return t


def top(sel, n): return sel.sort_values('selection_order').feature.head(n).tolist()


def nearest_centroid(train, test, cols):
    """Öklid en yakın merkez, eşitlikte sınıf 0. (tahmin, d0, d1)"""
    prep = Prep(train, cols)
    Z, T, y = prep(train).to_numpy(), prep(test).to_numpy(), train.label.to_numpy()
    d0, d1 = (np.linalg.norm(T - Z[y == c].mean(0), axis=1) for c in (0, 1))
    return (d1 < d0).astype(int), d0, d1


def vote(pred, frames):
    """Çekirdek oyları -> kare kararı. frames: split.csv satırları; boş kareler 'karar yok' kalır."""
    g = pred.groupby(['sequence', 'frame'])
    v = g.agg(n0=('pred', lambda p: int((p == 0).sum())), n1=('pred', 'sum'), mean_d0=('d0', 'mean'), mean_d1=('d1', 'mean')).reset_index()
    out = frames[['sequence', 'frame', 'split', 'label']].merge(v, how='left', on=['sequence', 'frame'])
    out[['n0', 'n1']] = out[['n0', 'n1']].fillna(0).astype(int)
    def rule(r):
        if r.n0 + r.n1 == 0: return pd.NA, 'karar yok'
        if r.n0 != r.n1: return int(r.n1 > r.n0), 'çoğunluk'
        if r.mean_d0 != r.mean_d1: return int(r.mean_d1 < r.mean_d0), 'eşitlik: ortalama uzaklık'
        return 0, 'ikinci eşitlik: sınıf 0'
    out[['pred', 'reason']] = [rule(r) for r in out.itertuples()]
    return out


def scores(y, pred):
    """Sınıf 1 pozitif. Karar yok: doğrulukta hata, kendi sınıfının duyarlılığında kaçırılmış."""
    y, p = np.asarray(y), pd.array(pred, dtype='Int64')
    none = np.asarray(p.isna()); p = np.where(none, -1, p.fillna(-1).astype(int))
    div = lambda a, b: a/b if b else np.nan
    tn, fp, fn, tp = (int(((y == a) & (p == b)).sum()) for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)))
    n0, n1 = int((y == 0).sum()), int((y == 1).sum())
    r0, r1 = div(tn, n0), div(tp, n1)
    return dict(n0=n0, n1=n1, accuracy=div(tn+tp, n0+n1), balanced_accuracy=(r0+r1)/2, precision=div(tp, tp+fp), recall=r1,
                recall0=r0, f1=div(2*tp, 2*tp+fp+(n1-tp)), coverage=div(int((~none).sum()), len(y)),
                tn=tn, fp=fp, fn=fn, tp=tp, none0=int((none & (y == 0)).sum()), none1=int((none & (y == 1)).sum()))
