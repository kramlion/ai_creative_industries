import json, os
import numpy as np
import torch
from PIL import Image
import lab11_lib as L

os.makedirs("samples", exist_ok=True)
os.makedirs("reports", exist_ok=True)

kind, a_cfg, b_cfg = L.variant_settings(11)
per_seed = {"A": {}, "B": {}}

print("Запуск серии экспериментов по 5 seed (101..105)...")
for s in L.SEEDS:
    print(f"seed {s}...")
    per_seed["A"][str(s)] = L.cached_run(kind, a_cfg, s)
    per_seed["B"][str(s)] = L.cached_run(kind, b_cfg, s)

summary = L.variant_summary(11)
with open("reports/summary_var11.json", "w", encoding="utf-8") as f:
    json.dump({"summary": summary, "per_seed": per_seed}, f, ensure_ascii=False, indent=2)

print("\n=== ИТОГОВАЯ СВОДКА ВАРИАНТА 11 ===")
for row in summary["rows"]:
    print(row)

# Генерация и сохранение листов по 32 образца (4x8) для seed 101
Xtr = L.L.dataset(kind)[0][:a_cfg["n_train"]]
for name, cfg in (("A", a_cfg), ("B", b_cfg)):
    G, _ = L.train_gan(Xtr, cfg, 101)
    imgs = L.sample(G, 32, seed=2026).permute(0, 2, 3, 1).numpy()
    grid = np.concatenate([np.concatenate(list(imgs[r*8:(r+1)*8]), axis=1) for r in range(4)], axis=0)
    Image.fromarray((grid * 255).astype("uint8")).resize((512, 256), Image.NEAREST).save(f"samples/var11_{name}_32_s101.png")

print("Артефакты успешно сформированы в папки samples/ и reports/.")