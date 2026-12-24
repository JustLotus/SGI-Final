<div class="title"><p class="kicker">Görüntü İşleme · Yüksek Lisans Final Projesi · 2026–2027 Güz</p>

# Hücre çekirdeklerinden görüntü sekansını belirleme

<p>Ahmet Akkuş · Öğrenci no 254329037 · Seed 31063<br>GitHub: Depo henüz yayımlanmadı</p></div>

## Özet

Bu çalışma, Fluo-N2DH-GOWT1 eğitim arşivindeki iki görüntü sekansının (01 ve 02) tek bir çekirdekten ve bir karedeki bütün çekirdeklerden ne ölçüde ayırt edilebildiğini inceler. Klasik segmentasyon (A) ve sıfırdan eğitilmiş U-Net (B) aynı karelerde çalıştırıldı, her ikisinin maskelerinden aynı 24 öznitelik çıkarıldı ve basit karar kurallarıyla 32 deney yapıldı.

**Birincil sonuç.** Parlaklık aralığı her çekirdekte eşitlendiğinde (D15) test dengeli doğruluğu A'da 0,595, B'de 0,608 oldu. Bu değerler şans düzeyinin (0,5) biraz üzerindedir ve ortak aralıkta ölçülen dokuyu kullanan D06'nın 6,2 ve 8,5 yüzde puan altındadır. Çekirdek düzeyindeki ayrımın önemli bir bölümü parlaklık ölçeğinden gelmektedir.

**Diğer bulgular.** U-Net maskeleri test karelerinde daha başarılıydı (ST Dice 0,951 ve 0,897). Kare düzeyinde istatistiksel özetler (D13, D14) iki yöntemde de 34 test karesinin tamamını doğru sınıflandırdı. Ancak yalnızca tüm karenin ortalama yoğunluğu da aynı başarıyı verdi. Bu nedenle kare düzeyindeki yüksek başarı, çekirdek biyolojisinin değil görüntüleme koşullarının da ürünü olabilir. Testteki 55 izin 43'ü geliştirme blokunda da görüldüğünden sonuçlar yeni sekanslara genellenemez.

## 1. Amaç ve veri

Araştırma sorusu iki düzeylidir: Bir çekirdeğin hangi sekanstan geldiği tek başına belirlenebilir mi? Aynı karedeki çekirdekler birlikte değerlendirildiğinde karar nasıl değişir? Sınıf 0 sekans 01'i, sınıf 1 sekans 02'yi gösterir. Bu etiketler yalnızca iki kaydı ayırır; cihaz, hastalık veya hücre tipi anlamına gelmez.

Her sekansta 1024 × 1024 piksel, tek kanallı, 8 bitlik 92 kare vardır. Resmî yarışma test arşivi kullanılmadı. Kareler zaman bloklarına ayrıldı: 000–016 test, 022–037 doğrulama, 043–091 geliştirme. 017–021 ve 038–042 tampon olarak dışarıda bırakıldı.

<p class="cap"><b>Tablo 1.</b> Kare, anotasyon ve özniteliği çıkarılan çekirdek sayıları. Çekirdek sayıları, sınır ve doluluk kuralından geçen nesneleri gösterir.</p>

| Grup | Sekans | Kare | ST/SEG | GT/SEG | Tam kapsamlı GT | GT/TRA | A çekirdek | B çekirdek |
|---|---|---|---|---|---|---|---|---|
| Test | 01 | 17 | 17 | 11 | 0 | 17 | 333 | 341 |
| Test | 02 | 17 | 17 | 1 | 0 | 17 | 343 | 385 |
| Doğrulama | 01 | 16 | 16 | 8 | 2 | 16 | 312 | 322 |
| Doğrulama | 02 | 16 | 16 | 7 | 0 | 16 | 341 | 374 |
| Geliştirme | 01 | 49 | 49 | 4 | 0 | 49 | 962 | 962 |
| Geliştirme | 02 | 49 | 49 | 11 | 0 | 49 | 1148 | 1253 |


**Anotasyon kapsamı.** Bir GT/SEG karesi, karedeki her GT/TRA işaretine en az bir GT/SEG pikseli değiyorsa tam kapsamlı sayıldı. Bu koşulu ana bloklarda yalnızca doğrulamadaki 01 t031 ve t033 karşıladı. Testte 01'in 11 GT karesinde 23 çekirdekten yalnızca 1–3'ü, 02'nin tek GT karesinde 25 çekirdekten 22'si etiketlidir. Eksik etiketler arka plan sayılamayacağından test için tam kare GT metriği verilmedi (NA).

**Bağımsızlık.** TRA kimlikleri sekans içinde karşılaştırıldı. Testteki izlerden geliştirmede de görülenler 01'de 22/23 (%95,7), 02'de 21/32 (%65,6) olarak sayıldı. Doğrulama ile geliştirme arasında bu oran 01'de %100,0, 02'de %89,7'dir. Beş karelik tampon aynı çekirdeğin tekrarını önlememektedir.

**Vizeyle örtüşme.** Vizede A yönteminin ayarı 01'in 15 karesinde seçilmişti. Bunlardan t001, t007 ve t014 bu projenin test blokundadır; 02'den 24–28 doğrulama, 44–48 ve 69–73 geliştirme blokundadır. A'nın 01 test sonuçları bu nedenle tam bağımsız sayılamaz.

**Görsel ön inceleme.** Sayısal sınıflandırma sonuçlarından önce doğrulamadan sekans başına beş kare seçildi, vize kareleri çekiliş dışında tutuldu, adlar gizlendi ve sıra karıştırıldı. Geliştirmeden birer etiketli örneğe bakılarak yapılan on tahminin 10'u doğruydu. Panelde bütün kareler aynı gri ölçekle gösterildi.

## 2. Yöntem

<figure><img src="figures/pipeline.png" style="width:100%"><figcaption><b>Şekil 1.</b> İki işlem hattı. Aynı kareler, aynı son işlem ve aynı öznitelik fonksiyonları kullanılır; her yöntem kendi merkezlerini kendi geliştirme verisinden hesaplar.</figcaption></figure>


### 2.1 Yöntem A: klasik segmentasyon

Vizede seçilen E10 ayarı başlangıç alındı: ham görüntü, 5 × 5 Gauss filtresi, 101 × 101 pencereli yerel Gauss eşiği (C = −3) ve 100 pikselden küçük bölgelerin elenmesi. Eşikleme aynen korundu. Değişiklik yalnızca son işlemdedir ve iki yönteme birlikte uygulandı. Parametreler sekansa göre değiştirilmedi.

### 2.2 Yöntem B: U-Net

