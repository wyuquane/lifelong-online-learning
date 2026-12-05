"""Prepare poster assets: figures and W&B run QR codes."""
from pathlib import Path

import qrcode
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "reports" / "critique" / "figures"
OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(parents=True, exist_ok=True)

FIGURES = [
    "e9_scale_syn1.png",
    "e9_confidence.png",
    "e10_attribution.png",
    "e10_tradeoff.png",
]



LINKS = {
    "project": "https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning",
    "github": "https://github.com/wyuquane/lifelong-online-learning",
    "paper": "https://doi.org/10.1145/3563947",
}

RUNS = {
    "cok296ig": "https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/cok296ig",
    "u92p6g1a": "https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/u92p6g1a",
    "8ck1efqk": "https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/8ck1efqk",
    "iusep3fa": "https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/iusep3fa",
    "buac3l5g": "https://forge.coreweave.com/wandb/AI-Athena-Lab/AKLO-lifelong-online-learning/runs/buac3l5g",
}


def replace_eta_label(im: Image.Image) -> Image.Image:
    """Replace the x tick label "L?ch ?" with just "?" on the poster copy."""
    eta = im.crop((712, 835, 730, 868))
    draw = ImageDraw.Draw(im)
    draw.rectangle([640, 835, 734, 868], fill="white")
    im.paste(eta, (677, 835))
    return im


def crop_suptitle(src: Path, dst: Path) -> Image.Image:
    """Drop the matplotlib suptitle band; the poster supplies its own caption."""
    im = Image.open(src).convert("RGB")
    top = 66
    im = im.crop((0, top, im.width, im.height))
    if dst.name == "e10_attribution.png":
        im = replace_eta_label(im)
    im.save(dst, optimize=True)
    return im


for name in FIGURES:
    crop_suptitle(SRC / name, OUT / name)

for run, url in {**RUNS, **LINKS}.items():
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=24,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    img.save(OUT / f"qr_{run}.png", optimize=True)
    print(run, img.size)
