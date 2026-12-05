"""Build a single-slide A2-portrait PPTX from the compiled poster PDF.

The LaTeX file remains the editable source; this export guarantees the
submission format required by the course (one .pptx, one A2 portrait slide).
"""
from pathlib import Path

import pymupdf
from pptx import Presentation
from pptx.util import Cm

HERE = Path(__file__).resolve().parent
PDF = HERE / "poster.pdf"
PNG = HERE / "poster_300dpi.png"
PPTX = HERE / "A2_poster.pptx"

# A2 portrait, 300 dpi.
page = pymupdf.open(PDF)[0]
pix = page.get_pixmap(dpi=300)
pix.save(PNG)
print("rendered", pix.width, pix.height)

prs = Presentation()
prs.slide_width = Cm(42.0)
prs.slide_height = Cm(59.4)
slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank

pic = slide.shapes.add_picture(
    str(PNG), 0, 0, width=prs.slide_width, height=prs.slide_height
)
pic._element.nvPicPr.cNvPr.set(
    "descr",
    "Poster A2: Định lý không bảo đảm cho hiệu năng thực tế — AKLO, Nhóm 11.",
)

prs.core_properties.title = "Định lý không bảo đảm cho hiệu năng thực tế"
prs.core_properties.author = "Lê Huy Hoàng; Đỗ Lê Phong Phú"
prs.core_properties.subject = "Phê bình lý thuyết AKLO — poster A2"
prs.save(PPTX)
PNG.unlink(missing_ok=True)
print("saved", PPTX.name, PPTX.stat().st_size)