Dört seviyeli (16, 32, 64, 128 filtre; darboğaz 256) tek kanallı model rastgele ağırlıklarla başlatıldı. 98 geliştirme karesi 256 × 256 piksellik 1.568 yamaya ayrıldı. Hedef, ST etiketlerinin ikili halidir. Adam (öğrenme oranı 0,001), batch 8 ve BCEWithLogits + Dice kaybı kullanıldı. Yoğunluk ölçeği yalnızca geliştirme karelerinden geldi ([0, 255]). En iyi model 4. epoch'ta seçildi (doğrulama ST Dice 0,940); beş epoch iyileşme olmayınca eğitim 9. epoch'ta durdu. Eğitim NVIDIA GeForce RTX 5060 Ti üzerinde 235 saniye sürdü. Batch boyutu değiştirilmedi.

<figure><img src="figures/unet_training_curves.png" style="width:88%"><figcaption><b>Şekil 2.</b> U-Net kayıp ve Dice eğrileri. Kesikli çizgi seçilen epoch'tur. Doğrulama Dice değeri 5. epoch'ta 0,655'e düşüp toparlanmıştır.</figcaption></figure>


Doğrulama eğrisindeki dalgalanma, seçilen ağırlığın tek bir iyi epoch'a dayandığını gösterir. Ayarlar yönergede sabit olduğundan eğitim yinelenmedi.

### 2.3 Ortak son işlem

92 aday (kapama 0–11 px, açma 0–4 px, alan eşiği 50–500 px, watershed kapalı veya 10–20 px tepe aralığı) yalnızca 32 doğrulama karesinde karşılaştırıldı. Seçim kuralı şudur: ortalama ST Dice'ı en iyinin 0,01 yakınında kalan adaylardan, A ve B'nin ortalama sayım MAE'si en düşük olan seçilir. İlk taramada en iyi değerler aralığın kenarına geldiği için kapama ve alan aralıkları doğrulama sonuçlarına bakılarak iki kez genişletildi. Kural önceden kaydedilmedi, doğrulama taramaları sırasında kesinleşti ve bütün adaylara aynı biçimde uygulandı. Test kareleri bu aşamada kullanılmadı.

<p class="cap"><b>Tablo 2.</b> Eski ve yeni son işlem, aynı 32 doğrulama karesinde (ST Dice ve TRA sayımı).</p>

| Ayar | A Dice | B Dice | A MAE | B MAE |
|---|---|---|---|---|
| Ham maske | 0,737 | 0,940 | 220,75 | 12,12 |
| Vize E10 (yalnızca alan ≥ 100) | 0,720 | 0,940 | 1,84 | 1,34 |
| **Seçilen: kapama 7, delik doldurma, alan ≥ 100** | 0,899 | 0,952 | 1,06 | 1,09 |
| Seçilen + watershed (20 px) | 0,899 | 0,952 | 2,03 | 1,31 |


Watershed sayım hatasını artırdığı için kullanılmadı; çekirdekler 8 komşuluklu bağlı bileşenlerle etiketlendi. Sınıra değen veya doluluğu 0,80'in altında olan nesneler sayımda bırakıldı, öznitelik analizinden çıkarıldı. Bu kuralın 02 geliştirme karelerinde elediği nesne oranı A'da %17,6 (246/1394), B'de %3,8 (49/1302) oldu. A'nın çekirdek düzeyi sonuçları bu nedenle daha seçilmiş bir örneklemi temsil eder.

### 2.4 Öznitelikler

Her çekirdekten sekiz yoğunluk, sekiz şekil ve sekiz GLCM ölçüsü çıkarıldı (Ek A). Yoğunluk ve doku ham piksellerden, yalnızca maske içinden hesaplandı. Histogram ve GLCM aralığı geliştirme karelerinin ortak [0, 255] aralığıdır. GLCM'de iki ucu da çekirdek içinde olan piksel çiftleri kullanıldı, matris simetrik yapılıp normalize edildi ve dört yönün geçerli değerlerine eşit ağırlık verildi. Kare düzeyinde her ölçünün ortalaması, popülasyon standart sapması ve medyanı alındı (72 değer).

<p class="cap"><b>Tablo 3.</b> GLCM ön deneyi, geliştirmeden sekans başına dört kare.</p>

| Yöntem | L | d | Nesne | Kullanılabilir | Kontrast 01 / 02 | Homojenlik 01 / 02 | Fisher (kontrast / homojenlik) |
|---|---|---|---|---|---|---|---|
| A | 16 | 1 | 170 | 170 | 1,53 / 0,51 | 0,65 / 0,81 | 0,73 / 0,97 |
| A | 16 | 2 | 170 | 170 | 1,88 / 0,58 | 0,62 / 0,79 | 0,56 / 0,92 |
| A | 32 | 1 | 170 | 170 | 5,75 / 1,83 | 0,45 / 0,61 | 0,73 / 1,02 |
| A | 32 | 2 | 170 | 170 | 7,14 / 2,15 | 0,43 / 0,59 | 0,55 / 0,96 |
| B | 16 | 1 | 180 | 179 | 1,53 / 0,43 | 0,65 / 0,83 | 0,79 / 1,16 |
| B | 16 | 2 | 180 | 179 | 1,93 / 0,49 | 0,62 / 0,82 | 0,59 / 1,12 |
| B | 32 | 1 | 180 | 180 | 5,75 / 1,60 | 0,45 / 0,65 | 0,77 / 1,15 |
| B | 32 | 2 | 180 | 180 | 7,35 / 1,85 | 0,43 / 0,64 | 0,58 / 1,12 |


Bir piksel uzaklık, iki sekansı iki piksele göre daha iyi ayırdı. L = 32'de bütün nesneler kullanılabildi; L = 16'da B'de bir nesne tek gri düzeye düştü ve korelasyonu tanımsız kaldı. İki yöntem için ortak öneri L = 32 ve d = 1'dir; bu, yönergedeki ana ayarla aynıdır.

### 2.5 Seçim ve karar kuralları

Sonsuz değerler eksik sayıldı, eksikler geliştirme medyanıyla dolduruldu. Özellikler Fisher puanına göre sıralandı; seçilmiş bir özellikle mutlak Spearman korelasyonu 0,90 veya üzeri olanlar sona ertelendi. Ölçekleme geliştirme ortalaması ve ddof = 0 sapmasıyla yapıldı. D01–D10 ve D13–D15 en yakın sınıf merkezini, D11 tek eşiği, D12 ve D16 çoğunluk oyunu kullanır. Çekirdek düzeyinde eksik değer veya sabit çekirdek çıkmadı; D15 için doldurulan nesne sayısı 0'dır. Kare düzeyinde `int_min__median` sütunu geliştirmede sabit olduğundan elendi ve D13'ün fiilî boyutu 71 oldu.

D12 için D08–D10 doğrulamada karşılaştırıldı. Üç aday da iki yöntemde 1,000 kare dengeli doğruluğu verdi. Eşitlikte daha az özellik kuralıyla D10 (üç özellik) seçildi.

**Kilit.** Yapılandırma ve test tahminleri, test sınıflandırma ölçütleri hesaplanmadan önce ayrı bir commit'e kaydedildi (`34957256a8f9`). Segmentasyonun test Dice ve sayım değerleri bu commit'ten önce, son işlem ayarı kilitlendikten sonra hesaplanmıştı.

