"""formulas.md as a PDF with its formulas set, for an archive.      python3 make_pdf.py      (needs pandoc and xelatex)"""
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GREEK = {"μ": r"\mu", "σ": r"\sigma", "ε": r"\varepsilon", "τ": r"\tau"}
text = (HERE / "formulas.md").read_text()
text = re.sub(r"```math\n(.*?)\n```", lambda m: f"$$\n{m[1]}\n$$", text, flags=re.S)                                     # GitHub's fences to pandoc's formulas
text = re.sub(r"(?<![*\w])\*([A-Za-zμσετ]|rM|V'x'|yT|ys)\*(?![*])", lambda m: f"${GREEK.get(m[1], m[1])}$", text)      # single symbols in the text as well
with tempfile.TemporaryDirectory() as d:
    (Path(d) / "f.md").write_text(text)
    subprocess.run(["pandoc", "f.md", "-f", "markdown-implicit_figures", "-s", "-o", "f.tex", "-V", "papersize=a4", "-V", "geometry:margin=26mm", "-V", "fontsize=11pt",
                    "--columns=40", "-V", r"header-includes=\renewcommand{\arraystretch}{1.25}\setlength{\emergencystretch}{8em}", "-V", "colorlinks=true", "-V", "linkcolor=black", "-V", "urlcolor=MidnightBlue"], cwd=d, check=True)
    for _ in range(2):
        subprocess.run(["xelatex", "-interaction=nonstopmode", "f.tex"], cwd=d, stdout=subprocess.DEVNULL)
    log = (Path(d) / "f.log").read_text(errors="replace")
    print(*(line for line in log.splitlines() if "Missing character" in line or "Overfull" in line), sep="\n")
    (HERE / "formulas.pdf").write_bytes((Path(d) / "f.pdf").read_bytes())
print("formulas.pdf")
