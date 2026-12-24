"""CSV sonuçlarından rapor.md, rapor.html ve Rapor.pdf üretir. Metindeki sayılar CSV'lerden okunur.
Çalıştırma: python rapor.py [GitHub adresi]"""
import json
import subprocess
import sys
from pathlib import Path

import mistune
import numpy as np
import pandas as pd

REPO = sys.argv[1] if len(sys.argv) > 1 else 'Depo henüz yayımlanmadı'
LOCK = '34957256a8f9a60c318966d0d18269406277bfe0'


def rd(n): return pd.read_csv(n, dtype={'sequence': str})
def f(x, k=3): return 'NA' if pd.isna(x) else f'{x:.{k}f}'.replace('.', ',')
def sgn(x, k=1): return ('+' if x > 0 else '−' if x < 0 else '') + f(abs(x), k)


def table(head, rows, caption):
    table.n += 1
    out = [f'<p class="cap"><b>Tablo {table.n}.</b> {caption}</p>\n', '| ' + ' | '.join(head) + ' |', '|' + '---|'*len(head)]
    return '\n'.join(out + ['| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows]) + '\n'
table.n = 0


def figure(path, caption, width=100):
    figure.n += 1
    return f'<figure><img src="{path}" style="width:{width}%"><figcaption><b>Şekil {figure.n}.</b> {caption}</figcaption></figure>\n'
figure.n = 0

split, ov, cfg, ucfg = rd('split.csv'), rd('track_overlap.csv'), json.load(open('config.json', encoding='utf-8')), json.load(open('unet_config.json', encoding='utf-8'))
trn, seg, segs, post = rd('training.csv'), rd('segmentation.csv'), rd('segmentation_summary.csv'), rd('post_experiments.csv')
cells, sel, d12v, pilot = rd('cells.csv'), rd('selection.csv'), rd('d12_validation.csv'), rd('glcm_pilot.csv')
pred, met, cmp3 = rd('predictions.csv'), rd('metrics.csv'), rd('d06_d07_d15.csv')
pre, bnd, errc, gtm = rd('control_preprocessing.csv'), rd('control_boundary.csv'), rd('error_counts.csv'), rd('gt_matches.csv')
b1, b2, b3, b4 = rd('bonus_b1_gt_masks.csv'), rd('bonus_b2_common_nuclei.csv').iloc[0], rd('bonus_b3_background.csv'), rd('bonus_b4_tracks.csv')
vis, bright = pd.read_csv('visual_comparison.csv', dtype=str), rd('texture_brightness.csv')
M = met.set_index(['method', 'experiment', 'split'])
ba = lambda m, e, g='test': M.loc[(m, e, g), 'balanced_accuracy']
f1 = lambda m, e, g='test': M.loc[(m, e, g), 'f1']
S = segs.set_index(['reference', 'stage', 'split', 'sequence', 'method'])
sg = lambda m, c, g='test', s='toplam', st='after', r='ST': S.loc[(r, st, g, s, m), c]
rho = bright.set_index(['method', 'feature']).spearman_with_int_mean
C3 = cmp3.set_index(['method', 'split'])
PRE = pre.set_index(['method', 'version', 'split']).balanced_accuracy
fr = seg[(seg.stage == 'after') & (seg.reference == 'ST')].set_index(['method', 'sequence', 'frame'])
vote = lambda m, e, s, i: pred[(pred.method == m) & (pred.experiment == e) & (pred.sequence == s) & (pred.frame == i)].iloc[0]
TR = dict(int_mean='Ortalama', int_median='Medyan', int_std='Standart sapma', int_min='Minimum', int_max='Maksimum', int_skewness='Çarpıklık', int_kurtosis='Basıklık', int_entropy='Entropi',
          shape_area='Alan', shape_perimeter='Çevre', shape_circularity='Dairesellik', shape_eccentricity='Dış merkezlik', shape_solidity='Doluluk', shape_major_axis='Büyük eksen', shape_minor_axis='Küçük eksen',
          shape_axis_ratio='Eksen oranı', tex_contrast='Kontrast', tex_dissimilarity='Farklılık', tex_homogeneity='Homojenlik', tex_energy='Enerji', tex_asm='ASM', tex_correlation='Korelasyon',
          tex_joint_entropy='Ortak entropi', tex_max_probability='En yüksek olasılık')
AG = dict(mean='ort.', std='std', median='medyan')
name = lambda c: f'{TR[c.split("__")[0]].lower()} ({AG[c.split("__")[1]]})' if '__' in c else TR[c].lower()
GR = dict(test='Test', val='Doğrulama', train='Geliştirme', buffer='Tampon')
nm = lambda m, g, s: int(((cells.method == m) & (cells.split == g) & (cells.sequence == s)).sum())
fsh = sel[sel.level == 'cell'].set_index(['method', 'feature'])
best_shape = max(fsh.loc[('A', c), 'fisher'] for c in TR if c.startswith('shape')), max(fsh.loc[('B', c), 'fisher'] for c in TR if c.startswith('shape'))
ex = vote('A', 'D12', '01', 8); e16a, e16b = vote('A', 'D16', '02', 10), vote('B', 'D16', '02', 10)
e12a = vote('A', 'D12', '02', 10)
dA, dB = fr.loc[('A', '01', 8)], fr.loc[('B', '01', 8)]
tot_seen = (ov[(ov.block_a == 'train') & (ov.block_b == 'test')].common.sum(), ov[(ov.block_a == 'train') & (ov.block_b == 'test')].n_b.sum())
low = lambda m, g, s: (seg[(seg.method == m) & (seg.split == g) & (seg.sequence == s) & (seg.stage == 'after') & (seg.reference == 'ST')][['n_border', 'n_low_solidity']].sum().sum(),
                       seg[(seg.method == m) & (seg.split == g) & (seg.sequence == s) & (seg.stage == 'after') & (seg.reference == 'ST')].count_pred.sum())
la, lb = low('A', 'train', '02'), low('B', 'train', '02')
part = gtm[(gtm.sequence == '01') & (~gtm.gt_full.astype(str).eq('True'))]
gt1 = b1[(b1.scope == 'kendi') & (b1['mask'] == 'GT')].iloc[0]
B3 = b3.set_index(['input', 'split']).balanced_accuracy
B4 = b4.set_index(['method', 'subset'])
P7, POSTN = cfg['postprocess'], int((post.stage == 'aday').sum())
head = lambda st: post[post.stage == st].iloc[0]
win = post[(post.stage == 'aday') & (post.close == P7['close']) & (post.open == P7['open']) & (post.area == P7['area']) & (post.split == P7['split'])].iloc[0]
ws = post[(post.stage == 'aday') & (post.close == P7['close']) & (post.open == P7['open']) & (post.area == P7['area']) & (post.split == 20)].iloc[0]
git = lambda *a: subprocess.run(['git', *a], capture_output=True, text=True).stdout.strip()
last = git('rev-parse', 'HEAD')
second = last if last and last != LOCK else 'bu dosyayı içeren commit'

T = []
add = T.append
add(f"""<div class="title"><p class="kicker">Görüntü İşleme · Yüksek Lisans Final Projesi · 2026–2027 Güz</p>

# Hücre çekirdeklerinden görüntü sekansını belirleme

<p>Ahmet Akkuş · Öğrenci no 254329037 · Seed {cfg['seed']}<br>GitHub: {REPO}</p></div>

## Özet

Bu çalışma, Fluo-N2DH-GOWT1 eğitim arşivindeki iki görüntü sekansının (01 ve 02) tek bir çekirdekten ve bir karedeki bütün çekirdeklerden ne ölçüde ayırt edilebildiğini inceler. Klasik segmentasyon (A) ve sıfırdan eğitilmiş U-Net (B) aynı karelerde çalıştırıldı, her ikisinin maskelerinden aynı 24 öznitelik çıkarıldı ve basit karar kurallarıyla 32 deney yapıldı.

**Birincil sonuç.** Parlaklık aralığı her çekirdekte eşitlendiğinde (D15) test dengeli doğruluğu A'da {f(ba('A', 'D15'))}, B'de {f(ba('B', 'D15'))} oldu. Bu değerler şans düzeyinin (0,5) biraz üzerindedir ve ortak aralıkta ölçülen dokuyu kullanan D06'nın {f(abs(C3.loc[('A', 'test'), 'D15_minus_D06_pp']), 1)} ve {f(abs(C3.loc[('B', 'test'), 'D15_minus_D06_pp']), 1)} yüzde puan altındadır. Çekirdek düzeyindeki ayrımın önemli bir bölümü parlaklık ölçeğinden gelmektedir.

**Diğer bulgular.** U-Net maskeleri test karelerinde daha başarılıydı (ST Dice {f(sg('B', 'dice'))} ve {f(sg('A', 'dice'))}). Kare düzeyinde istatistiksel özetler (D13, D14) iki yöntemde de 34 test karesinin tamamını doğru sınıflandırdı. Ancak yalnızca tüm karenin ortalama yoğunluğu da aynı başarıyı verdi. Bu nedenle kare düzeyindeki yüksek başarı, çekirdek biyolojisinin değil görüntüleme koşullarının da ürünü olabilir. Testteki {tot_seen[1]} izin {tot_seen[0]}'ü geliştirme blokunda da görüldüğünden sonuçlar yeni sekanslara genellenemez.

## 1. Amaç ve veri

Araştırma sorusu iki düzeylidir: Bir çekirdeğin hangi sekanstan geldiği tek başına belirlenebilir mi? Aynı karedeki çekirdekler birlikte değerlendirildiğinde karar nasıl değişir? Sınıf 0 sekans 01'i, sınıf 1 sekans 02'yi gösterir. Bu etiketler yalnızca iki kaydı ayırır; cihaz, hastalık veya hücre tipi anlamına gelmez.

Her sekansta 1024 × 1024 piksel, tek kanallı, 8 bitlik 92 kare vardır. Resmî yarışma test arşivi kullanılmadı. Kareler zaman bloklarına ayrıldı: 000–016 test, 022–037 doğrulama, 043–091 geliştirme. 017–021 ve 038–042 tampon olarak dışarıda bırakıldı.
""")
rows = []
for g in ('test', 'val', 'train'):
    for s in ('01', '02'):
        d = split[(split.split == g) & (split.sequence == s)]
        rows.append([GR[g], s, len(d), int(d.st_seg.sum()), int(d.gt_seg.sum()), int(pd.to_numeric(d.gt_full_coverage, errors='coerce').fillna(0).sum()), int(d.gt_tra.sum()), nm('A', g, s), nm('B', g, s)])
add(table(['Grup', 'Sekans', 'Kare', 'ST/SEG', 'GT/SEG', 'Tam kapsamlı GT', 'GT/TRA', 'A çekirdek', 'B çekirdek'], rows, 'Kare, anotasyon ve özniteliği çıkarılan çekirdek sayıları. Çekirdek sayıları, sınır ve doluluk kuralından geçen nesneleri gösterir.'))
o = ov.set_index(['sequence', 'block_a', 'block_b'])
add(f"""
**Anotasyon kapsamı.** Bir GT/SEG karesi, karedeki her GT/TRA işaretine en az bir GT/SEG pikseli değiyorsa tam kapsamlı sayıldı. Bu koşulu ana bloklarda yalnızca doğrulamadaki 01 t031 ve t033 karşıladı. Testte 01'in 11 GT karesinde 23 çekirdekten yalnızca 1–3'ü, 02'nin tek GT karesinde 25 çekirdekten 22'si etiketlidir. Eksik etiketler arka plan sayılamayacağından test için tam kare GT metriği verilmedi (NA).

**Bağımsızlık.** TRA kimlikleri sekans içinde karşılaştırıldı. Testteki izlerden geliştirmede de görülenler 01'de {o.loc[('01', 'train', 'test'), 'common']}/{o.loc[('01', 'train', 'test'), 'n_b']} (%{f(o.loc[('01', 'train', 'test'), 'pct_of_b'], 1)}), 02'de {o.loc[('02', 'train', 'test'), 'common']}/{o.loc[('02', 'train', 'test'), 'n_b']} (%{f(o.loc[('02', 'train', 'test'), 'pct_of_b'], 1)}) olarak sayıldı. Doğrulama ile geliştirme arasında bu oran 01'de %{f(o.loc[('01', 'train', 'val'), 'pct_of_b'], 1)}, 02'de %{f(o.loc[('02', 'train', 'val'), 'pct_of_b'], 1)}'dir. Beş karelik tampon aynı çekirdeğin tekrarını önlememektedir.

**Vizeyle örtüşme.** Vizede A yönteminin ayarı 01'in 15 karesinde seçilmişti. Bunlardan t001, t007 ve t014 bu projenin test blokundadır; 02'den 24–28 doğrulama, 44–48 ve 69–73 geliştirme blokundadır. A'nın 01 test sonuçları bu nedenle tam bağımsız sayılamaz.

**Görsel ön inceleme.** Sayısal sınıflandırma sonuçlarından önce doğrulamadan sekans başına beş kare seçildi, vize kareleri çekiliş dışında tutuldu, adlar gizlendi ve sıra karıştırıldı. Geliştirmeden birer etiketli örneğe bakılarak yapılan on tahminin {int((vis.visual == vis.sequence).sum())}'u doğruydu. Panelde bütün kareler aynı gri ölçekle gösterildi.

## 2. Yöntem
""")
add(figure('figures/pipeline.png', 'İki işlem hattı. Aynı kareler, aynı son işlem ve aynı öznitelik fonksiyonları kullanılır; her yöntem kendi merkezlerini kendi geliştirme verisinden hesaplar.'))
add(f"""
### 2.1 Yöntem A: klasik segmentasyon

Vizede seçilen E10 ayarı başlangıç alındı: ham görüntü, 5 × 5 Gauss filtresi, 101 × 101 pencereli yerel Gauss eşiği (C = −3) ve 100 pikselden küçük bölgelerin elenmesi. Eşikleme aynen korundu. Değişiklik yalnızca son işlemdedir ve iki yönteme birlikte uygulandı. Parametreler sekansa göre değiştirilmedi.

### 2.2 Yöntem B: U-Net

Dört seviyeli (16, 32, 64, 128 filtre; darboğaz 256) tek kanallı model rastgele ağırlıklarla başlatıldı. 98 geliştirme karesi 256 × 256 piksellik 1.568 yamaya ayrıldı. Hedef, ST etiketlerinin ikili halidir. Adam (öğrenme oranı 0,001), batch 8 ve BCEWithLogits + Dice kaybı kullanıldı. Yoğunluk ölçeği yalnızca geliştirme karelerinden geldi ([{ucfg['lo']}, {ucfg['hi']}]). En iyi model {ucfg['best_epoch']}. epoch'ta seçildi (doğrulama ST Dice {f(ucfg['val_dice'])}); beş epoch iyileşme olmayınca eğitim {len(trn)}. epoch'ta durdu. Eğitim NVIDIA GeForce RTX 5060 Ti üzerinde {f(ucfg['seconds'], 0)} saniye sürdü. Batch boyutu değiştirilmedi.
""")
add(figure('figures/unet_training_curves.png', f"U-Net kayıp ve Dice eğrileri. Kesikli çizgi seçilen epoch'tur. Doğrulama Dice değeri 5. epoch'ta {f(trn.val_dice[4])}'e düşüp toparlanmıştır.", 88))
add(f"""
Doğrulama eğrisindeki dalgalanma, seçilen ağırlığın tek bir iyi epoch'a dayandığını gösterir. Ayarlar yönergede sabit olduğundan eğitim yinelenmedi.

### 2.3 Ortak son işlem

{POSTN} aday (kapama 0–11 px, açma 0–4 px, alan eşiği 50–500 px, watershed kapalı veya 10–20 px tepe aralığı) yalnızca 32 doğrulama karesinde karşılaştırıldı. Seçim kuralı şudur: ortalama ST Dice'ı en iyinin 0,01 yakınında kalan adaylardan, A ve B'nin ortalama sayım MAE'si en düşük olan seçilir. İlk taramada en iyi değerler aralığın kenarına geldiği için kapama ve alan aralıkları doğrulama sonuçlarına bakılarak iki kez genişletildi. Kural önceden kaydedilmedi, doğrulama taramaları sırasında kesinleşti ve bütün adaylara aynı biçimde uygulandı. Test kareleri bu aşamada kullanılmadı.
""")
add(table(['Ayar', 'A Dice', 'B Dice', 'A MAE', 'B MAE'],
          [['Ham maske'] + [f(head('ham')[c], k) for c, k in (('dice_A', 3), ('dice_B', 3), ('mae_A', 2), ('mae_B', 2))],
           ['Vize E10 (yalnızca alan ≥ 100)'] + [f(head('E10')[c], k) for c, k in (('dice_A', 3), ('dice_B', 3), ('mae_A', 2), ('mae_B', 2))],
           ['**Seçilen: kapama 7, delik doldurma, alan ≥ 100**'] + [f(win[c], k) for c, k in (('dice_A', 3), ('dice_B', 3), ('mae_A', 2), ('mae_B', 2))],
           ['Seçilen + watershed (20 px)'] + [f(ws[c], k) for c, k in (('dice_A', 3), ('dice_B', 3), ('mae_A', 2), ('mae_B', 2))]],
          'Eski ve yeni son işlem, aynı 32 doğrulama karesinde (ST Dice ve TRA sayımı).'))
add(f"""
Watershed sayım hatasını artırdığı için kullanılmadı; çekirdekler 8 komşuluklu bağlı bileşenlerle etiketlendi. Sınıra değen veya doluluğu 0,80'in altında olan nesneler sayımda bırakıldı, öznitelik analizinden çıkarıldı. Bu kuralın 02 geliştirme karelerinde elediği nesne oranı A'da %{f(100*la[0]/la[1], 1)} ({int(la[0])}/{int(la[1])}), B'de %{f(100*lb[0]/lb[1], 1)} ({int(lb[0])}/{int(lb[1])}) oldu. A'nın çekirdek düzeyi sonuçları bu nedenle daha seçilmiş bir örneklemi temsil eder.

### 2.4 Öznitelikler

Her çekirdekten sekiz yoğunluk, sekiz şekil ve sekiz GLCM ölçüsü çıkarıldı (Ek A). Yoğunluk ve doku ham piksellerden, yalnızca maske içinden hesaplandı. Histogram ve GLCM aralığı geliştirme karelerinin ortak [{cfg['intensity_range']['lo']}, {cfg['intensity_range']['hi']}] aralığıdır. GLCM'de iki ucu da çekirdek içinde olan piksel çiftleri kullanıldı, matris simetrik yapılıp normalize edildi ve dört yönün geçerli değerlerine eşit ağırlık verildi. Kare düzeyinde her ölçünün ortalaması, popülasyon standart sapması ve medyanı alındı (72 değer).
""")
add(table(['Yöntem', 'L', 'd', 'Nesne', 'Kullanılabilir', 'Kontrast 01 / 02', 'Homojenlik 01 / 02', 'Fisher (kontrast / homojenlik)'],
          [[r.method, r.levels, r.distance, int(r.n), int(r.usable), f'{f(r.contrast_01, 2)} / {f(r.contrast_02, 2)}', f'{f(r.homogeneity_01, 2)} / {f(r.homogeneity_02, 2)}', f'{f(r.fisher_contrast, 2)} / {f(r.fisher_homogeneity, 2)}'] for r in pilot.itertuples()],
          'GLCM ön deneyi, geliştirmeden sekans başına dört kare.'))
add(f"""
Bir piksel uzaklık, iki sekansı iki piksele göre daha iyi ayırdı. L = 32'de bütün nesneler kullanılabildi; L = 16'da B'de bir nesne tek gri düzeye düştü ve korelasyonu tanımsız kaldı. İki yöntem için ortak öneri L = 32 ve d = 1'dir; bu, yönergedeki ana ayarla aynıdır.

### 2.5 Seçim ve karar kuralları

Sonsuz değerler eksik sayıldı, eksikler geliştirme medyanıyla dolduruldu. Özellikler Fisher puanına göre sıralandı; seçilmiş bir özellikle mutlak Spearman korelasyonu 0,90 veya üzeri olanlar sona ertelendi. Ölçekleme geliştirme ortalaması ve ddof = 0 sapmasıyla yapıldı. D01–D10 ve D13–D15 en yakın sınıf merkezini, D11 tek eşiği, D12 ve D16 çoğunluk oyunu kullanır. Çekirdek düzeyinde eksik değer veya sabit çekirdek çıkmadı; D15 için doldurulan nesne sayısı {int(cells.constant.sum())}'dır. Kare düzeyinde `int_min__median` sütunu geliştirmede sabit olduğundan elendi ve D13'ün fiilî boyutu {int(M.loc[('A', 'D13', 'test'), 'n_features'])} oldu.

D12 için D08–D10 doğrulamada karşılaştırıldı. Üç aday da iki yöntemde {f(d12v.frame_ba.min())} kare dengeli doğruluğu verdi. Eşitlikte daha az özellik kuralıyla {cfg['D12']['A']} (üç özellik) seçildi.

**Kilit.** Yapılandırma ve test tahminleri, test sınıflandırma ölçütleri hesaplanmadan önce ayrı bir commit'e kaydedildi (`{LOCK[:12]}`). Segmentasyonun test Dice ve sayım değerleri bu commit'ten önce, son işlem ayarı kilitlendikten sonra hesaplanmıştı.

## 3. Bulgular

### 3.1 Segmentasyon ve sayım
""")
rows = []
for s in ('01', '02', 'toplam'):
    for m in 'AB': rows.append([m, s, int(sg(m, 'n', s=s))] + [f(sg(m, c, s=s), k) for c, k in (('dice', 3), ('iou', 3), ('precision', 3), ('recall', 3), ('mae', 2), ('rmse', 2))] + [sgn(sg(m, 'bias', s=s), 2), f(sg(m, 'exact', s=s), 2), f(sg(m, 'ms', s=s), 0)])
add(table(['Yöntem', 'Sekans', 'n', 'Dice', 'IoU', 'Kesinlik', 'Duyarlılık', 'MAE', 'RMSE', 'Yanlılık', 'Tam eşl.', 'ms/kare'], rows, 'Test sonuçları, son işlemden sonra. Piksel ölçütleri ST, sayım GT/TRA referansına göredir. n iki ölçüt için de aynıdır.'))
add(f"""
B test maskelerinde A'dan {f(sg('B', 'dice')-sg('A', 'dice'))} Dice daha iyidir. Farkın kaynağı duyarlılıktır ({f(sg('B', 'recall'))} ve {f(sg('A', 'recall'))}); iki yöntemin kesinliği yakındır. Doğrulamada Dice sıralaması aynıdır (A {f(sg('A', 'dice', 'val'))}, B {f(sg('B', 'dice', 'val'))}), sayım MAE'si ise neredeyse eşittir (A {f(sg('A', 'mae', 'val'), 2)}, B {f(sg('B', 'mae', 'val'), 2)}). Sayım üstünlüğü bu yüzden yalnızca test blokunda gözlenmiştir. Son işlem öncesi ve sonrası test Dice değerleri A'da {f(sg('A', 'dice', st='before'))} ve {f(sg('A', 'dice'))}, B'de {f(sg('B', 'dice', st='before'))} ve {f(sg('B', 'dice'))} oldu.

GT ile piksel ölçümü yalnızca iki tam kapsamlı doğrulama karesinde (01 t031, t033) yapılabildi: A Dice {f(sg('A', 'dice', 'val', r='GT'))}, B Dice {f(sg('B', 'dice', 'val', r='GT'))} (n = 2). Süreye ön işleme, tahmin ve son işlem dahildir, kare okuma dahil değildir. B'nin tahmini GPU'da, diğer adımlar tek CPU işleminde ölçüldüğünden süreler aynı donanımı karşılaştırmaz.
""")
add(figure('ozel/maske_ornekleri.png', 'Doğrulamadan birer kare: ham görüntü, ST referansı ve iki yöntemin son işlem öncesi ve sonrası maskeleri. Silik çekirdekler A maskesinde parçalı kalır.'))
add(figure('figures/counts_by_frame.png', 'Kareye göre referans ve tahminî çekirdek sayıları. Gri alanlar veri gruplarıdır.', 86))
add('\n### 3.2 Öznitelik dağılımları ve seçim\n')
rows = []
for c in ('tex_homogeneity', 'tex_contrast', 'int_mean', 'int_skewness', 'shape_area', 'shape_circularity'):
    for m in 'AB':
        r = fsh.loc[(m, c)]; k = 0 if c == 'shape_area' else 2
        rows.append([m, TR[c], f'{f(r.mean0, k)} ± {f(r.sd0, k)}', f'{f(r.mean1, k)} ± {f(r.sd1, k)}', f(r.fisher), sgn(r.cohen_d, 2), int(r.fisher_rank), int(r.selection_order) if r.selection_order <= 10 else 'seçilmedi'])
add(table(['Yöntem', 'Öznitelik', '01 ort. ± ss', '02 ort. ± ss', 'Fisher', 'Cohen d', 'Fisher sırası', 'Seçim sırası'], rows, 'Geliştirmede ayrışma örnekleri. 24 özelliğin tamamı Ek B ve selection.csv dosyasındadır. Alan px² birimindedir.'))
add(figure('figures/class_distributions.png', 'Geliştirmede bir yoğunluk, bir şekil ve bir doku özelliğinin sınıf dağılımları.', 96))
add(f"""
Ortalama yoğunluk ve kontrastta 01'in dağılımı daha geniştir ve yüksek değerlere uzanır; düşük değerlerde iki sınıf örtüşür. Alan dağılımları neredeyse üst üstedir, 02'de hem çok küçük hem çok büyük nesneler vardır. En yüksek şekil Fisher puanı A'da {f(best_shape[0], 2)}, B'de {f(best_shape[1], 2)} iken homojenlik {f(fsh.loc[('A', 'tex_homogeneity'), 'fisher'], 2)} ve {f(fsh.loc[('B', 'tex_homogeneity'), 'fisher'], 2)} alır. Ardışık karelerdeki çekirdekler bağımsız olmadığından bu istatistikler betimseldir.
""")
add(figure('figures/feature_scatter.png', 'Tek başına zayıf iki özelliğin birlikte ayrımı. Başlıklar geliştirme içindeki (eğitim) dengeli doğruluktur, bağımsız başarı değildir.', 86))
add(figure('figures/correlation_heatmap.png', 'Geliştirmede Spearman korelasyonları. Yoğunluk ve ortak aralıklı doku ölçüleri aynı bilgiyi büyük ölçüde paylaşır.'))
add(figure('figures/top10_ranking.png', 'Seçilen ilk 10 özelliğin A ve B sıralaması.', 84))
top10 = {m: set(cfg['selected_features'][f'{m}_cell']) for m in 'AB'}
add(f"""
İki yöntemin ilk üç özelliği aynıdır: {', '.join(name(c) for c in cfg['selected_features']['A_cell'][:3])}. İlk 10'da {len(top10['A'] & top10['B'])} özellik ortaktır; A {', '.join(name(c) for c in top10['A']-top10['B'])}, B {', '.join(name(c) for c in top10['B']-top10['A'])} özelliğini ayrıca seçti. Korelasyon elemesi, homojenlikle yüksek ilişkili olan ortalama, medyan, kontrast ve ortak entropiyi sona erteledi. İlk 10'a ulaşmak için ertelenen özellik geri eklenmedi. Kare düzeyinde D14, A için {', '.join(name(c) for c in cfg['selected_features']['A_frame'][:3])}; B için {', '.join(name(c) for c in cfg['selected_features']['B_frame'][:3])} ile başlar.

### 3.3 32 ana deney
""")
rows = []
UN = dict(cell='Çekirdek', frame='Kare')
for e in sorted(met.experiment.unique()):
    a = M.loc[('A', e, 'test')]
    nf = f"{int(a.n_features)}" if e not in ('D12', 'D16') else ('D10' if e == 'D12' else 'D15')
    rows.append([f'**{e}**' if e in ('D15', 'D16') else e, UN[a.unit], nf] + [f(v) for m in 'AB' for v in (ba(m, e, 'val'), ba(m, e), f1(m, e, 'val'), f1(m, e))])
add(table(['Deney', 'Birim', 'Boyut', 'A BA val', 'A BA test', 'A F1 val', 'A F1 test', 'B BA val', 'B BA test', 'B F1 val', 'B F1 test'], rows,
          f"Dengeli doğruluk (BA) ve F1, doğrulama (val) ve test. Testte çekirdek sayısı n₀/n₁: A {nm('A','test','01')}/{nm('A','test','02')}, B {nm('B','test','01')}/{nm('B','test','02')}; kare sayısı 17/17. Karar kapsamı bütün deneylerde 1,000'dır."))
add(figure('figures/experiment_overview.png', 'Bütün deneylerin dengeli doğruluğu. İçi boş işaret doğrulama, dolu işaret testtir.', 96))
add(figure('figures/confusion_matrices.png', 'Test karışıklık matrisleri. Satır gerçek, sütun tahmin edilen sekanstır. "Karar yok" kaydı oluşmadı.'))
add(f"""
Çekirdek düzeyinde en iyi sonuç tek özellikli D11'den geldi (A {f(ba('A', 'D11'))}, B {f(ba('B', 'D11'))}). Şekil tek başına (D02) şans düzeyindedir. Kare düzeyinde D13 ve D14 bütün test karelerini doğru sınıflandırdı. D12, A'da tek karede yanıldı ({ex.sequence} t{ex.frame:03}, oylar {int(ex.n0)}–{int(ex.n1)}). 34 karede bir kare, dengeli doğrulukta yaklaşık 2,9 puan değiştirir; ardışık kareler de bağımsız olmadığından küçük farklar kesin üstünlük sayılmamalıdır.

### 3.4 D15: parlaklık etkisini azaltma
""")
rows = [[m, GR[g]] + [f'{f(C3.loc[(m, g), e+"_ba"])} / {f(C3.loc[(m, g), e+"_f1"])}' for e in ('D06', 'D07', 'D15')] + [sgn(C3.loc[(m, g), 'D15_minus_D06_pp']), sgn(C3.loc[(m, g), 'D07_minus_D06_pp'])] for m in 'AB' for g in ('val', 'test')]
add(table(['Yöntem', 'Grup', 'D06 BA / F1', 'D07 BA / F1', 'D15 BA / F1', 'D15 − D06 (yp)', 'D07 − D06 (yp)'], rows, 'Aynı çekirdek kimlikleri ve aynı şekil özellikleriyle parlaklık karşılaştırması. yp: dengeli doğrulukta yüzde puan.'))
add(f"""
**Normalizasyonun etkisi.** Çekirdek içi normalizasyon dengeli doğruluğu her yöntem ve grupta düşürdü. Testte kayıp A'da {f(abs(C3.loc[('A', 'test'), 'D15_minus_D06_pp']), 1)}, B'de {f(abs(C3.loc[('B', 'test'), 'D15_minus_D06_pp']), 1)} yüzde puandır. Ortak aralıkta kontrast ve homojenlik, parlak bir çekirdeğin daha çok gri düzeye yayılmasını da ölçer. D06 ile D15 arasındaki fark, bu parlaklık bileşeninin katkısını gösterir.

**Birinci derece özelliklerin katkısı.** D07 − D06 farkı testte {sgn(C3.loc[('A', 'test'), 'D07_minus_D06_pp'])} (A) ve {sgn(C3.loc[('B', 'test'), 'D07_minus_D06_pp'])} (B) puandır; yoğunluk eklemek kazanç sağlamadı. Ortak aralıklı doku zaten parlaklığı taşıdığından sekiz yoğunluk ölçüsü yeni bilgi yerine tekrar ekler ve en yakın merkez kuralında bu tekrarın ağırlığı artar.

**Kalan bilgi.** D15 yine de D02'nin (yalnızca şekil, A {f(ba('A', 'D02'))}, B {f(ba('B', 'D02'))}) üzerindedir. Bu artık başarı tümüyle parlaklıktan bağımsız sayılamaz: normalize ortak entropi ile ham ortalama yoğunluk arasındaki Spearman korelasyonu geliştirmede A'da {f(rho[('A', 'ntex_joint_entropy')], 2)}, B'de {f(rho[('B', 'ntex_joint_entropy')], 2)}'dır. Silik bir çekirdeğin 8 bitlik değerleri az sayıda düzeye düşer; min–maks esnetmesi bu kaba kuantalamayı ve gürültüyü büyütür ama kaybolan düzeyleri geri getirmez. Minimum ve maksimum tek piksele bağlı olduğundan aykırı parlak noktalar ölçeği değiştirir. Maske arka plana taşarsa minimum da düşer. Normalizasyon doğrusal ölçeği giderir; sinyal/gürültü oranını, kuantalama izini ve sınır etkisini koruyabilir.

### 3.5 D16: çekirdek oylarıyla kare kararı
""")
rows = [[m, GR[g]] + [f'{f(ba(m, e, g))} / {f(f1(m, e, g))}' for e in ('D12', 'D16')] + [f'{int(M.loc[(m, "D16", g), "tn"])}/{int(M.loc[(m, "D16", g), "n0"])}', f'{int(M.loc[(m, "D16", g), "tp"])}/{int(M.loc[(m, "D16", g), "n1"])}',
         int(((lambda q: q.n0 == q.n1)(pred[(pred.method == m) & (pred.experiment == 'D16') & (pred.split == g)])).sum())] for m in 'AB' for g in ('val', 'test')]
add(table(['Yöntem', 'Grup', 'D12 BA / F1', 'D16 BA / F1', 'D16 doğru 01', 'D16 doğru 02', 'Eşit oylu kare'], rows, 'Aynı karelerde D12 ve D16.'))
add(f"""
Oylama D15'in çekirdek başarısını kare düzeyinde yükseltti, çünkü tek tek zayıf ama aynı yöne eğilimli kararlar birleşti. İki yöntemde de 01 karelerinin tamamı doğruyken hatalar 02'de toplandı. D16'nın D12'nin gerisinde kalması yalnızca oylamadan değil, özniteliklerin de değişmesinden kaynaklanır. D15 ile D16'nın örnek birimleri farklı olduğundan değerleri doğrudan çıkarılmamalıdır.

**Bir karenin oyları.** 02 t010'da A-D15 çekirdekleri {int(e16a.n0)}'e {int(e16a.n1)} oyla 01'i seçti ve kare yanlış sınıflandı. Aynı karede ortalama uzaklıklar d₀ = {f(e16a.mean_d0, 2)}, d₁ = {f(e16a.mean_d1, 2)} olup 02'ye daha yakındır, fakat uzaklık yalnızca eşitlikte kullanılır. B-D15 aynı karede {int(e16b.n0)}–{int(e16b.n1)} eşit kaldı ve küçük d₁ ({f(e16b.mean_d1, 2)}; d₀ = {f(e16b.mean_d0, 2)}) sayesinde doğru karar verdi. A-D12 ise {int(e12a.n0)}–{int(e12a.n1)} oyla doğruydu.

## 4. Kontrol deneyleri ve hata analizi

### 4.1 Görsel tahmin

On doğrulama karesinde görsel tahmin, A-D12 ve B-D12 sırasıyla {int((vis.visual == vis.sequence).sum())}/10, {int((vis.A_D12 == vis.sequence).sum())}/10 ve {int((vis.B_D12 == vis.sequence).sum())}/10 doğruydu. Hiçbirinde hata olmadığından hataların örtüşüp örtüşmediği bu örneklemde sınanamaz. Bu küçük deneme kişisel gözlemdir. İnsan gözlemci çekirdeklerin dizilimini de görür; bu bilgi model girdilerinde yoktur.

### 4.2 Ön işlemenin D07'ye etkisi
""")
add(table(['Yöntem', 'Grup', 'Ham', 'Kare min–maks', 'CLAHE', 'Min–maks − ham (yp)', 'CLAHE − ham (yp)'],
          [[m, GR[g]] + [f(PRE[(m, v, g)]) for v in ('raw', 'minmax', 'clahe')] + [sgn(100*(PRE[(m, v, g)]-PRE[(m, 'raw', g)])) for v in ('minmax', 'clahe')] for m in 'AB' for g in ('val', 'test')],
          'D07 dengeli doğruluğu. Maskeler sabittir; özellikler, ölçek ve merkezler her sürümde yeniden hesaplandı. CLAHE: clipLimit = 2,0, tileGridSize = (8, 8).'))
add(f"""
Kare bazlı normalizasyon başarıyı düşürdü. Her karenin en parlak pikseli 1'e taşındığında sekanslar arasındaki mutlak parlaklık farkının bir bölümü silinir. CLAHE bu kaybı geri getirmedi. Sabit kare yoktu. Sonuç, ham D07'nin başarısının kısmen mutlak yoğunluk ölçeğine dayandığını destekler.

### 4.3 Sınır hatası

GT bulunan karelerde nesneler IoU ≥ 0,50 koşuluyla bire bir eşleştirildi. İki yöntemin de eşleştiği {int(bnd.n.iloc[0])} çekirdek vardır.
""")
add(table(['Ölçü', 'GT ort.', 'A ort. fark', 'B ort. fark', 'A medyan', 'B medyan', "B'nin daha yakın olduğu (%)"],
          [[TR[r.feature], f(r.gt_mean, 0 if r.feature == 'shape_area' else 2)] + [f(v, 1 if r.feature in ('shape_area', 'shape_perimeter') else 3) for v in (r.A_mae, r.B_mae, r.A_median, r.B_median)] + [f(r.B_closer_pct, 0)] for r in bnd.itertuples()],
          "Ortak eşleşen çekirdeklerde GT'ye göre mutlak fark."))
add(f"""
B altı ölçünün beşinde ortalama olarak GT'ye daha yakındır. Çevrede B'nin ortalama farkı daha büyük, medyan farkı daha küçüktür; birkaç birleşik veya çıkıntılı nesne ortalamayı yükseltir. En duyarlı ölçüler alan ve dairesellik, en az etkilenen entropidir. Bu karşılaştırma iki yöntemin de bulduğu çekirdeklerle sınırlıdır ve çoğunluğu (99/139) 02'dendir.

**Kısmi GT'nin gösterdiği.** 01'in kısmi etiketli karelerindeki {len(part)} GT çekirdeğinden A {int((part.A_object > 0).sum())}, B {int((part.B_object > 0).sum())} tanesiyle eşleşti. Bunların çoğu ortalama yoğunluğu 5 dolayında olan ve birbirine değen aynı iki çekirdektir. A bunları parçalar. B alanlarını bulur fakat tek nesnede birleştirir. Tam kare Dice bu hatayı küçük gösterir.

### 4.4 Hata galerisi
""")
add(figure('ozel/hata_galerisi.png', 'Gözlenen hata türleri. B için parçalanma gözlenmedi. A için birleşme testte gözlenmedi, örnek doğrulamadandır. A için fazladan nesne (01 t010) görüntünün köşesinde kaldığından kırpıntının sol üstünde görünür.'))
K = ['merged', 'fragmented', 'extra', 'missed']
E = errc.groupby(['method', 'split'])[K].sum()
add(table(['Yöntem', 'Grup', 'Birleşmiş', 'Parçalanmış', 'Fazladan', 'Kaçırılmış'], [[m, GR[g]] + [int(E.loc[(m, g), k]) for k in K] for m in 'AB' for g in ('val', 'test')],
          'Hata sayıları. Birleşmiş: en az iki TRA işaretinin yarısından fazlasını kapsayan nesne. Parçalanmış: bir ST çekirdeğinin en az %10\'unu kapsayan birden çok nesne. Fazladan: TRA ve ST ile örtüşmeyen nesne. Kaçırılmış: hiçbir nesneyle örtüşmeyen TRA işareti.'))
add(f"""
Birleşme, değen silik çekirdekler arasındaki boşluğun kapama veya U-Net tarafından doldurulmasından; parçalanma, silik çekirdekte yalnızca parlak beneklerin yerel eşiği geçmesinden kaynaklanabilir. Testteki fazladan nesnelerin çoğu (A'da 41/56, B'de 48/73) görüntü kenarına değer; bunlar kenarda kesilmiş ve referansta işaretlenmemiş çekirdekler olabilir. Kalanlar arasında küçük parlak kalıntılar vardır. Kaçırılanlar arka plana yakın yoğunluktadır. Galerideki iki yanlış sınıf örneği, uzaklık farkı en büyük D15 hatalarıdır; ikisi de oval ve silik 01 çekirdekleridir ve gözle ayırt edici bir şekil taşımaz.

## 5. Bonus deneyleri

Bu bölüm 32 ana deneyin dışındadır.

**B1, referans maskeler.** GT maskeleriyle D07, testte {int(gt1.test_n0)} ve {int(gt1.test_n1)} çekirdekte {f(gt1.balanced_accuracy)} dengeli doğruluk ve {f(gt1.f1)} F1 verdi. Merkezin 01 tarafı yalnızca {int(gt1.train_n0)} geliştirme çekirdeğine dayanır ve bunlar yukarıda açıklanan silik çekirdeklerdir; 02 testi de tek karedir. A ve B, geliştirmedeki 01 GT çekirdeklerinin hiçbirinde kullanılabilir eşleşme vermediği için merkezleri hesaplanamadı ve sonuçları NA'dır. GT ile A/B farkı bu nedenle yorumlanamaz. ST, GT yerine kullanılmadı.
""")
add(table(['Maske', 'Geliştirme çekirdek 01/02', 'Test çekirdek 01/02', 'Test kare 01/02', 'BA', 'F1'], [[r['mask'], f'{r.train_n0}/{r.train_n1}', f'{r.test_n0}/{r.test_n1}', r.test_frames, f(r.balanced_accuracy), f(r.f1)] for _, r in b1[b1.scope == 'kendi'].iterrows()], 'B1, açıklamalı çekirdeklerde D07.'))
add(f"""
**B2, aynı çekirdekler.** Kayıtlı A-D07 ve B-D07 test tahminleri {int(b2.n)} ortak GT çekirdeğinde ({int(b2.n0)} adet 01, {int(b2.n1)} adet 02) karşılaştırıldı. İkisinin de doğru bildiği {int(b2.both_correct)}, yalnız A {int(b2.only_A)}, yalnız B {int(b2.only_B)}, ikisinin de yanıldığı {int(b2.both_wrong)}. Ortak kümede iki yöntemin dengeli doğruluğu {f(b2.A_common_ba)}, F1 değeri {f(b2.A_common_f1)}'tür; bütün nesnelerde dengeli doğruluk A {f(b2.A_all_ba)}, B {f(b2.B_all_ba)}, F1 {f(b2.A_all_f1)} ve {f(b2.B_all_f1)}'dir. 01 tek çekirdekle temsil edildiğinden ortak kümedeki yüksek dengeli doğruluk bir üstünlük kanıtı değildir. Aynı nesnede kararların tümüyle aynı olması, D07'deki küçük A–B farkının nesne kümelerinden geldiğiyle uyumludur.

**B3, arka plan.**
""")
add(table(['Girdi', 'Boyut', 'Doğrulama BA', 'Test BA', 'Test F1'], [[i, int(b3[b3.input == i].n_features.iloc[0]), f(B3[(i, 'val')]), f(B3[(i, 'test')]), f(b3[(b3.input == i) & (b3.split == 'test')].f1.iloc[0])] for i in b3.input.unique()],
          'B3, kare düzeyi (32 doğrulama, 34 test karesi). Arka planın medyan ve minimumu geliştirmede sabit olduğundan altı özellik kullanıldı.'))
add(f"""
Çekirdek içermeyen arka plan bile testte {f(B3[('Arka plan, 8 yoğunluk', 'test')])} dengeli doğruluk verdi. Olası nedenler dedektör kazancı ve lazer gücü farkı, odak dışı ışık, algılanmamış silik çekirdekler ve 3 piksellik genişletmenin dışında kalan çekirdek halesidir. Bu veriyle nedenler birbirinden ayrılamaz. Tek bir tüm kare ortalaması D13'le aynı başarıyı verdiğinden, kare düzeyindeki kusursuz sonuç zengin öznitelik setinin gerekli olduğunu göstermez.

**B4, tekrarlayan izler.** Testteki benzersiz izlerden geliştirmede de görülenlerin oranı %{f(100*tot_seen[0]/tot_seen[1], 1)} ({tot_seen[0]}/{tot_seen[1]}) oldu.
""")
add(table(['Yöntem', 'Alt küme', 'Çekirdek 01/02', 'İz 01/02', 'BA', 'F1'], [[r.method, r.subset, f'{r.n0}/{r.n1}', f'{r.tracks0}/{r.tracks1}', f(r.balanced_accuracy), f(r.f1)] for r in b4.itertuples()],
          f"B4, sabit D07 tahminleri. Eşleşmeyen TRA işareti: A {int(b4[b4.method == 'A'].unmatched.iloc[0])}/{int(b4.markers.iloc[0])}, B {int(b4[b4.method == 'B'].unmatched.iloc[0])}/{int(b4.markers.iloc[0])}."))
add(f"""
Ortak izler çıkarılınca başarı düşmedi, yükseldi. Bu, sızıntı olmadığının kanıtı değildir: kalan kümede 01 tek bir izden gelir ve örnek sayısı çok küçüktür.

## 6. Tartışma

**1. Dice ve sayımda hangi yöntem daha başarılı? Daha iyi maske daha iyi sekans tahmini sağladı mı?** Testte B daha başarılıdır: Dice {f(sg('B', 'dice'))} ve {f(sg('A', 'dice'))}, sayım MAE {f(sg('B', 'mae'), 2)} ve {f(sg('A', 'mae'), 2)}. Sınıflandırmada aynı yönde fakat küçük farklar vardır: D07'de {sgn(100*(ba('B', 'D07')-ba('A', 'D07')))}, D15'te {sgn(100*(ba('B', 'D15')-ba('A', 'D15')))} yüzde puan. D13 ve D14'te fark yoktur. 01 t008 karesinde A'nın Dice değeri {f(dA.dice)}, sayım hatası {sgn(dA.count_error, 0)}; B'nin {f(dB.dice)} ve {sgn(dB.count_error, 0)}'dir. Bu karede A-D12 {int(ex.n0)}–{int(ex.n1)} oyla yanıldı, B-D12 {int(vote('B', 'D12', '01', 8).n0)}–{int(vote('B', 'D12', '01', 8).n1)} oyla doğru bildi. Yine de A'nın aynı düzeyde Dice değerine sahip diğer kareleri doğru sınıflandığından bu örnek nedensellik göstermez.

**2. Hangi grup en ayırt ediciydi? Boyut neyi değiştirdi?** Tek gruplar içinde doku öndedir (D03: A {f(ba('A', 'D03'))}, B {f(ba('B', 'D03'))}), ardından yoğunluk (D01: {f(ba('A', 'D01'))} ve {f(ba('B', 'D01'))}) gelir, şekil ayırt edici değildir. Tek eşik (D11: {f(ba('A', 'D11'))} ve {f(ba('B', 'D11'))}), üç özellikten (D10: {f(ba('A', 'D10'))} ve {f(ba('B', 'D10'))}) ve 24 özellikten (D07: {f(ba('A', 'D07'))} ve {f(ba('B', 'D07'))}) daha iyidir. En yakın merkez kuralı bütün standartlaştırılmış özelliklere eşit ağırlık verdiği için zayıf özellikler güçlü olanı seyreltir. A ve B ilk üçte aynı, ilk 10'da {len(top10['A'] & top10['B'])} ortak özelliği seçti.

**3. Çekirdek ve kare kararları nasıl farklılaştı?** D10'da {f(ba('A', 'D10'))} ve {f(ba('B', 'D10'))} olan çekirdek başarısı, aynı tahminler oylanınca D12'de {f(ba('A', 'D12'))} ve {f(ba('B', 'D12'))} oldu. Bir karede iki sekansa benzeyen çekirdekler birlikte bulunur; oylama çoğunluğun eğilimini ortaya çıkarır. İstatistiksel özetler (D13, D14: 1,000) A'da oylamadan bir kare daha iyi, B'de eşittir. Bu fark tek kareye dayanır.

**4. Ön işleme ve sınır neyi değiştirdi?** Kare min–maks normalizasyonu D07'yi testte A'da {f(100*(PRE[('A', 'raw', 'test')]-PRE[('A', 'minmax', 'test')]), 1)}, B'de {f(100*(PRE[('B', 'raw', 'test')]-PRE[('B', 'minmax', 'test')]), 1)} yüzde puan düşürdü. Sınır farkı en çok alanı ve daireselliği, en az entropiyi etkiledi. D15'teki düşüş ve B3'teki arka plan başarısı aynı yöne işaret eder: sekans kimliği büyük ölçüde görüntü parlaklığıyla ilişkilidir. Sekans tek bir çekim olduğundan görüntüleme ayarı, zamanla değişen sinyal ve hücre popülasyonu birbirine karışıktır; bu veriyle ayrılamaz. Kare ortalaması testte ve geliştirmede aynı değildir; zaman içindeki bu kayma doğrulamadan teste görülen küçük düşüşlere katkıda bulunmuş olabilir.

**5. Görsel tahmin algoritmayla örtüştü mü? Yeni veri nasıl toplanmalı?** Karar düzeyinde tam örtüşme vardır, hata olmadığından hata örtüşmesi değerlendirilemez. Genelleme için çok sayıda bağımsız sekans gerekir: farklı günlerde, farklı kaplarda, aynı ve bilinçli değiştirilmiş kazanç ve lazer ayarlarıyla kaydedilmiş, mümkünse yoğunluk kalibrasyonu içeren kayıtlar. Bölünme kare yerine sekans ve deney günü düzeyinde yapılmalı, izler gruplar arasında paylaşılmamalıdır. Hedef sınıf, görüntüleme ayarıyla dengelenmelidir. İki sekansın kimliğini değil, tekrarlanabilir bir biyolojik veya teknik koşulu hedeflemek gerekir.

### Sınırlılıklar

- Her sınıf tek bir sekanstır. Örnek sayısı çekirdek veya kare değil, bağımsız kayıt açısından sınıf başına birdir.
- Test ve geliştirme aynı çekirdeklerin farklı zamanlarını içerir.
- U-Net ST ile eğitildi ve son işlem ST ile seçildi. ST tabanlı Dice, B'nin lehine bir yakınlık içerebilir.
- Doluluk kuralı A'da daha çok nesne eledi. Çekirdek düzeyindeki A–B farkları aynı nesne kümesine dayanmaz.
- A'nın eşikleme ayarı vizede, bu projenin üç test karesini de içeren karelerde seçilmişti.

## 7. Sonuç

Çekirdek başına karar iki sekansı şans düzeyinin üzerinde fakat sınırlı ayırır. Çekirdekler kare düzeyinde birleştirildiğinde ayrım çok güçlenir. Daha iyi segmentasyon (B) ölçüleri GT'ye yaklaştırmış, sınıflandırmaya katkısı küçük kalmıştır. Birincil deney D15, parlaklık aralığı eşitlendiğinde başarının {f(ba('A', 'D15'))} ve {f(ba('B', 'D15'))}'e indiğini, kalan bilginin de parlaklıktan tümüyle arınmadığını gösterir. Bulgular bu iki kaydın birbirinden nasıl ayrıldığını açıklar, yeni kayıtlar için bir sınıflandırıcı önermez.

## Kaynaklar ve kullanılan kodlar

1. Cell Tracking Challenge, [2B veri setleri](https://celltrackingchallenge.net/2d-datasets/), Fluo-N2DH-GOWT1 eğitim arşivi.
2. Ronneberger O., Fischer P., Brox T. (2015). [U-Net: Convolutional Networks for Biomedical Image Segmentation](https://arxiv.org/abs/1505.04597).
3. Haralick R. M., Shanmugam K., Dinstein I. (1973). [Textural Features for Image Classification](https://doi.org/10.1109/TSMC.1973.4309314). IEEE Transactions on Systems, Man, and Cybernetics.
4. `UNet_Starter_v2.ipynb`, ders tarafından sağlanan başlangıç defteri. Yalnızca `SON_BES` ve `PILOT` değiştirildi.
5. NumPy, SciPy, pandas, scikit-image, OpenCV, Matplotlib ve PyTorch. Sürümler `requirements.txt` dosyasındadır.
6. Vize projesinin `analysis_pipeline.py` dosyası, A yönteminin kaynağı.
7. Kodun ve rapor taslağının hazırlanmasında Claude (Anthropic) kullanıldı.

**Commit kayıtları.** Tahmin kilidi: `{LOCK}`. Ölçütler: `{second}`.

## Ek A. Öznitelik tanımları
""")
A = [('Ortalama', 'Σx / N', 'Genel parlaklık (gri düzey)'), ('Medyan', 'Sıralı orta değer', 'Aykırı piksele dayanıklı parlaklık'), ('Standart sapma', 'ddof = 0', 'Parlaklık yayılımı'), ('Minimum, maksimum', 'min x, max x', 'En koyu ve en parlak piksel'),
     ('Çarpıklık', 'Yansız üçüncü standart moment', 'Dağılımın asimetrisi'), ('Basıklık', 'Yansız, normal dağılımda 0', 'Kuyruk ağırlığı'), ('Entropi', '−Σ p log₂ p, 256 kutu (bit)', 'Gri düzey çeşitliliği'),
     ('Alan', 'Piksel sayısı (px²)', 'Çekirdek büyüklüğü'), ('Çevre', 'regionprops perimeter (px)', 'Sınır uzunluğu'), ('Dairesellik', '4π · alan / çevre²', 'Daireye yakınlık'), ('Dış merkezlik', 'Eşdeğer elipsin dış merkezliği', 'Uzama (0 daire)'),
     ('Doluluk', 'Alan / dışbükey zarf alanı', 'Girinti ve düzensizlik'), ('Büyük, küçük eksen', 'Eşdeğer elips eksenleri (px)', 'Uzunluk ve genişlik'), ('Eksen oranı', 'Büyük / küçük; payda 0 ise NA', 'Uzama'),
     ('Kontrast', 'Σ (i−j)² pᵢⱼ', 'Komşu düzey farkının karesi'), ('Farklılık', 'Σ &#124;i−j&#124; pᵢⱼ', 'Komşu düzey farkı'), ('Homojenlik', 'Σ pᵢⱼ / (1 + (i−j)²)', 'Komşuların benzerliği'), ('ASM', 'Σ pᵢⱼ²', 'Doku tekdüzeliği'),
     ('Enerji', '√ASM', 'Tekdüzelik, karekök ölçekte'), ('Korelasyon', 'Σ (i−μ)(j−μ) pᵢⱼ / σ²; sabitse NA', 'Komşu düzeylerin doğrusal ilişkisi'), ('Ortak entropi', '−Σ pᵢⱼ log₂ pᵢⱼ (bit)', 'Düzey çiftlerinin çeşitliliği'), ('En yüksek olasılık', 'max pᵢⱼ', 'En baskın düzey çifti')]
add(table(['Öznitelik', 'Tanım', 'Görüntüde temsil ettiği'], A, '24 öznitelik. GLCM ölçüleri L = 32, d = 1 px ve dört yönün ortalamasıdır.'))
add('\n## Ek B. Çekirdek özniteliklerinin ayrışması\n')
rows = []
for c in TR:
    r = [TR[c]]
    for m in 'AB':
        q = fsh.loc[(m, c)]; k = 0 if c == 'shape_area' else 2
        r += [f'{f(q.mean0, k)} ± {f(q.sd0, k)}', f'{f(q.mean1, k)} ± {f(q.sd1, k)}', f(q.fisher), sgn(q.cohen_d, 2), int(q.fisher_rank)]
    rows.append(r)
add(table(['Öznitelik', 'A 01', 'A 02', 'A Fisher', 'A d', 'A sıra', 'B 01', 'B 02', 'B Fisher', 'B d', 'B sıra'], rows, f"Geliştirme verisi, ort. ± ss. Geçerli örnek: A {nm('A','train','01')}/{nm('A','train','02')}, B {nm('B','train','01')}/{nm('B','train','02')}."))

md = '\n'.join(T)
Path('rapor.md').write_text(md, encoding='utf-8')
CSS = """@page{size:A4;margin:18mm 17mm 18mm;@bottom-center{content:counter(page);font:9pt 'Segoe UI';color:#666}@bottom-left{content:'Ahmet Akkuş · 254329037';font:8pt 'Segoe UI';color:#666}}
body{font:10.2pt/1.48 'Segoe UI',sans-serif;color:#1c1c1a;margin:0}h1{font-size:23pt;line-height:1.15;margin:.1em 0 .3em}h2{font-size:15pt;margin:1.3em 0 .4em;break-after:avoid}h3{font-size:11.8pt;margin:1.1em 0 .3em;break-after:avoid}
p{margin:.45em 0;orphans:3;widows:3}.title{border-bottom:2px solid #1f5fa8;padding-bottom:6px;margin-bottom:10px}.kicker{color:#1f5fa8;font-weight:600;margin:0}
table{border-collapse:collapse;width:100%;font-size:8.3pt;line-height:1.3;margin:.2em 0 1em;font-variant-numeric:tabular-nums;break-inside:avoid}th{text-align:left;border-bottom:1.2px solid #444;padding:3px 5px;vertical-align:bottom}td{border-bottom:.5px solid #d5d4ce;padding:2.6px 5px}
.cap{font-size:8.8pt;margin:1em 0 .2em;break-after:avoid;color:#333}figure{margin:.9em 0;text-align:center;break-inside:avoid}figcaption{font-size:8.8pt;color:#333;margin-top:3px;text-align:left}code{font:8.6pt Consolas;background:#f3f2ee;padding:0 3px;overflow-wrap:anywhere}a{color:#1f5fa8}"""
html = mistune.create_markdown(escape=False, plugins=['table'])(md)
Path('rapor.html').write_text(f'<!DOCTYPE html><html lang="tr"><meta charset="utf-8"><title>Hücre çekirdeklerinden görüntü sekansını belirleme</title><style>{CSS}</style><body>{html}</body></html>', encoding='utf-8')
edge = next(p for p in (Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'), Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')) if p.exists())
import tempfile
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as prof:
    subprocess.run([str(edge), '--headless=new', '--disable-gpu', f'--user-data-dir={prof}', '--no-pdf-header-footer', f'--print-to-pdf={Path("Rapor.pdf").resolve()}', Path('rapor.html').resolve().as_uri()], check=True, timeout=120, capture_output=True)
print('Rapor.pdf', Path('Rapor.pdf').stat().st_size, 'bayt;', table.n, 'tablo,', figure.n, 'şekil')