## 3. Bulgular

### 3.1 Segmentasyon ve sayım

<p class="cap"><b>Tablo 4.</b> Test sonuçları, son işlemden sonra. Piksel ölçütleri ST, sayım GT/TRA referansına göredir. n iki ölçüt için de aynıdır.</p>

| Yöntem | Sekans | n | Dice | IoU | Kesinlik | Duyarlılık | MAE | RMSE | Yanlılık | Tam eşl. | ms/kare |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 01 | 17 | 0,896 | 0,812 | 0,989 | 0,820 | 1,71 | 1,99 | +1,59 | 0,12 | 139 |
| B | 01 | 17 | 0,957 | 0,917 | 0,977 | 0,938 | 1,00 | 1,21 | −0,06 | 0,24 | 126 |
| A | 02 | 17 | 0,898 | 0,815 | 0,985 | 0,825 | 1,65 | 1,97 | +0,82 | 0,06 | 124 |
| B | 02 | 17 | 0,945 | 0,896 | 0,966 | 0,926 | 1,18 | 1,50 | +0,94 | 0,29 | 106 |
| A | toplam | 34 | 0,897 | 0,813 | 0,987 | 0,822 | 1,68 | 1,98 | +1,21 | 0,09 | 132 |
| B | toplam | 34 | 0,951 | 0,907 | 0,971 | 0,932 | 1,09 | 1,36 | +0,44 | 0,26 | 116 |


B test maskelerinde A'dan 0,054 Dice daha iyidir. Farkın kaynağı duyarlılıktır (0,932 ve 0,822); iki yöntemin kesinliği yakındır. Doğrulamada Dice sıralaması aynıdır (A 0,899, B 0,952), sayım MAE'si ise neredeyse eşittir (A 1,06, B 1,09). Sayım üstünlüğü bu yüzden yalnızca test blokunda gözlenmiştir. Son işlem öncesi ve sonrası test Dice değerleri A'da 0,738 ve 0,897, B'de 0,940 ve 0,951 oldu.

GT ile piksel ölçümü yalnızca iki tam kapsamlı doğrulama karesinde (01 t031, t033) yapılabildi: A Dice 0,905, B Dice 0,940 (n = 2). Süreye ön işleme, tahmin ve son işlem dahildir, kare okuma dahil değildir. B'nin tahmini GPU'da, diğer adımlar tek CPU işleminde ölçüldüğünden süreler aynı donanımı karşılaştırmaz.

<figure><img src="ozel/maske_ornekleri.png" style="width:100%"><figcaption><b>Şekil 3.</b> Doğrulamadan birer kare: ham görüntü, ST referansı ve iki yöntemin son işlem öncesi ve sonrası maskeleri. Silik çekirdekler A maskesinde parçalı kalır.</figcaption></figure>

<figure><img src="figures/counts_by_frame.png" style="width:86%"><figcaption><b>Şekil 4.</b> Kareye göre referans ve tahminî çekirdek sayıları. Gri alanlar veri gruplarıdır.</figcaption></figure>


### 3.2 Öznitelik dağılımları ve seçim

<p class="cap"><b>Tablo 5.</b> Geliştirmede ayrışma örnekleri. 24 özelliğin tamamı Ek B ve selection.csv dosyasındadır. Alan px² birimindedir.</p>

| Yöntem | Öznitelik | 01 ort. ± ss | 02 ort. ± ss | Fisher | Cohen d | Fisher sırası | Seçim sırası |
|---|---|---|---|---|---|---|---|
| A | Homojenlik | 0,46 ± 0,12 | 0,62 ± 0,09 | 1,105 | +1,50 | 1 | 1 |
| B | Homojenlik | 0,46 ± 0,13 | 0,66 ± 0,13 | 1,159 | +1,52 | 1 | 1 |
| A | Kontrast | 5,48 ± 4,10 | 1,72 ± 1,07 | 0,784 | −1,30 | 4 | seçilmedi |
| B | Kontrast | 5,43 ± 4,24 | 1,50 ± 1,10 | 0,803 | −1,35 | 4 | seçilmedi |
| A | Ortalama | 39,92 ± 26,55 | 16,55 ± 8,82 | 0,698 | −1,23 | 7 | seçilmedi |
| B | Ortalama | 38,62 ± 26,02 | 14,68 ± 8,96 | 0,757 | −1,30 | 6 | seçilmedi |
| A | Çarpıklık | 0,35 ± 0,34 | 0,59 ± 0,22 | 0,366 | +0,87 | 13 | 2 |
| B | Çarpıklık | 0,35 ± 0,36 | 0,64 ± 0,25 | 0,457 | +0,98 | 12 | 2 |
| A | Alan | 3071 ± 826 | 2858 ± 1354 | 0,018 | −0,19 | 21 | seçilmedi |
| B | Alan | 3245 ± 852 | 3139 ± 1475 | 0,004 | −0,09 | 23 | seçilmedi |
| A | Dairesellik | 0,85 ± 0,07 | 0,81 ± 0,09 | 0,157 | −0,55 | 15 | 4 |
| B | Dairesellik | 0,87 ± 0,05 | 0,86 ± 0,09 | 0,027 | −0,23 | 20 | 9 |

<figure><img src="figures/class_distributions.png" style="width:96%"><figcaption><b>Şekil 5.</b> Geliştirmede bir yoğunluk, bir şekil ve bir doku özelliğinin sınıf dağılımları.</figcaption></figure>


Ortalama yoğunluk ve kontrastta 01'in dağılımı daha geniştir ve yüksek değerlere uzanır; düşük değerlerde iki sınıf örtüşür. Alan dağılımları neredeyse üst üstedir, 02'de hem çok küçük hem çok büyük nesneler vardır. En yüksek şekil Fisher puanı A'da 0,16, B'de 0,06 iken homojenlik 1,11 ve 1,16 alır. Ardışık karelerdeki çekirdekler bağımsız olmadığından bu istatistikler betimseldir.

<figure><img src="figures/feature_scatter.png" style="width:86%"><figcaption><b>Şekil 6.</b> Tek başına zayıf iki özelliğin birlikte ayrımı. Başlıklar geliştirme içindeki (eğitim) dengeli doğruluktur, bağımsız başarı değildir.</figcaption></figure>

<figure><img src="figures/correlation_heatmap.png" style="width:100%"><figcaption><b>Şekil 7.</b> Geliştirmede Spearman korelasyonları. Yoğunluk ve ortak aralıklı doku ölçüleri aynı bilgiyi büyük ölçüde paylaşır.</figcaption></figure>

<figure><img src="figures/top10_ranking.png" style="width:84%"><figcaption><b>Şekil 8.</b> Seçilen ilk 10 özelliğin A ve B sıralaması.</figcaption></figure>


