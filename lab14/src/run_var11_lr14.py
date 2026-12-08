
import json, os, time

import numpy as np

import torch

from PIL import Image, ImageDraw

import lab14_lib as L



os.makedirs("out14", exist_ok=True)

os.makedirs("reports", exist_ok=True)



_ = L.vgg()

cp, sp, cfg_A, cfg_B = L.variant_settings(11)

print("Content:", cp, "| Style:", sp)



results = {}

for tag, cfg in (("A_steps40", cfg_A), ("B_steps80", cfg_B), ("A_repeat_steps40", cfg_A)):

    m, hist = L.run(cp, sp, cfg, f"out14/v11_{tag}.png")

    m["loss_first"] = [round(hist[0][0], 1), round(hist[0][1], 1)]

    m["loss_last"] = [round(hist[-1][0], 1), round(hist[-1][1], 1)]

    results[tag] = m

    print(f"{tag:18s} -> metrics={m} | loss_first={m['loss_first']} -> loss_last={m['loss_last']}", flush=True)



results["sha256_match"] = (results["A_steps40"]["sha256"] == results["A_repeat_steps40"]["sha256"])

results["_env"] = {

    "variant": 11,

    "torch": torch.__version__,

    "threads": torch.get_num_threads(),

    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),

}

print("SHA-256 match (A vs A_repeat):", results["sha256_match"], results["A_steps40"]["sha256"])



tiles = [

    L.load(cp, 192),

    L.load("out14/v11_A_steps40.png", 192),

    L.load("out14/v11_B_steps80.png", 192),

    L.load(sp, 192),

]

labels = ["content (c2)", "A: steps=40", "B: steps=80", "style (Kandinsky)"]

sheet = Image.new("RGB", (192 * 4, 216), "white")

draw = ImageDraw.Draw(sheet)

for idx, (tensor_img, label) in enumerate(zip(tiles, labels)):

    arr = (tensor_img[0].permute(1, 2, 0).numpy() * 255.0).round().astype(np.uint8)

    sheet.paste(Image.fromarray(arr), (192 * idx, 24))

    draw.text((192 * idx + 6, 5), label, fill="black")

sheet.save("out14/v11_sheet_AB.png")



with open("reports/summary_var14_11.json", "w", encoding="utf-8") as f:

    json.dump(results, f, ensure_ascii=False, indent=2)

