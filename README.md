# Hücre çekirdeklerinden görüntü sekansını belirleme

Fluo-N2DH-GOWT1 eğitim arşivinin `01` ve `02` sekanslarını, klasik segmentasyon (A) ve sıfırdan eğitilmiş U-Net (B) maskelerinden çıkarılan özniteliklerle ayırt etme deneyi. Seed **31063** (29037 + 2026). Sonuçlar yalnızca bu iki sekans için geçerlidir.

## Çalıştırma sırası

Python 3.12 ile proje kökünde:

1. `python -m pip install -r requirements.txt`
2. [Resmî eğitim arşivini](https://data.celltrackingchallenge.net/training-datasets/Fluo-N2DH-GOWT1.zip) `data/Fluo-N2DH-GOWT1.zip` olarak koyun. Yoksa `main.ipynb` indirir. İlk iki bölüm arşivi `data/` altına açar.
3. `UNet_Starter_v2.ipynb` kodunu çalışma dizini `data/` iken, `PILOT=False` ile çalıştırın. Maskeler `data/final/31063/binary/` altına yazılır.
4. CUDA'lı PyTorch ortamında `python unet_sure.py` ile B'nin tahmin süresini ölçün.
5. `main.ipynb` defterini baştan sona çalıştırın.
6. `python rapor.py <depo adresi>` ile `Rapor.pdf` dosyasını üretin (Edge veya Chrome gerekir).

Son işlem taraması `post_experiments.csv` varsa atlanır. Taramayı yinelemek için dosyayı silin.

## Donanım

U-Net: NVIDIA GeForce RTX 5060 Ti, PyTorch 2.16.0+cu132, eğitim 235 s. Diğer bütün adımlar CPU üzerindedir.

## Dosyalar

| Dosya | İçerik |
| --- | --- |
| `segmentasyon.py`, `ozellik.py`, `siniflandirma.py`, `kontrol.py` | Maskeler ve ortak son işlem, 24 öznitelik, seçim ve karar kuralları, kontrol ve bonus hesapları |
| `config.json`, `unet_config.json`, `models.json` | Ayarlar, U-Net kaydı, sınıf merkezleri ve eşikler |
| `split.csv`, `track_overlap.csv` | Bölünme, anotasyon kapsamı, iz kesişimleri |
| `training.csv`, `post_experiments.csv`, `segmentation.csv`, `segmentation_summary.csv` | Eğitim, son işlem seçimi, maske ve sayım ölçütleri |
| `glcm_pilot.csv`, `cells.csv`, `frames.csv`, `selection.csv`, `d12_validation.csv` | Öznitelikler ve seçim |
| `visual_guesses.csv`, `visual_comparison.csv` | Görsel tahmin denemesi |
| `predictions.csv`, `metrics.csv` | D01–D16 tahminleri (ilk commit) ve ölçütleri (ikinci commit) |
| `d06_d07_d15.csv`, `texture_brightness.csv` | Parlaklık etkisi karşılaştırmaları |
| `control_*.csv`, `gt_matches.csv`, `error_*.csv` | Kontrol deneyleri ve hata sayıları |
| `bonus_b1`–`b4_*.csv`, `background_features.csv` | Ana deneylerden ayrı bonuslar |
| `rapor.py`, `rapor.md` | Raporu CSV'lerden üreten betik ve Markdown kaynağı |

Ham görüntüler, maskeler, bunları içeren görseller ve `best_model.pth` depoda bulunmaz.

`rapor.md` içindeki iki mikroskopi şekli (`ozel/`) GitHub kuralı gereği depoda yoktur; defter çalıştırılınca yerelde oluşur ve PDF'e girer.