İki yöntemin ilk üç özelliği aynıdır: homojenlik, çarpıklık, korelasyon. İlk 10'da 9 özellik ortaktır; A büyük eksen, B doluluk özelliğini ayrıca seçti. Korelasyon elemesi, homojenlikle yüksek ilişkili olan ortalama, medyan, kontrast ve ortak entropiyi sona erteledi. İlk 10'a ulaşmak için ertelenen özellik geri eklenmedi. Kare düzeyinde D14, A için homojenlik (ort.), entropi (std), çarpıklık (medyan); B için homojenlik (ort.), medyan (std), çarpıklık (ort.) ile başlar.

### 3.3 32 ana deney

<p class="cap"><b>Tablo 6.</b> Dengeli doğruluk (BA) ve F1, doğrulama (val) ve test. Testte çekirdek sayısı n₀/n₁: A 333/343, B 341/385; kare sayısı 17/17. Karar kapsamı bütün deneylerde 1,000'dır.</p>

| Deney | Birim | Boyut | A BA val | A BA test | A F1 val | A F1 test | B BA val | B BA test | B F1 val | B F1 test |
|---|---|---|---|---|---|---|---|---|---|---|
| D01 | Çekirdek | 8 | 0,669 | 0,600 | 0,723 | 0,662 | 0,664 | 0,599 | 0,718 | 0,672 |
| D02 | Çekirdek | 8 | 0,503 | 0,515 | 0,468 | 0,456 | 0,454 | 0,513 | 0,423 | 0,499 |
| D03 | Çekirdek | 8 | 0,705 | 0,665 | 0,719 | 0,679 | 0,690 | 0,661 | 0,698 | 0,668 |
| D04 | Çekirdek | 16 | 0,663 | 0,636 | 0,708 | 0,677 | 0,675 | 0,638 | 0,729 | 0,698 |
| D05 | Çekirdek | 16 | 0,676 | 0,629 | 0,703 | 0,659 | 0,692 | 0,653 | 0,724 | 0,681 |
| D06 | Çekirdek | 16 | 0,675 | 0,657 | 0,676 | 0,664 | 0,675 | 0,693 | 0,679 | 0,702 |
| D07 | Çekirdek | 24 | 0,665 | 0,635 | 0,692 | 0,662 | 0,671 | 0,651 | 0,700 | 0,685 |
| D08 | Çekirdek | 10 | 0,644 | 0,649 | 0,663 | 0,662 | 0,672 | 0,676 | 0,691 | 0,700 |
| D09 | Çekirdek | 5 | 0,637 | 0,618 | 0,648 | 0,632 | 0,668 | 0,658 | 0,686 | 0,680 |
| D10 | Çekirdek | 3 | 0,639 | 0,597 | 0,649 | 0,611 | 0,662 | 0,639 | 0,679 | 0,655 |
| D11 | Çekirdek | 1 | 0,743 | 0,707 | 0,751 | 0,709 | 0,730 | 0,723 | 0,750 | 0,736 |
| D12 | Kare | D10 | 1,000 | 0,971 | 1,000 | 0,971 | 1,000 | 1,000 | 1,000 | 1,000 |
| D13 | Kare | 71 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 |
| D14 | Kare | 10 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 |
| **D15** | Çekirdek | 16 | 0,593 | 0,595 | 0,571 | 0,548 | 0,635 | 0,608 | 0,617 | 0,574 |
| **D16** | Kare | D15 | 0,812 | 0,706 | 0,769 | 0,583 | 1,000 | 0,882 | 1,000 | 0,867 |

<figure><img src="figures/experiment_overview.png" style="width:96%"><figcaption><b>Şekil 9.</b> Bütün deneylerin dengeli doğruluğu. İçi boş işaret doğrulama, dolu işaret testtir.</figcaption></figure>

<figure><img src="figures/confusion_matrices.png" style="width:100%"><figcaption><b>Şekil 10.</b> Test karışıklık matrisleri. Satır gerçek, sütun tahmin edilen sekanstır. "Karar yok" kaydı oluşmadı.</figcaption></figure>


Çekirdek düzeyinde en iyi sonuç tek özellikli D11'den geldi (A 0,707, B 0,723). Şekil tek başına (D02) şans düzeyindedir. Kare düzeyinde D13 ve D14 bütün test karelerini doğru sınıflandırdı. D12, A'da tek karede yanıldı (01 t008, oylar 9–11). 34 karede bir kare, dengeli doğrulukta yaklaşık 2,9 puan değiştirir; ardışık kareler de bağımsız olmadığından küçük farklar kesin üstünlük sayılmamalıdır.

### 3.4 D15: parlaklık etkisini azaltma

<p class="cap"><b>Tablo 7.</b> Aynı çekirdek kimlikleri ve aynı şekil özellikleriyle parlaklık karşılaştırması. yp: dengeli doğrulukta yüzde puan.</p>

| Yöntem | Grup | D06 BA / F1 | D07 BA / F1 | D15 BA / F1 | D15 − D06 (yp) | D07 − D06 (yp) |
|---|---|---|---|---|---|---|
| A | Doğrulama | 0,675 / 0,676 | 0,665 / 0,692 | 0,593 / 0,571 | −8,2 | −0,9 |
| A | Test | 0,657 / 0,664 | 0,635 / 0,662 | 0,595 / 0,548 | −6,2 | −2,2 |
| B | Doğrulama | 0,675 / 0,679 | 0,671 / 0,700 | 0,635 / 0,617 | −3,9 | −0,4 |
| B | Test | 0,693 / 0,702 | 0,651 / 0,685 | 0,608 / 0,574 | −8,5 | −4,3 |


**Normalizasyonun etkisi.** Çekirdek içi normalizasyon dengeli doğruluğu her yöntem ve grupta düşürdü. Testte kayıp A'da 6,2, B'de 8,5 yüzde puandır. Ortak aralıkta kontrast ve homojenlik, parlak bir çekirdeğin daha çok gri düzeye yayılmasını da ölçer. D06 ile D15 arasındaki fark, bu parlaklık bileşeninin katkısını gösterir.

**Birinci derece özelliklerin katkısı.** D07 − D06 farkı testte −2,2 (A) ve −4,3 (B) puandır; yoğunluk eklemek kazanç sağlamadı. Ortak aralıklı doku zaten parlaklığı taşıdığından sekiz yoğunluk ölçüsü yeni bilgi yerine tekrar ekler ve en yakın merkez kuralında bu tekrarın ağırlığı artar.

