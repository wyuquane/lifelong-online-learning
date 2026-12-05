$ErrorActionPreference = "Stop"

# Gemini resolves its color theme from ./colorthemes.
$env:TEXINPUTS = "./colorthemes//;$env:TEXINPUTS"

python make_assets.py

# Two runs are enough: no bibliography, but beamer needs the second pass for
# page geometry and the headline/footline.
lualatex -interaction=nonstopmode poster.tex
lualatex -interaction=nonstopmode poster.tex

python make_pptx.py
