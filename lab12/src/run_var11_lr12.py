
import json, os

import numpy as np

from PIL import Image

import lab12_lib as L



os.makedirs("samples", exist_ok=True)

os.makedirs("reports", exist_ok=True)



kind, a_cfg, b_cfg = L.variant_settings(11)

per_seed = {"A": {}, "B": {}}



print("Запуск серии из 10 обучений (5 seed x 2 режима) для варианта 11...")

for s in L.SEEDS:

    print(f"Выполняется seed {s}...")

    per_seed["A"][str(s)] = L.cached_run(kind, a_cfg, s)

    per_seed["B"][str(s)] = L.cached_run(kind, b_cfg, s)



summary = L.variant_summary(11)

with open("reports/summary_var12_11.json", "w", encoding="utf-8") as f:

    json.dump({"summary": summary, "per_seed": per_seed}, f, ensure_ascii=False, indent=2)



print("\n=== СВОДНАЯ ТАБЛИЦА МЕТРИК ВАРИАНТА 11 ===")

for row in summary["rows"]:

    print(row)



print("\n=== ЗНАЧЕНИЯ ПО SEED ===")

for m in ("coverage", "nn_psnr", "diversity"):

    vals_a = [round(per_seed["A"][str(s)][m], 4) for s in L.SEEDS]

    vals_b = [round(per_seed["B"][str(s)][m], 4) for s in L.SEEDS]

    diffs  = [round(b - a, 4) for a, b in zip(vals_a, vals_b)]

    print(f"{m}: A={vals_a} | B={vals_b} | B-A={diffs}")



# Генерация листов по 32 образца "до и после" на seed 101

Xtr = L.G.L.dataset(kind)[0][:a_cfg["n_train"]]

for name, cfg in (("A", a_cfg), ("B", b_cfg)):

    G_net, _ = L.train_gan(Xtr, cfg, 101)

    imgs = L.sample(G_net, 32, seed=2026).permute(0, 2, 3, 1).numpy()

    grid = np.concatenate([np.concatenate(list(imgs[r*8:(r+1)*8]), axis=1) for r in range(4)], axis=0)

    Image.fromarray((grid * 255).astype("uint8")).resize((512, 256), Image.NEAREST).save(f"samples/var12_{name}_32_s101.png")



print("Готово! Артефакты сохранены в samples/ и reports/.")

