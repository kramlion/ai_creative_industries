
import os, json

import numpy as np

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from PIL import Image

import lab13_lib as L



os.makedirs("reports", exist_ok=True)

os.makedirs("samples", exist_ok=True)



kind = "disc_rect"

f = L.load_feats(kind)

SEEDS = L.SEEDS



def draw(a, n, seed):

    rng = np.random.default_rng(seed)

    return a[rng.choice(len(a), n, replace=False)].astype(np.float64)



# 1. Сводка варианта 11 (включая поштучные значения по 5 seed)

kind_, cfg_a, cfg_b = L.variant_settings(11)

A = {m: [] for m in L.METRICS}

B = {m: [] for m in L.METRICS}

for s in SEEDS:

    ma, mb = L.measure(kind_, cfg_a, s), L.measure(kind_, cfg_b, s)

    for m in L.METRICS:

        A[m].append(float(ma[m]))

        B[m].append(float(mb[m]))



rows = L.G.summarize(A, B)



# 2. Зависимость FID от N = 125, 250, 500, 1000, 2000 (модель base_3000, bilinear, train)

real = f["real_train_bilinear"].astype(np.float64)

fake_base = f["base_3000_bilinear"].astype(np.float64)

ns = [125, 250, 500, 1000, 2000]

n_curve = []

for n in ns:

    fids = [float(L.frechet(draw(real, n, s), draw(fake_base, n, s))) for s in SEEDS]

    kids = [float(L.kid(draw(real, min(n, 1000), s), draw(fake_base, min(n, 1000), s))) for s in SEEDS]

    n_curve.append({

        "N": n,

        "fid_mean": float(np.mean(fids)),

        "fid_std": float(np.std(fids, ddof=1)),

        "fid_seeds": fids,

        "kid_mean": float(np.mean(kids)),

        "kid_std": float(np.std(kids, ddof=1))

    })



# 3. Нулевой уровень (real_vs_real, N=1000) и справочные проверки (nearest, test)

z_vals = [float(L.frechet(draw(real, 1000, s), draw(real, 1000, s + 50))) for s in SEEDS]

test_vals = [float(L.frechet(draw(f["real_test_bilinear"], 1000, s), draw(fake_base, 1000, s))) for s in SEEDS]

near_vals = [float(L.frechet(draw(f["real_train_nearest"], 1000, s), draw(f["base_3000_nearest"], 1000, s))) for s in SEEDS]



out_json = {

    "variant": 11,

    "kind": kind_,

    "cfg_A": cfg_a,

    "cfg_B": cfg_b,

    "seeds": list(SEEDS),

    "rows": rows,

    "A_per_seed": A,

    "B_per_seed": B,

    "n_curve": n_curve,

    "extra_checks": {

        "real_vs_real_1000": {"mean": float(np.mean(z_vals)), "std": float(np.std(z_vals, ddof=1))},

        "base_vs_test_1000": {"mean": float(np.mean(test_vals)), "std": float(np.std(test_vals, ddof=1))},

        "base_nearest_1000": {"mean": float(np.mean(near_vals)), "std": float(np.std(near_vals, ddof=1))}

    }

}

with open("reports/summary_var13_11.json", "w", encoding="utf-8") as fp:

    json.dump(out_json, fp, ensure_ascii=False, indent=2)



# 4. График FID от N

means = [x["fid_mean"] for x in n_curve]

stds = [x["fid_std"] for x in n_curve]

plt.figure(figsize=(7.2, 4.0), dpi=180)

plt.errorbar(ns, means, yerr=stds, fmt="-o", capsize=4, linewidth=1.8, markersize=5, label="base_3000 (disc_rect, bilinear)")

plt.xscale("log", base=2)

plt.xticks(ns, [str(x) for x in ns])

plt.xlabel("Число изображений N (с каждой стороны)")

plt.ylabel("FID (среднее ± s по 5 подвыборкам)")

plt.title("Зависимость FID от числа изображений N (набор 'disc_rect')")

plt.grid(True, linestyle="--", alpha=0.5)

plt.legend(loc="upper right")

plt.tight_layout()

plt.savefig("samples/var13_fid_vs_n.png", dpi=180)

plt.close()



# 5. Лист образцов: base_3000 vs strong_3000 vs real ('disc_rect')

g = np.load(L.gen_path(kind))

r1 = np.concatenate(list(g["base_3000"][:16].transpose(0, 2, 3, 1)), axis=1)

r2 = np.concatenate(list(g["strong_3000"][:16].transpose(0, 2, 3, 1)), axis=1)

Xr = L.L.dataset(kind)[1][:16].permute(0, 2, 3, 1).numpy()

r3 = np.concatenate(list((Xr * 255).astype("uint8")), axis=1)

Image.fromarray(np.concatenate([r1, r2, r3], axis=0)).resize((16 * 48, 3 * 48), Image.NEAREST).save("samples/var13_compare_AB.png")



print("DONE_VAR11")

