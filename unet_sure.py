"""U-Net'in ms/kare süresi (ölçekleme + yamalama + tahmin + eşik; okuma hariç). Defterdeki tanımları kullanır.
Çalıştırma: CUDA'lı Python ile, proje kökünde:  python unet_sure.py"""
import json, os, time, csv
from pathlib import Path
root = Path.cwd()
nb = json.loads((root/'UNet_Starter_v2.ipynb').read_text(encoding='utf-8'))
code = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
os.chdir('data')
for c in code[:6]:            # yapılandırma, arşiv, bölünme, ölçek, model, tahmin
    exec(c, globals())
model.load_state_dict(torch.load(OUT/'best_model.pth', map_location=device, weights_only=True))
keys = train_keys + val_keys + subset('test')
predict(read(files(*keys[0])[0]))   # ısınma
out, same = [], True
for k in keys:
    x, ts = read(files(*k)[0]), []
    for _ in range(3):
        if device.type == 'cuda': torch.cuda.synchronize()
        t = time.perf_counter(); m, _l = predict(x); ts.append((time.perf_counter()-t)*1000)
    same &= bool((m == (read(OUT/'binary'/k[0]/f't{k[1]:03}.png') > 0)).all())
    out.append(dict(sequence=k[0], frame=k[1], predict_ms=round(float(np.median(ts)), 3), device=str(device)))
os.chdir(root)
with open('timing_b.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
print('Kayıtlı maskelerle aynı:', same, '| ortalama ms:', np.mean([r['predict_ms'] for r in out]).round(2))