**Kalan bilgi.** D15 yine de D02'nin (yalnızca şekil, A 0,515, B 0,513) üzerindedir. Bu artık başarı tümüyle parlaklıktan bağımsız sayılamaz: normalize ortak entropi ile ham ortalama yoğunluk arasındaki Spearman korelasyonu geliştirmede A'da 0,94, B'de 0,96'dır. Silik bir çekirdeğin 8 bitlik değerleri az sayıda düzeye düşer; min–maks esnetmesi bu kaba kuantalamayı ve gürültüyü büyütür ama kaybolan düzeyleri geri getirmez. Minimum ve maksimum tek piksele bağlı olduğundan aykırı parlak noktalar ölçeği değiştirir. Maske arka plana taşarsa minimum da düşer. Normalizasyon doğrusal ölçeği giderir; sinyal/gürültü oranını, kuantalama izini ve sınır etkisini koruyabilir.

### 3.5 D16: çekirdek oylarıyla kare kararı

<p class="cap"><b>Tablo 8.</b> Aynı karelerde D12 ve D16.</p>

| Yöntem | Grup | D12 BA / F1 | D16 BA / F1 | D16 doğru 01 | D16 doğru 02 | Eşit oylu kare |
|---|---|---|---|---|---|---|
| A | Doğrulama | 1,000 / 1,000 | 0,812 / 0,769 | 16/16 | 10/16 | 2 |
| A | Test | 0,971 / 0,971 | 0,706 / 0,583 | 17/17 | 7/17 | 2 |
| B | Doğrulama | 1,000 / 1,000 | 1,000 / 1,000 | 16/16 | 16/16 | 1 |
| B | Test | 1,000 / 1,000 | 0,882 / 0,867 | 17/17 | 13/17 | 7 |


Oylama D15'in çekirdek başarısını kare düzeyinde yükseltti, çünkü tek tek zayıf ama aynı yöne eğilimli kararlar birleşti. İki yöntemde de 01 karelerinin tamamı doğruyken hatalar 02'de toplandı. D16'nın D12'nin gerisinde kalması yalnızca oylamadan değil, özniteliklerin de değişmesinden kaynaklanır. D15 ile D16'nın örnek birimleri farklı olduğundan değerleri doğrudan çıkarılmamalıdır.

**Bir karenin oyları.** 02 t010'da A-D15 çekirdekleri 11'e 9 oyla 01'i seçti ve kare yanlış sınıflandı. Aynı karede ortalama uzaklıklar d₀ = 4,04, d₁ = 3,99 olup 02'ye daha yakındır, fakat uzaklık yalnızca eşitlikte kullanılır. B-D15 aynı karede 11–11 eşit kaldı ve küçük d₁ (3,54; d₀ = 3,64) sayesinde doğru karar verdi. A-D12 ise 8–12 oyla doğruydu.

## 4. Kontrol deneyleri ve hata analizi

### 4.1 Görsel tahmin

On doğrulama karesinde görsel tahmin, A-D12 ve B-D12 sırasıyla 10/10, 10/10 ve 10/10 doğruydu. Hiçbirinde hata olmadığından hataların örtüşüp örtüşmediği bu örneklemde sınanamaz. Bu küçük deneme kişisel gözlemdir. İnsan gözlemci çekirdeklerin dizilimini de görür; bu bilgi model girdilerinde yoktur.

### 4.2 Ön işlemenin D07'ye etkisi

<p class="cap"><b>Tablo 9.</b> D07 dengeli doğruluğu. Maskeler sabittir; özellikler, ölçek ve merkezler her sürümde yeniden hesaplandı. CLAHE: clipLimit = 2,0, tileGridSize = (8, 8).</p>

| Yöntem | Grup | Ham | Kare min–maks | CLAHE | Min–maks − ham (yp) | CLAHE − ham (yp) |
|---|---|---|---|---|---|---|
| A | Doğrulama | 0,665 | 0,597 | 0,589 | −6,8 | −7,6 |
| A | Test | 0,635 | 0,590 | 0,592 | −4,5 | −4,3 |
| B | Doğrulama | 0,671 | 0,590 | 0,597 | −8,1 | −7,4 |
| B | Test | 0,651 | 0,567 | 0,573 | −8,4 | −7,7 |


Kare bazlı normalizasyon başarıyı düşürdü. Her karenin en parlak pikseli 1'e taşındığında sekanslar arasındaki mutlak parlaklık farkının bir bölümü silinir. CLAHE bu kaybı geri getirmedi. Sabit kare yoktu. Sonuç, ham D07'nin başarısının kısmen mutlak yoğunluk ölçeğine dayandığını destekler.

### 4.3 Sınır hatası

GT bulunan karelerde nesneler IoU ≥ 0,50 koşuluyla bire bir eşleştirildi. İki yöntemin de eşleştiği 139 çekirdek vardır.

<p class="cap"><b>Tablo 10.</b> Ortak eşleşen çekirdeklerde GT'ye göre mutlak fark.</p>

| Ölçü | GT ort. | A ort. fark | B ort. fark | A medyan | B medyan | B'nin daha yakın olduğu (%) |
|---|---|---|---|---|---|---|
| Alan | 3721 | 237,9 | 182,4 | 189,0 | 66,0 | 81 |
| Çevre | 233,77 | 10,0 | 12,3 | 3,9 | 3,3 | 60 |
| Dairesellik | 0,84 | 0,062 | 0,038 | 0,050 | 0,024 | 72 |
| Ortalama | 22,96 | 0,793 | 0,436 | 0,500 | 0,177 | 88 |
| Kontrast | 2,73 | 0,064 | 0,044 | 0,038 | 0,017 | 81 |
| Entropi | 3,77 | 0,036 | 0,020 | 0,023 | 0,012 | 76 |


B altı ölçünün beşinde ortalama olarak GT'ye daha yakındır. Çevrede B'nin ortalama farkı daha büyük, medyan farkı daha küçüktür; birkaç birleşik veya çıkıntılı nesne ortalamayı yükseltir. En duyarlı ölçüler alan ve dairesellik, en az etkilenen entropidir. Bu karşılaştırma iki yöntemin de bulduğu çekirdeklerle sınırlıdır ve çoğunluğu (99/139) 02'dendir.

**Kısmi GT'nin gösterdiği.** 01'in kısmi etiketli karelerindeki 39 GT çekirdeğinden A 3, B 6 tanesiyle eşleşti. Bunların çoğu ortalama yoğunluğu 5 dolayında olan ve birbirine değen aynı iki çekirdektir. A bunları parçalar. B alanlarını bulur fakat tek nesnede birleştirir. Tam kare Dice bu hatayı küçük gösterir.

### 4.4 Hata galerisi

<figure><img src="ozel/hata_galerisi.png" style="width:100%"><figcaption><b>Şekil 11.</b> Gözlenen hata türleri. B için parçalanma gözlenmedi. A için birleşme testte gözlenmedi, örnek doğrulamadandır. A için fazladan nesne (01 t010) görüntünün köşesinde kaldığından kırpıntının sol üstünde görünür.</figcaption></figure>

<p class="cap"><b>Tablo 11.</b> Hata sayıları. Birleşmiş: en az iki TRA işaretinin yarısından fazlasını kapsayan nesne. Parçalanmış: bir ST çekirdeğinin en az %10'unu kapsayan birden çok nesne. Fazladan: TRA ve ST ile örtüşmeyen nesne. Kaçırılmış: hiçbir nesneyle örtüşmeyen TRA işareti.</p>

