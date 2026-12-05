#!/usr/bin/env python3
"""Checks a finished build of the thesis.

    python3 thesis/tools/checkbuild.py [folder]        folder holds thesis.pdf and thesis.log (default: thesis)

It reads the PDF with pdfinfo and pdftotext (poppler) and the log of the last LuaLaTeX run, prints a
report, and exits with 1 when the build is not fit to hand in:

- the PDF is missing, empty or not tagged;
- a reference or a citation is undefined, or a label is defined twice;
- LaTeX asks for another run, or the log holds an error;
- a character is missing from a font;
- the text of a page still holds the obsolete words for results without a run;
- a line is too wide by more than OVERFULL_PT points.

It also counts the pages against the limit of 150 pages without the bibliography. That count is
reported and not enforced here, because the limit is the author's and the Library's to apply.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

LIMIT = 150           # pages, the bibliography not counted (thesis/README.md)
OVERFULL_PT = 1.0     # a line that sticks out by less than this is not visible in print
OBSOLETE = (r"predicted\s+results", r"what\s+is\s+measured,?\s+and\s+what\s+is\s+predicted",
            r"predicted\s+by\s+a\s+model")


def run(*cmd: str) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, check=False).stdout


def joined(log: str) -> str:
    """TeX breaks log lines at 79 characters. Join them, so that a message can be matched as a whole."""
    out, buf = [], ""
    for line in log.splitlines():
        buf += line
        if len(line) == 79:
            continue
        out.append(buf)
        buf = ""
    if buf:
        out.append(buf)
    return "\n".join(out)


def main() -> int:
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "thesis")
    pdf, logf = folder / "thesis.pdf", folder / "thesis.log"
    hard: list[str] = []
    soft: list[str] = []

    if not pdf.is_file() or pdf.stat().st_size == 0:
        print(f"FAIL  {pdf} is missing or empty")
        return 1

    info = run("pdfinfo", str(pdf))
    get = lambda key: (re.search(rf"^{key}:\s*(.+)$", info, re.M) or [None, "?"])[1].strip()
    pages = int(get("Pages")) if get("Pages").isdigit() else 0
    print(f"PDF      {pages} pages, PDF {get('PDF version')}, tagged: {get('Tagged')}, producer: {get('Producer')}")
    print(f"         title: {get('Title')}; author: {get('Author')}; page size: {get('Page size')}")
    if get("Tagged") != "yes":
        hard.append("the PDF is not tagged")

    text = run("pdftotext", "-layout", str(pdf), "-").split("\f")
    heads = []
    for number, page in enumerate(text, 1):
        lines = [l.strip() for l in page.splitlines() if l.strip()]
        if lines:
            heads.append((number, lines[0], lines[-1]))
    first = {}
    for number, head, foot in heads:
        key = "BIBLIOGRAPHY" if head == "BIBLIOGRAPHY" else "APPENDIX" if head.startswith("APPENDIX ") else \
              "CHAPTER 1" if head == "CHAPTER 1" else None
        if key and key not in first:
            first[key] = number
    bib = first.get("BIBLIOGRAPHY")
    if bib:
        end = min([n for n, head, _ in heads if n > bib and (head.startswith("APPENDIX ") or head.startswith("CHAPTER "))]
                  or [pages + 1])
        bib_pages = end - bib
        counted = pages - bib_pages
        front = (first.get("CHAPTER 1") or 1) - 1
        print(f"Pages    {pages} in all: {front} of front matter, {bib_pages} of bibliography (PDF pages {bib} to {end - 1}),"
              f" {pages - front - bib_pages} of chapters and appendices")
        print(f"         {counted} pages without the bibliography; the limit is {LIMIT}: "
              + ("within the limit" if counted <= LIMIT else f"{counted - LIMIT} over the limit"))
        if counted > LIMIT:
            soft.append(f"{counted - LIMIT} page(s) over the limit of {LIMIT} without the bibliography")
    else:
        soft.append("no page that starts with BIBLIOGRAPHY was found, so the pages were not counted against the limit")

    whole = "\n".join(text)
    for pattern in OBSOLETE:
        found = [n for n, page in enumerate(text, 1) if re.search(pattern, page, re.I)]
        if found:
            hard.append(f"obsolete wording /{pattern}/ on PDF page(s) {found[:12]}")
    unresolved = [n for n, page in enumerate(text, 1) if re.search(r"(?<![?\w])\?\?(?![?\w])", page)]
    if unresolved:
        hard.append(f"an unresolved reference (??) is printed on PDF page(s) {unresolved[:12]}")
    stars = [n for n, page in enumerate(text, 1) if re.search(r"(^|\s)\*\s", page)]
    if stars:
        soft.append(f"a star note (text still to be written or confirmed) is printed on PDF page(s) {stars[:20]}")

    if not logf.is_file():
        soft.append(f"{logf} is not here, so the log was not checked")
    else:
        log = joined(logf.read_text(encoding="utf-8", errors="replace"))
        release = re.search(r"LaTeX2e <([^>]+)>", log)
        engine = re.search(r"This is (\S+), Version ([\d.]+) \(([^)]+)\)", log)
        sec = re.search(r"latex-lab-testphase-sec-template (\S+) v?(\S+)", log)
        print(f"LaTeX    {release.group(1) if release else '?'}; {engine.group(1) + ' ' + engine.group(2) + ', ' + engine.group(3) if engine else '?'}"
              + (f"; heading templates {sec.group(2)} of {sec.group(1)}" if sec else "; headings from the macros of the class"))
        undefined_refs = sorted(set(re.findall(r"LaTeX Warning: Reference `([^']+)' on page", log)))
        undefined_cites = sorted(set(re.findall(r"Citation `([^']+)' on page", log)))
        duplicates = sorted(set(re.findall(r"LaTeX Warning: Label `([^']+)' multiply defined", log)))
        rerun = bool(re.search(r"Rerun to get|Label\(s\) may have changed|Please rerun", log))
        errors = re.findall(r"^(?:! .+|\S+:\d+: (?!warning).+)$", log, re.M)
        # The LaTeX kernel reads the marks of a page by splitting a copy of the page (ltmarks.dtx). A page that ends
        # inside a longtable holds glue that can shrink without limit, so TeX reports "Infinite glue shrinkage found
        # in box being split". The kernel provokes and ignores that report on purpose. Where the engine has
        # \ignoreprimitiveerror (LuaTeX 1.24, TeX Live 2026) nothing is written; on an older engine the line is in
        # the log and the page is the same. Such lines are counted apart there, and they fail the build anywhere else.
        split = "Infinite glue shrinkage found in box"    # the line can be wrapped after this in the log
        old_lua = bool(engine and engine.group(1).startswith("Lua")
                       and tuple(int(x) for x in engine.group(2).split(".")[:2]) < (1, 24))
        ignored = [e for e in errors if split in e] if old_lua else []
        errors = [e for e in errors if e not in ignored]
        if ignored:
            soft.append(f"{len(ignored)} report(s) of infinite shrink in a page that ends in a long table, raised and ignored by the"
                        f" LaTeX kernel when it reads the marks of the page ({engine.group(1)} {engine.group(2)} has no \\ignoreprimitiveerror)")
        missing_chars = sorted(set(re.findall(r"Missing character: There is no (\S+) ", log)))
        font_warnings = sorted(set(re.findall(r"LaTeX Font Warning: (Font shape `[^']+' undefined)", log)))
        overfull = [float(x) for x in re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)", log)]
        overfull_v = re.findall(r"Overfull \\vbox \(([\d.]+)pt too high\)", log)
        underfull = len(re.findall(r"Underfull \\[hv]box", log))
        other = [w for w in sorted(set(re.findall(r"^((?:Package|Class|LaTeX) [\w-]* ?Warning: .{0,110})", log, re.M)))
                 if not re.search(r"Reference `|Citation `|multiply defined|Font shape|Rerun|may have changed", w)]
        wide = [x for x in overfull if x > OVERFULL_PT]
        print(f"Log      undefined references: {len(undefined_refs)}; undefined citations: {len(undefined_cites)};"
              f" labels defined twice: {len(duplicates)}; rerun asked: {'yes' if rerun else 'no'}")
        print(f"         overfull lines: {len(overfull)} (widest {max(overfull):.1f} pt)" if overfull else "         overfull lines: 0", end="")
        print(f"; overfull pages: {len(overfull_v)}; underfull boxes: {underfull}; missing characters: {len(missing_chars)}")
        if undefined_refs:
            hard.append("undefined reference(s): " + ", ".join(undefined_refs[:20]))
        if undefined_cites:
            hard.append("undefined citation(s): " + ", ".join(undefined_cites[:20]))
        if duplicates:
            hard.append("label(s) defined twice: " + ", ".join(duplicates[:20]))
        if rerun:
            hard.append("LaTeX asks for another run: the references or the contents are not settled")
        if errors:
            hard.append(f"{len(errors)} error line(s) in the log, the first: {errors[0][:160]}")
        if missing_chars:
            hard.append("character(s) missing from a font: " + " ".join(missing_chars[:20]))
        if font_warnings:
            soft.append("font substitution(s): " + "; ".join(font_warnings[:6]))
        if wide:
            hard.append(f"{len(wide)} line(s) wider than the text by more than {OVERFULL_PT} pt (widest {max(wide):.1f} pt)")
        elif overfull:
            soft.append(f"{len(overfull)} line(s) wider than the text by at most {max(overfull):.2f} pt")
        if overfull_v:
            soft.append(f"{len(overfull_v)} page(s) or box(es) too high")
        for w in other[:25]:
            soft.append("log: " + w.strip())

    blg = folder / "thesis.blg"
    if blg.is_file():
        b = blg.read_text(encoding="utf-8", errors="replace")
        warnings = re.findall(r"^Warning--(.+)$", b, re.M)
        errs = re.findall(r"^(.*---line \d+ of file.*)$", b, re.M)
        print(f"BibTeX   warnings: {len(warnings)}; errors: {len(errs)}")
        for w in warnings[:20]:
            soft.append("BibTeX: " + w)
        if errs:
            hard.append("BibTeX error(s): " + "; ".join(errs[:5]))

    for s in soft:
        print("note  " + s)
    for h in hard:
        print("FAIL  " + h)
    print("Result   " + ("not fit to hand in: see FAIL above" if hard else "the build passes these checks"))
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
