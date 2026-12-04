"""paper.tex → paper.docx（pandoc）。Word 没有 LaTeX 的自动编号：先给公式加 \\tag、把 \\ref 换成编号，度数写成 °。"""

import pathlib
import re
import subprocess

src = pathlib.Path(__file__).with_name("paper.tex").read_text(encoding="utf-8")
labels, n = {}, 0


def tag(m):
    global n
    n += 1
    body = m.group(1)
    lab = re.search(r"\\label\{([^}]*)\}", body)
    if lab:
        labels[lab.group(1)] = str(n)
        body = body.replace(lab.group(0), "")
    return "\\begin{equation}" + body.rstrip() + f" \\tag{{{n}}}\n\\end{{equation}}"


src = re.sub(r"\\begin\{equation\}(.*?)\\end\{equation\}", tag, src, flags=re.DOTALL)
labels.update({"fig:core": "1", "tab:params": "1"})
src = re.sub(r"\\ref\{([^}]*)\}", lambda m: labels.get(m.group(1), "?"), src)
src = src.replace("~$^\\circ$C", "\u00a0°C").replace("$^\\circ$C", "°C")
tmp = pathlib.Path(__file__).with_name("_paper_docx.tex")
tmp.write_text(src, encoding="utf-8")
subprocess.run(["pandoc", tmp.name, "-o", "paper.docx"], cwd=tmp.parent, check=True)
tmp.unlink()