| Yöntem | Grup | Birleşmiş | Parçalanmış | Fazladan | Kaçırılmış |
|---|---|---|---|---|---|
| A | Doğrulama | 8 | 8 | 34 | 59 |
| A | Test | 0 | 14 | 56 | 51 |
| B | Doğrulama | 24 | 0 | 43 | 41 |
| B | Test | 26 | 0 | 73 | 32 |


Birleşme, değen silik çekirdekler arasındaki boşluğun kapama veya U-Net tarafından doldurulmasından; parçalanma, silik çekirdekte yalnızca parlak beneklerin yerel eşiği geçmesinden kaynaklanabilir. Testteki fazladan nesnelerin çoğu (A'da 41/56, B'de 48/73) görüntü kenarına değer; bunlar kenarda kesilmiş ve referansta işaretlenmemiş çekirdekler olabilir. Kalanlar arasında küçük parlak kalıntılar vardır. Kaçırılanlar arka plana yakın yoğunluktadır. Galerideki iki yanlış sınıf örneği, uzaklık farkı en büyük D15 hatalarıdır; ikisi de oval ve silik 01 çekirdekleridir ve gözle ayırt edici bir şekil taşımaz.

## 5. Bonus deneyleri

Bu bölüm 32 ana deneyin dışındadır.

**B1, referans maskeler.** GT maskeleriyle D07, testte 18 ve 22 çekirdekte 0,881 dengeli doğruluk ve 0,878 F1 verdi. Merkezin 01 tarafı yalnızca 8 geliştirme çekirdeğine dayanır ve bunlar yukarıda açıklanan silik çekirdeklerdir; 02 testi de tek karedir. A ve B, geliştirmedeki 01 GT çekirdeklerinin hiçbirinde kullanılabilir eşleşme vermediği için merkezleri hesaplanamadı ve sonuçları NA'dır. GT ile A/B farkı bu nedenle yorumlanamaz. ST, GT yerine kullanılmadı.

<p class="cap"><b>Tablo 12.</b> B1, açıklamalı çekirdeklerde D07.</p>

| Maske | Geliştirme çekirdek 01/02 | Test çekirdek 01/02 | Test kare 01/02 | BA | F1 |
|---|---|---|---|---|---|
| A | 0/75 | 1/20 | 1/1 | NA | NA |
| B | 0/79 | 2/21 | 2/1 | NA | NA |
| GT | 8/91 | 18/22 | 10/1 | 0,881 | 0,878 |


**B2, aynı çekirdekler.** Kayıtlı A-D07 ve B-D07 test tahminleri 21 ortak GT çekirdeğinde (1 adet 01, 20 adet 02) karşılaştırıldı. İkisinin de doğru bildiği 15, yalnız A 0, yalnız B 0, ikisinin de yanıldığı 6. Ortak kümede iki yöntemin dengeli doğruluğu 0,850, F1 değeri 0,824'tür; bütün nesnelerde dengeli doğruluk A 0,635, B 0,651, F1 0,662 ve 0,685'dir. 01 tek çekirdekle temsil edildiğinden ortak kümedeki yüksek dengeli doğruluk bir üstünlük kanıtı değildir. Aynı nesnede kararların tümüyle aynı olması, D07'deki küçük A–B farkının nesne kümelerinden geldiğiyle uyumludur.

**B3, arka plan.**

<p class="cap"><b>Tablo 13.</b> B3, kare düzeyi (32 doğrulama, 34 test karesi). Arka planın medyan ve minimumu geliştirmede sabit olduğundan altı özellik kullanıldı.</p>

| Girdi | Boyut | Doğrulama BA | Test BA | Test F1 |
|---|---|---|---|---|
| Tüm kare ortalaması | 1 | 1,000 | 1,000 | 1,000 |
| Arka plan, 8 yoğunluk | 6 | 1,000 | 0,882 | 0,867 |
| Çekirdek ortalamaları, A | 1 | 1,000 | 1,000 | 1,000 |
| Çekirdek ortalamaları, B | 1 | 1,000 | 1,000 | 1,000 |
| A-D13 | 71 | 1,000 | 1,000 | 1,000 |
| B-D13 | 71 | 1,000 | 1,000 | 1,000 |


Çekirdek içermeyen arka plan bile testte 0,882 dengeli doğruluk verdi. Olası nedenler dedektör kazancı ve lazer gücü farkı, odak dışı ışık, algılanmamış silik çekirdekler ve 3 piksellik genişletmenin dışında kalan çekirdek halesidir. Bu veriyle nedenler birbirinden ayrılamaz. Tek bir tüm kare ortalaması D13'le aynı başarıyı verdiğinden, kare düzeyindeki kusursuz sonuç zengin öznitelik setinin gerekli olduğunu göstermez.

**B4, tekrarlayan izler.** Testteki benzersiz izlerden geliştirmede de görülenlerin oranı %78,2 (43/55) oldu.

<p class="cap"><b>Tablo 14.</b> B4, sabit D07 tahminleri. Eşleşmeyen TRA işareti: A 51/791, B 58/791.</p>

| Yöntem | Alt küme | Çekirdek 01/02 | İz 01/02 | BA | F1 |
|---|---|---|---|---|---|
| A | bütün eşleşenler | 332/330 | 21/27 | 0,630 | 0,650 |
| A | ortak izler çıkarılmış | 8/24 | 1/9 | 1,000 | 1,000 |
| B | bütün eşleşenler | 341/362 | 23/30 | 0,641 | 0,666 |
| B | ortak izler çıkarılmış | 11/38 | 1/10 | 0,909 | 0,974 |


Ortak izler çıkarılınca başarı düşmedi, yükseldi. Bu, sızıntı olmadığının kanıtı değildir: kalan kümede 01 tek bir izden gelir ve örnek sayısı çok küçüktür.

## 6. Tartışma

**1. Dice ve sayımda hangi yöntem daha başarılı? Daha iyi maske daha iyi sekans tahmini sağladı mı?** Testte B daha başarılıdır: Dice 0,951 ve 0,897, sayım MAE 1,09 ve 1,68. Sınıflandırmada aynı yönde fakat küçük farklar vardır: D07'de +1,6, D15'te +1,3 yüzde puan. D13 ve D14'te fark yoktur. 01 t008 karesinde A'nın Dice değeri 0,893, sayım hatası +3; B'nin 0,955 ve +1'dir. Bu karede A-D12 9–11 oyla yanıldı, B-D12 11–10 oyla doğru bildi. Yine de A'nın aynı düzeyde Dice değerine sahip diğer kareleri doğru sınıflandığından bu örnek nedensellik göstermez.

