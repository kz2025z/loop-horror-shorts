"""Make an episode's new images with SDXL-Turbo on CPU and add them to the library.

Usage: python pipeline/images.py EPISODE.json [EPISODE2.json ...]
Two-stage loading (text encoders, then UNet) keeps memory under 8 GB.
"""
import gc, json, os, sys, time

import cv2, torch
from diffusers import StableDiffusionXLPipeline

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "assets", "lib")
M = "stabilityai/sdxl-turbo"
PRE = "PS1 survival horror game screenshot, low poly 3d, jagged polygons, low resolution textures, thick fog, dark"
GIRL = "young woman in a red hoodie with black hair"
GHOST = "tall pale ghost woman in a dirty white dress with long black hair over her face"


def styled(p):
    p = p.replace("the narrator", GIRL).replace("narrator", GIRL)
    p = p.replace("the ghost woman", GHOST).replace("ghost woman", GHOST)
    return f"{PRE}, {p}, horror"


def main():
    eps = [json.load(open(f)) for f in sys.argv[1:]]
    lib = json.load(open(os.path.join(LIB, "library.json")))
    todo = [n for ep in eps for n in ep.get("new_images", []) if n["id"] not in lib]
    if not todo:
        print("no new images"); return
    torch.set_num_threads(os.cpu_count() or 2)
    pipe = StableDiffusionXLPipeline.from_pretrained(M, dtype=torch.bfloat16, variant="fp16", unet=None, vae=None,
                                                     low_cpu_mem_usage=True)
    emb = {}
    with torch.no_grad():
        for n in todo:
            pe, _, ppe, _ = pipe.encode_prompt(styled(n["prompt"]), do_classifier_free_guidance=False)
            emb[n["id"]] = (pe.half(), ppe.half())
    del pipe; gc.collect()
    pipe = StableDiffusionXLPipeline.from_pretrained(M, dtype=torch.float16, variant="fp16", text_encoder=None,
                                                     text_encoder_2=None, tokenizer=None, tokenizer_2=None,
                                                     low_cpu_mem_usage=True)
    pipe.vae.config.force_upcast = True
    pipe.set_progress_bar_config(disable=True)
    for n in todo:
        t0 = time.time()
        pe, ppe = emb[n["id"]]
        im = pipe(prompt_embeds=pe, pooled_prompt_embeds=ppe, num_inference_steps=4, guidance_scale=0.0,
                  width=576, height=1024, generator=torch.Generator().manual_seed(5)).images[0]
        path = os.path.join(LIB, f"{n['id']}.jpg")
        cv2.imwrite(path, cv2.cvtColor(__import__("numpy").array(im), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
        lib[n["id"]] = {"file": f"assets/lib/{n['id']}.jpg", "focus": n.get("focus", [0.5, 0.5]), "desc": n.get("desc", n["prompt"])}
        print(n["id"], round(time.time() - t0, 1), "s", flush=True)
    json.dump(lib, open(os.path.join(LIB, "library.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
