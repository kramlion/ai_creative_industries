
import hashlib, json, os, sys, time

import numpy as np

import torch

from PIL import Image

import lab1516_lib as L

import lab14_lib as S



VARIANT = 11

CLIENT_ID = 2

QUESTION_ID = 5

cl = L.CLIENTS[CLIENT_ID]



OUT = "out1516"

JOURNAL = "journal"

os.makedirs(OUT, exist_ok=True)

os.makedirs(JOURNAL, exist_ok=True)



threads = int(os.environ.get("LAB_THREADS", "4"))

torch.set_num_threads(threads)



step = sys.argv[1] if len(sys.argv) > 1 else "prep"



if step == "prep":

    prompt_txt = L.series_prompt(CLIENT_ID)

    with open(f"{JOURNAL}/assistant_prompt_c{CLIENT_ID}.txt", "w", encoding="utf-8") as f:

        f.write(prompt_txt)

    print(f"Промпт для ИИ-ассистента сохранён в {JOURNAL}/assistant_prompt_c{CLIENT_ID}.txt")



    ans_file = f"{JOURNAL}/assistant_answer_c{CLIENT_ID}.txt"

    if os.path.exists(ans_file):

        objs = L.parse_answer(open(ans_file, encoding="utf-8").read())

        errs = L.check_prompts(objs)

        print("Нарушения схемы по элементам:", errs)

        assert len(objs) == 6 and all(len(e) == 0 for e in errs), f"Ошибка схемы: {errs}"

        prompts_A = [L.json_to_prompt(o) for o in objs]

        prompts_B = [cl["brief"]] * 6

        with open(f"{OUT}/prompts.json", "w", encoding="utf-8") as f:

            json.dump({"A": prompts_A, "B": prompts_B}, f, ensure_ascii=False, indent=2)

        print(f"Файл {OUT}/prompts.json успешно сформирован.")

    else:

        print(f"Вставьте ответ ИИ-ассистента в {ans_file} и запустите шаг prep повторно.")



elif step == "gen":

    PROMPTS = json.load(open(f"{OUT}/prompts.json", encoding="utf-8"))

    seeds_map = {"A": [101] * 6, "B": list(L.SEEDS)}

    pipe = L.load_pipe(threads)

    gen_times = {"A": [], "B": []}

    for s in "AB":

        for i, (p, seed) in enumerate(zip(PROMPTS[s], seeds_map[s])):

            fn = f"{OUT}/{s}{i + 1}_raw.png"

            t0 = time.time()

            L.generate(pipe, p, seed, size=512).save(fn)

            dt = round(time.time() - t0, 2)

            gen_times[s].append(dt)

            print(f"{fn} (seed={seed}) -> {dt}s", flush=True)

    with open(f"{OUT}/gen_times.json", "w", encoding="utf-8") as f:

        json.dump(gen_times, f, indent=2)



elif step == "style":

    st = S.load(cl["style"], S.BASE["size"])

    style_times = {"A": [], "B": []}

    for s in "AB":

        for i in range(6):

            c = L.to_tensor(Image.open(f"{OUT}/{s}{i + 1}_raw.png"))

            t0 = time.time()

            y, _ = S.stylize(c, st, S.BASE)

            S.save(y, f"{OUT}/{s}{i + 1}_styled.png")

            L.to_pil(L.unsharp(y, amount=1.0, sigma=1.0)).save(f"{OUT}/{s}{i + 1}_final.png")

            dt = round(time.time() - t0, 2)

            style_times[s].append(dt)

            print(f"{OUT}/{s}{i + 1}_final.png -> {dt}s", flush=True)

    with open(f"{OUT}/style_times.json", "w", encoding="utf-8") as f:

        json.dump(style_times, f, indent=2)



elif step == "eval":

    PROMPTS = json.load(open(f"{OUT}/prompts.json", encoding="utf-8"))

    st = S.load(cl["style"], S.BASE["size"])

    res = {}

    for s in "AB":

        raw = [Image.open(f"{OUT}/{s}{i + 1}_raw.png").convert("RGB") for i in range(6)]

        fin = [Image.open(f"{OUT}/{s}{i + 1}_final.png").convert("RGB") for i in range(6)]

        m = [S.metrics(L.to_tensor(f), L.to_tensor(r), st) for f, r in zip(fin, raw)]

        res[s] = dict(

            clip_brief_raw=L.clip_sim(raw, cl["brief"]),

            clip_brief_final=L.clip_sim(fin, cl["brief"]),

            clip_theme_final=[L.clip_sim([f], t)[0] for f, t in zip(fin, cl["themes"])],

            diversity_raw=L.series_diversity(raw),

            diversity_final=L.series_diversity(fin),

            content_dist=[x["content_dist"] for x in m],

            style_dist=[x["style_dist"] for x in m],

            edge_final=[round(L.edge(L.to_tensor(f)), 4) for f in fin],

        )

        L.sheet(

            raw + fin,

            [f"{s}{i+1} raw" for i in range(6)] + [f"{s}{i+1} final" for i in range(6)],

            f"{OUT}/sheet_{s}.png"

        )



    finals = [Image.open(f"{OUT}/{s}{i + 1}_final.png").convert("RGB") for s in "AB" for i in range(6)]

    res["blind_key"] = {

        str(k): ("AB"[v // 6] + str(v % 6 + 1))

        for k, v in L.blind_sheet(finals, f"{OUT}/blind_sheet.png", seed=2026).items()

    }



    pipe = L.load_pipe(threads)

    r1 = L.generate(pipe, PROMPTS["A"][0], 101, size=512)

    y1, _ = S.stylize(L.to_tensor(r1), st, S.BASE)

    rep_sha = L.sha(L.unsharp(y1, amount=1.0, sigma=1.0))

    saved_sha = hashlib.sha256(np.asarray(Image.open(f"{OUT}/A1_final.png").convert("RGB")).tobytes()).hexdigest()

    res["repeat_A1"] = dict(sha_repeat=rep_sha[:16], sha_saved=saved_sha[:16], equal=(rep_sha == saved_sha))



    L.passport(

        f"{OUT}/passport.json",

        variant=VARIANT,

        client=CLIENT_ID,

        question=QUESTION_ID,

        ai_disclosure="Создано с применением ИИ",

        model=L.MODEL_ID,

        revision=L.REVISION,

        seeds_A=[101] * 6,

        seeds_B=list(L.SEEDS),

        size_gen=512,

        stylize=dict(S.BASE, style_layers=list(S.BASE["style_layers"])),

        style_image=cl["style"],

        unsharp=dict(amount=1.0, sigma=1.0),

        clip=L.CLIP_ID + "@" + L.CLIP_REV,

        threads=threads,

        prompts=PROMPTS,

        results=res,

    )

    print("Repeat A1:", res["repeat_A1"], flush=True)