**2. Hangi grup en ayırt ediciydi? Boyut neyi değiştirdi?** Tek gruplar içinde doku öndedir (D03: A 0,665, B 0,661), ardından yoğunluk (D01: 0,600 ve 0,599) gelir, şekil ayırt edici değildir. Tek eşik (D11: 0,707 ve 0,723), üç özellikten (D10: 0,597 ve 0,639) ve 24 özellikten (D07: 0,635 ve 0,651) daha iyidir. En yakın merkez kuralı bütün standartlaştırılmış özelliklere eşit ağırlık verdiği için zayıf özellikler güçlü olanı seyreltir. A ve B ilk üçte aynı, ilk 10'da 9 ortak özelliği seçti.

**3. Çekirdek ve kare kararları nasıl farklılaştı?** D10'da 0,597 ve 0,639 olan çekirdek başarısı, aynı tahminler oylanınca D12'de 0,971 ve 1,000 oldu. Bir karede iki sekansa benzeyen çekirdekler birlikte bulunur; oylama çoğunluğun eğilimini ortaya çıkarır. İstatistiksel özetler (D13, D14: 1,000) A'da oylamadan bir kare daha iyi, B'de eşittir. Bu fark tek kareye dayanır.

**4. Ön işleme ve sınır neyi değiştirdi?** Kare min–maks normalizasyonu D07'yi testte A'da 4,5, B'de 8,4 yüzde puan düşürdü. Sınır farkı en çok alanı ve daireselliği, en az entropiyi etkiledi. D15'teki düşüş ve B3'teki arka plan başarısı aynı yöne işaret eder: sekans kimliği büyük ölçüde görüntü parlaklığıyla ilişkilidir. Sekans tek bir çekim olduğundan görüntüleme ayarı, zamanla değişen sinyal ve hücre popülasyonu birbirine karışıktır; bu veriyle ayrılamaz. Kare ortalaması testte ve geliştirmede aynı değildir; zaman içindeki bu kayma doğrulamadan teste görülen küçük düşüşlere katkıda bulunmuş olabilir.

**5. Görsel tahmin algoritmayla örtüştü mü? Yeni veri nasıl toplanmalı?** Karar düzeyinde tam örtüşme vardır, hata olmadığından hata örtüşmesi değerlendirilemez. Genelleme için çok sayıda bağımsız sekans gerekir: farklı günlerde, farklı kaplarda, aynı ve bilinçli değiştirilmiş kazanç ve lazer ayarlarıyla kaydedilmiş, mümkünse yoğunluk kalibrasyonu içeren kayıtlar. Bölünme kare yerine sekans ve deney günü düzeyinde yapılmalı, izler gruplar arasında paylaşılmamalıdır. Hedef sınıf, görüntüleme ayarıyla dengelenmelidir. İki sekansın kimliğini değil, tekrarlanabilir bir biyolojik veya teknik koşulu hedeflemek gerekir.

### Sınırlılıklar

- Her sınıf tek bir sekanstır. Örnek sayısı çekirdek veya kare değil, bağımsız kayıt açısından sınıf başına birdir.
- Test ve geliştirme aynı çekirdeklerin farklı zamanlarını içerir.
- U-Net ST ile eğitildi ve son işlem ST ile seçildi. ST tabanlı Dice, B'nin lehine bir yakınlık içerebilir.
- Doluluk kuralı A'da daha çok nesne eledi. Çekirdek düzeyindeki A–B farkları aynı nesne kümesine dayanmaz.
- A'nın eşikleme ayarı vizede, bu projenin üç test karesini de içeren karelerde seçilmişti.

## 7. Sonuç

Çekirdek başına karar iki sekansı şans düzeyinin üzerinde fakat sınırlı ayırır. Çekirdekler kare düzeyinde birleştirildiğinde ayrım çok güçlenir. Daha iyi segmentasyon (B) ölçüleri GT'ye yaklaştırmış, sınıflandırmaya katkısı küçük kalmıştır. Birincil deney D15, parlaklık aralığı eşitlendiğinde başarının 0,595 ve 0,608'e indiğini, kalan bilginin de parlaklıktan tümüyle arınmadığını gösterir. Bulgular bu iki kaydın birbirinden nasıl ayrıldığını açıklar, yeni kayıtlar için bir sınıflandırıcı önermez.

## Kaynaklar ve kullanılan kodlar

