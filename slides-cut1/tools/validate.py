#!/usr/bin/env python3
"""Structural checks of the built deck, its animations and the handout.

    python3 presentation/tools/validate.py deck.pptx [static.pptx] [handout.pdf]

check2.py reads the content of the slides (titles, notes, alt text, wording). This script reads the file
as a package, with no library beyond Python itself:

- the archive is intact, and every relationship of a slide points at a part that is in the archive;
- every slide has speaker notes, and no slide or note holds the retired wording for results without a run;
- every animation is an animated GIF: more than one frame, a loop extension, and a length in seconds
  taken from the frame delays. The number of distinct animations is compared with the animations that
  the slide modules name (the title strip is on the first and on the last slide, so the deck holds
  one file more than it has animations), and each of them needs a length in assets/clips/durations.json;
- the static deck has the same number of slides and no animated GIF;
- the handout has one page per slide and is a tagged PDF (needs pdfinfo).

PowerPoint is not run here. That an animation plays in the slide show of PowerPoint is checked by hand.
Exits with 1 when a check fails.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

RETIRED = (rb"predicted\s+results", rb"what\s+is\s+measured,?\s+and\s+what\s+is\s+predicted", rb"predicted\s+by\s+a\s+model")
HERE = Path(__file__).resolve().parent


def gif_info(data: bytes) -> tuple[int, float, bool]:
    """Frames, length of one pass in seconds, and whether the file asks to loop."""
    if data[:6] not in (b"GIF87a", b"GIF89a"):
        raise ValueError("not a GIF")
    flags = data[10]
    pos = 13 + (3 * (2 << (flags & 7)) if flags & 0x80 else 0)
    frames, hundredths, loops = 0, 0, False

    def skip_blocks(p: int) -> int:
        while data[p]:
            p += 1 + data[p]
        return p + 1

    while pos < len(data):
        kind = data[pos]
        if kind == 0x3B:
            break
        if kind == 0x21:
            label = data[pos + 1]
            if label == 0xF9:
                hundredths += int.from_bytes(data[pos + 4:pos + 6], "little")
            if label == 0xFF and data[pos + 3:pos + 14] in (b"NETSCAPE2.0", b"ANIMEXTS1.0"):
                loops = True
            pos = skip_blocks(pos + 2)
        elif kind == 0x2C:
            frames += 1
            local = data[pos + 9]
            pos += 10 + (3 * (2 << (local & 7)) if local & 0x80 else 0)
            pos = skip_blocks(pos + 1)
        else:
            raise ValueError(f"unexpected block {kind:#x} at byte {pos}")
    return frames, hundredths / 100.0, loops


def slides_of(z: zipfile.ZipFile) -> list[str]:
    return sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                  key=lambda n: int(re.findall(r"\d+", n)[0]))


def resolve(base: str, target: str) -> str:
    """The part a relationship target names: relative to the folder of the slide, or from the root of the package."""
    parts: list[str] = []
    start = PurePosixPath(target.lstrip("/")) if target.startswith("/") else PurePosixPath(base).parent / target
    for piece in start.parts:
        if piece == "..":
            parts.pop()
        elif piece != ".":
            parts.append(piece)
    return "/".join(parts)


def check_deck(path: Path, animated: bool, bad: list[str]) -> int:
    with zipfile.ZipFile(path) as z:
        broken = z.testzip()
        if broken:
            bad.append(f"{path.name}: the archive is damaged at {broken}")
            return 0
        names = set(z.namelist())
        slides = slides_of(z)
        no_notes, dangling = [], []
        per_slide_gifs: dict[int, list[str]] = {}
        for s in slides:
            k = int(re.findall(r"\d+", s)[0])
            rels_name = f"ppt/slides/_rels/slide{k}.xml.rels"
            rels = z.read(rels_name).decode("utf-8") if rels_name in names else ""
            for mode, target in re.findall(r'<Relationship\b[^>]*?(TargetMode="External")?[^>]*?Target="([^"]+)"', rels):
                if 'TargetMode="External"' in mode or re.match(r"[a-z]+://", target):
                    continue
                part = resolve(s, target)
                if part not in names:
                    dangling.append(f"slide {k} -> {target}")
                if part.endswith(".gif"):
                    per_slide_gifs.setdefault(k, []).append(part)
            if not re.search(r'Target="\.\./notesSlides/notesSlide\d+\.xml"', rels):
                no_notes.append(k)
            for part in (s, f"ppt/notesSlides/notesSlide{k}.xml"):
                if part in names:
                    body = z.read(part).lower()
                    for phrase in RETIRED:
                        if re.search(phrase, body):
                            bad.append(f"{path.name}: retired wording in {part}")
        if dangling:
            bad.append(f"{path.name}: {len(dangling)} relationship(s) without a part: " + "; ".join(dangling[:8]))
        if no_notes:
            bad.append(f"{path.name}: slide(s) without speaker notes: {no_notes[:20]}")

        gifs = sorted(n for n in names if n.startswith("ppt/media/") and n.lower().endswith(".gif"))
        moving, still, distinct = [], [], set()
        for g in gifs:
            try:
                data = z.read(g)
                frames, seconds, loops = gif_info(data)
                if frames > 1:
                    distinct.add(hashlib.sha256(data).hexdigest())
            except (ValueError, IndexError) as e:
                bad.append(f"{path.name}: {g} cannot be read as a GIF ({e})")
                continue
            (moving if frames > 1 else still).append((g, frames, seconds, loops))
        used = {g for gs in per_slide_gifs.values() for g in gs}
        print(f"{path.name}: {len(slides)} slides, {len(gifs)} GIF file(s): {len(moving)} animated ({len(distinct)} distinct), {len(still)} still;"
              f" {sum(1 for k in per_slide_gifs if any(g in {m[0] for m in moving} for g in per_slide_gifs[k]))} slide(s) show an animation")
        if animated:
            # The animations that the slide modules name (tools/deck/d*.js), the title strip included. Since the
            # deck was cut to 120 slides on December 7, 2026, it shows fewer animations than assets/clips holds, so
            # the deck is compared with its own sources, and each animation it names must have a recorded length.
            expected = None
            durations = HERE.parent.parent / "presentation" / "assets" / "clips" / "durations.json"
            named = set()
            for f in sorted((HERE / "deck").glob("d*.js")):
                text = f.read_text(encoding="utf-8")
                named.update(re.findall(r'\bgif\(s,\s*"([A-Za-z0-9_]+)"', text))
                named.update(re.findall(r'/clips/([A-Za-z0-9_]+)\."', text))
            if durations.is_file():
                try:
                    known = json.loads(durations.read_text(encoding="utf-8"))
                    expected = len(named) if named else len(known)
                    for name in sorted(named - set(known)):
                        bad.append(f"{path.name}: the slides name the animation {name}, which has no length in assets/clips/durations.json")
                except (ValueError, TypeError):
                    expected = None
            for g, frames, seconds, loops in moving:
                print(f"  {PurePosixPath(g).name}: {frames} frames, {seconds:.1f} s a pass, loops: {'yes' if loops else 'no'}")
                if not loops:
                    bad.append(f"{path.name}: {g} is animated but does not loop")
                if g not in used:
                    bad.append(f"{path.name}: {g} is in the archive but on no slide")
            if expected is not None and len(distinct) != expected:
                bad.append(f"{path.name}: {len(distinct)} distinct animation(s), but the slide modules name {expected}")
            elif expected is None and len(distinct) < 9:
                bad.append(f"{path.name}: {len(distinct)} distinct animation(s), 9 are expected")
        elif moving:
            bad.append(f"{path.name}: the static deck holds {len(moving)} animated GIF(s)")
        return len(slides)


def main() -> int:
    args = [Path(a) for a in sys.argv[1:]]
    if not args:
        print(__doc__)
        return 2
    bad: list[str] = []
    n = check_deck(args[0], True, bad)
    if len(args) > 1:
        m = check_deck(args[1], False, bad)
        if m != n:
            bad.append(f"the static deck has {m} slides, the deck has {n}")
    if len(args) > 2:
        info = subprocess.run(["pdfinfo", str(args[2])], capture_output=True, text=True, check=False).stdout
        pages = re.search(r"^Pages:\s*(\d+)", info, re.M)
        tagged = re.search(r"^Tagged:\s*(\w+)", info, re.M)
        print(f"{args[2].name}: {pages.group(1) if pages else '?'} pages, tagged: {tagged.group(1) if tagged else '?'}")
        if not pages or int(pages.group(1)) != n:
            bad.append(f"the handout has {pages.group(1) if pages else '?'} pages for {n} slides")
        if not tagged or tagged.group(1) != "yes":
            bad.append("the handout is not a tagged PDF")
    for b in bad:
        print("FAIL  " + b)
    print("validation: " + ("failed" if bad else "passed"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