1. Cell Tracking Challenge, [2B veri setleri](https://celltrackingchallenge.net/2d-datasets/), Fluo-N2DH-GOWT1 eğitim arşivi.
2. Ronneberger O., Fischer P., Brox T. (2015). [U-Net: Convolutional Networks for Biomedical Image Segmentation](https://arxiv.org/abs/1505.04597).
3. Haralick R. M., Shanmugam K., Dinstein I. (1973). [Textural Features for Image Classification](https://doi.org/10.1109/TSMC.1973.4309314). IEEE Transactions on Systems, Man, and Cybernetics.
4. `UNet_Starter_v2.ipynb`, ders tarafından sağlanan başlangıç defteri. Yalnızca `SON_BES` ve `PILOT` değiştirildi.
5. NumPy, SciPy, pandas, scikit-image, OpenCV, Matplotlib ve PyTorch. Sürümler `requirements.txt` dosyasındadır.
6. Vize projesinin `analysis_pipeline.py` dosyası, A yönteminin kaynağı.
7. Kodun ve rapor taslağının hazırlanmasında Claude (Anthropic) kullanıldı.

**Commit kayıtları.** Tahmin kilidi: `34957256a8f9a60c318966d0d18269406277bfe0`. Ölçütler: `bu dosyayı içeren commit`.

## Ek A. Öznitelik tanımları

<p class="cap"><b>Tablo 15.</b> 24 öznitelik. GLCM ölçüleri L = 32, d = 1 px ve dört yönün ortalamasıdır.</p>

| Öznitelik | Tanım | Görüntüde temsil ettiği |
|---|---|---|
| Ortalama | Σx / N | Genel parlaklık (gri düzey) |
| Medyan | Sıralı orta değer | Aykırı piksele dayanıklı parlaklık |
| Standart sapma | ddof = 0 | Parlaklık yayılımı |
| Minimum, maksimum | min x, max x | En koyu ve en parlak piksel |
| Çarpıklık | Yansız üçüncü standart moment | Dağılımın asimetrisi |
| Basıklık | Yansız, normal dağılımda 0 | Kuyruk ağırlığı |
| Entropi | −Σ p log₂ p, 256 kutu (bit) | Gri düzey çeşitliliği |
| Alan | Piksel sayısı (px²) | Çekirdek büyüklüğü |
| Çevre | regionprops perimeter (px) | Sınır uzunluğu |
| Dairesellik | 4π · alan / çevre² | Daireye yakınlık |
| Dış merkezlik | Eşdeğer elipsin dış merkezliği | Uzama (0 daire) |
| Doluluk | Alan / dışbükey zarf alanı | Girinti ve düzensizlik |
| Büyük, küçük eksen | Eşdeğer elips eksenleri (px) | Uzunluk ve genişlik |
| Eksen oranı | Büyük / küçük; payda 0 ise NA | Uzama |
| Kontrast | Σ (i−j)² pᵢⱼ | Komşu düzey farkının karesi |
| Farklılık | Σ &#124;i−j&#124; pᵢⱼ | Komşu düzey farkı |
| Homojenlik | Σ pᵢⱼ / (1 + (i−j)²) | Komşuların benzerliği |
| ASM | Σ pᵢⱼ² | Doku tekdüzeliği |
| Enerji | √ASM | Tekdüzelik, karekök ölçekte |
| Korelasyon | Σ (i−μ)(j−μ) pᵢⱼ / σ²; sabitse NA | Komşu düzeylerin doğrusal ilişkisi |
| Ortak entropi | −Σ pᵢⱼ log₂ pᵢⱼ (bit) | Düzey çiftlerinin çeşitliliği |
| En yüksek olasılık | max pᵢⱼ | En baskın düzey çifti |


## Ek B. Çekirdek özniteliklerinin ayrışması

<p class="cap"><b>Tablo 16.</b> Geliştirme verisi, ort. ± ss. Geçerli örnek: A 962/1148, B 962/1253.</p>

| Öznitelik | A 01 | A 02 | A Fisher | A d | A sıra | B 01 | B 02 | B Fisher | B d | B sıra |
|---|---|---|---|---|---|---|---|---|---|---|
| Ortalama | 39,92 ± 26,55 | 16,55 ± 8,82 | 0,698 | −1,23 | 7 | 38,62 ± 26,02 | 14,68 ± 8,96 | 0,757 | −1,30 | 6 |
| Medyan | 39,56 ± 27,60 | 15,84 ± 8,80 | 0,671 | −1,20 | 9 | 38,60 ± 27,41 | 14,04 ± 8,92 | 0,726 | −1,27 | 8 |
| Standart sapma | 16,01 ± 8,48 | 8,05 ± 3,32 | 0,764 | −1,28 | 5 | 16,40 ± 9,16 | 7,61 ± 3,58 | 0,800 | −1,33 | 5 |
| Minimum | 1,04 ± 2,62 | 0,16 ± 0,64 | 0,107 | −0,48 | 17 | 0,46 ± 1,18 | 0,08 ± 0,41 | 0,088 | −0,44 | 16 |
| Maksimum | 104,05 ± 51,92 | 55,98 ± 27,08 | 0,674 | −1,19 | 8 | 103,26 ± 52,40 | 52,15 ± 27,87 | 0,742 | −1,27 | 7 |
| Çarpıklık | 0,35 ± 0,34 | 0,59 ± 0,22 | 0,366 | +0,87 | 13 | 0,35 ± 0,36 | 0,64 ± 0,25 | 0,457 | +0,98 | 12 |
| Basıklık | 0,25 ± 0,93 | 0,64 ± 0,84 | 0,098 | +0,45 | 18 | 0,20 ± 0,88 | 0,67 ± 0,81 | 0,154 | +0,56 | 15 |
| Entropi | 4,13 ± 0,81 | 3,50 ± 0,52 | 0,418 | −0,93 | 12 | 4,13 ± 0,86 | 3,38 ± 0,62 | 0,503 | −1,02 | 10 |
| Alan | 3071 ± 826 | 2858 ± 1354 | 0,018 | −0,19 | 21 | 3245 ± 852 | 3139 ± 1475 | 0,004 | −0,09 | 23 |
| Çevre | 211,05 ± 26,83 | 205,77 ± 57,73 | 0,007 | −0,11 | 24 | 214,49 ± 29,28 | 209,29 ± 62,60 | 0,006 | −0,10 | 22 |
| Dairesellik | 0,85 ± 0,07 | 0,81 ± 0,09 | 0,157 | −0,55 | 15 | 0,87 ± 0,05 | 0,86 ± 0,09 | 0,027 | −0,23 | 20 |
| Dış merkezlik | 0,55 ± 0,12 | 0,56 ± 0,16 | 0,008 | +0,13 | 23 | 0,53 ± 0,12 | 0,56 ± 0,17 | 0,019 | +0,19 | 21 |
| Doluluk | 0,97 ± 0,03 | 0,95 ± 0,04 | 0,147 | −0,53 | 16 | 0,97 ± 0,02 | 0,97 ± 0,03 | 0,036 | −0,26 | 19 |
| Büyük eksen | 68,62 ± 9,64 | 66,38 ± 18,96 | 0,011 | −0,14 | 22 | 70,34 ± 10,51 | 69,82 ± 22,10 | 0,000 | −0,03 | 24 |
| Küçük eksen | 56,46 ± 7,78 | 52,72 ± 13,85 | 0,055 | −0,33 | 19 | 58,21 ± 7,72 | 54,82 ± 14,52 | 0,043 | −0,28 | 18 |
| Eksen oranı | 1,22 ± 0,14 | 1,29 ± 0,25 | 0,048 | +0,30 | 20 | 1,22 ± 0,15 | 1,30 ± 0,31 | 0,061 | +0,34 | 17 |
| Kontrast | 5,48 ± 4,10 | 1,72 ± 1,07 | 0,784 | −1,30 | 4 | 5,43 ± 4,24 | 1,50 ± 1,10 | 0,803 | −1,35 | 4 |
| Farklılık | 1,68 ± 0,67 | 0,92 ± 0,32 | 1,071 | −1,51 | 2 | 1,66 ± 0,69 | 0,82 ± 0,37 | 1,156 | −1,58 | 2 |
| Homojenlik | 0,46 ± 0,12 | 0,62 ± 0,09 | 1,105 | +1,50 | 1 | 0,46 ± 0,13 | 0,66 ± 0,13 | 1,159 | +1,52 | 1 |
| Enerji | 0,20 ± 0,11 | 0,33 ± 0,11 | 0,726 | +1,20 | 6 | 0,20 ± 0,12 | 0,39 ± 0,18 | 0,716 | +1,17 | 9 |
| ASM | 0,05 ± 0,06 | 0,12 ± 0,08 | 0,487 | +0,98 | 10 | 0,06 ± 0,08 | 0,19 ± 0,18 | 0,431 | +0,89 | 13 |
| Korelasyon | 0,32 ± 0,17 | 0,19 ± 0,14 | 0,323 | −0,81 | 14 | 0,34 ± 0,18 | 0,20 ± 0,15 | 0,374 | −0,87 | 14 |
| Ortak entropi | 5,44 ± 1,43 | 3,73 ± 1,06 | 0,927 | −1,38 | 3 | 5,42 ± 1,51 | 3,40 ± 1,33 | 1,010 | −1,43 | 3 |
| En yüksek olasılık | 0,10 ± 0,10 | 0,20 ± 0,12 | 0,446 | +0,94 | 11 | 0,11 ± 0,12 | 0,28 ± 0,22 | 0,483 | +0,95 | 11 |
