#!/usr/bin/env python3
"""Tables and charts of the results chapter, written from the results files of the repository.

    python3 tools/results.py                    # writes figures/gen/*.tex and figures/data.tex
    python3 tools/results.py --expected hide    # runs without a results file get a blank table and a placeholder box
    python3 tools/results.py --preview DIR      # also writes DIR/charts.tex, one chart to a page
    python3 tools/results.py --status           # prints which run of each block is measured
    python3 tools/results.py --overwrite        # also replaces generated files that were edited by hand

Where a number comes from. A value is read from a results file under benchmarks/results/ that a
benchmark of the repository wrote in cluster mode. A run that has no such file yet is shown in one of
two ways. With --expected show (the default) its table and chart carry expected values from
data/results.json, and the page says so: the caption of each such table and chart starts with the
words "model-based benchmark results" under the table or chart (its entry in the list of tables or figures is the plain title), and a sentence that quotes
such a value says that the model predicts it. With --expected hide
the table is blank and the chart is a placeholder box that lists the steps of the run. A table is of
one kind as a whole: as soon as a run has written a file, every cell of its table comes from that
file, and a cell the file does not have stays empty.

The expected values are the output of a model of the two links and the four servers. They are no
results in the sense of the rules for results of the method chapter, and this script never writes
one of them without its mark. A results file that says "simulated", or that was written in local
mode, is refused.

Files edited by hand. The program records what it wrote in figures/gen/written.json. A generated file
that was changed afterwards belongs to the author: the program stops before it writes anything, lists
those files, and replaces them only with --overwrite. --status counts the marks in the files as they
are, and lists the files edited by hand whose caption no longer says "model-based results" while their
numbers are still those of the model.

The mark takes no room in a table or a plot: it is two words of the caption. Stars on the numbers, notes
under the tables and labels inside the plots were the first form of the mark and are no longer written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import statistics
import sys
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
THESIS = HERE.parent
ROOT = THESIS.parent
RESULTS = ROOT / "benchmarks" / "results"
GEN = THESIS / "figures" / "gen"

KB, MB = 1024, 1 << 20
STACKS = {"verbs": "Raw verbs", "fi-msg": "libfabric, connected endpoints",
          "fi-rxm": "libfabric, reliable-datagram endpoints (rxm)"}
RUN_OF = {"R1": "the link baselines (run R1)", "E1": "E1 (run R2)", "E2": "E2 (run R2)", "E3": "E3 (run R2)",
          "E4": "E4 (run R2)", "E5": "E5 (run R2)", "E6": "E6 (run R5)", "E7": "E7 (run R6)", "E8": "E8 (run R7)"}
# what a chart or table waits for; the keys of RUN_OF are the blocks that a results file can fill
WAIT_FOR = dict(RUN_OF,
                P="a record of the time in each step of the connector (no benchmark writes one yet)",
                ALL="the link baselines and E1, E2, E3, E6 and E8 (runs R1, R2, R5 and R7)",
                PAIRS="runs of one experiment on both pairs (R1 and R2 on both, R6 on servers 1 and 3)",
                SERVE="E7 on a GPU of each pair and E8 (runs R6 and R7; the protocol specifies E8 on the lab pair)",
                EFF="the link baselines, E1, E2, E3, E6 and E8 (runs R1, R2, R5 and R7)")
PREDICTION = "model-based benchmark results"  # compact caption provenance
NO_ESTIMATE = "not available"      # a cell of a table of expected values for which the model gives no value
NOT_RECORDED = "not recorded"      # a cell of a table of measured values that no record fills
FIXED_WORDS = ("reference", "no transfer")     # cells that hold a word by design, in every state but the blank one


# ----------------------------------------------------------------------------- numbers
def num(v: Optional[float], digits: int = 3) -> str:
    """A number for the text of the thesis: three significant digits, a comma for thousands."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    a = abs(v)
    if a >= 99.95:
        s = f"{v:,.0f}"
    elif a >= 9.995:
        s = f"{v:.1f}"
    elif a >= 0.9995:
        s = f"{v:.2f}"
    elif a >= 0.09995:
        s = f"{v:.2f}"
    else:
        s = f"{v:.{digits - 1}g}" if a else "0"
    return s.replace(",", "{,}")


def plain(v: Optional[float]) -> str:
    """The same number for alt text, without TeX braces."""
    return num(v).replace("{,}", ",")


def size_label(n: int) -> str:
    if n >= MB:
        return f"{n // MB} MB"
    if n >= KB:
        return f"{n // KB} KB"
    return f"{n} B"


# ----------------------------------------------------------------------------- where values come from
class Source:
    """Values of the transport runs by key, measured where a results file exists and expected otherwise."""

    def __init__(self, show_expected: bool = True, results: Path = RESULTS, expected: Optional[Path] = None,
                 hosts: Optional[Dict[str, int]] = None):
        self.show_expected = show_expected
        path = expected or THESIS / "data" / "results.json"
        doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        self.expected: Dict[str, Dict[str, List[float]]] = doc.get("cells", {})
        self.draws: int = int(doc.get("draws", 0))
        self.measured: Dict[str, Dict[str, float]] = {"lab": {}, "home": {}}
        self.files: Dict[str, List[str]] = {}          # block -> files that fed it
        self.refused: List[str] = []
        try:
            from results_measured import load_measured      # the readers of the benchmark records
        except ImportError:
            load_measured = None
        if load_measured is not None and results.exists():
            load_measured(self, results, hosts)

    def has(self, block: str) -> bool:
        """True when a results file exists for this block (R1, E1 ... E8)."""
        return bool(self.files.get(block))

    def state(self, block: str) -> str:
        return "measured" if self.has(block) else ("expected" if self.show_expected and self.expected else "blank")

    def get(self, block: str, tb: str, key: str) -> Optional[float]:
        if self.has(block):
            return self.measured[tb].get(key)
        if self.show_expected:
            v = self.expected.get(tb, {}).get(key)
            return None if v is None else v[0]
        return None

    def spread(self, tb: str, key: str) -> Optional[Tuple[float, float]]:
        v = self.expected.get(tb, {}).get(key)
        return None if v is None else (v[1], v[2])


# ----------------------------------------------------------------------------- TeX building blocks
def coords(pairs: Iterable[Tuple[object, Optional[float]]]) -> str:
    return " ".join(f"({x},{y:.6g})" for x, y in pairs if y is not None)


def labeled(text: str, state: str) -> str:
    """A caption of a table or chart of expected values says in its first words that the values are a prediction of
    the model. The short caption stays the plain title, so the lists of tables and figures hold titles only: the
    words stand where the numbers are, under the table or chart."""
    if state != "expected":
        return text
    m = re.match(r"(E\d): (.*)$", text, re.S)
    title = f"{m.group(1)}, {PREDICTION}: {m.group(2)}" if m else f"{PREDICTION.capitalize()}: {text}"
    return title


def has_label(tex: str) -> bool:
    """Whether the caption of a generated table or figure says that its values are predicted."""
    return bool(re.search(r"\\caption\[[^\n]*" + PREDICTION + ": ", tex, re.I))


def tag(state: str, at: str = "0.985,0.03", anchor: str = "south east", two_lines: bool = False) -> str:
    """Nothing is drawn inside a plot any more: a chart of expected values is named in its caption and in its alt
    text, and the plot area holds data only. The arguments stay so that the charts need no change."""
    return ""


# The look of a line is not written here. A chart names a style, and thesis-macros.tex defines the styles under
# "Lines of the charts", so that a document sets its own colors, marks and dash patterns.
#   series a ... series e   one line of a chart: its own color, mark and dash pattern
#   series ref              a reference line without marks (a bound, a limit, a mean)
#   hue a ... hue e         a solid line with filled marks, for a chart that draws each thing twice
#   hue a second ...        the second line of the same thing: the same color and mark, dashed, the mark hollow
LINE = {"a": "series a", "b": "series b", "c": "series c", "d": "series d", "e": "series e", "ref": "series ref"}
HUE = {"a": "hue a", "b": "hue b", "c": "hue c", "d": "hue d", "e": "hue e"}


def below(columns: int = 2, drop: float = 13.0) -> str:
    """A legend under the axis, where it cannot hide a mark; drop is its distance from the axis line in millimetres."""
    return (f"legend style={{at={{(0.5,0)}}, anchor=north, yshift=-{drop}mm, legend columns={columns}, "
            "/tikz/every even column/.append style={column sep=10pt}}")


def line(style: str, pts: str, extra: str = "") -> str:
    return f"\\addplot[{LINE[style]}{', ' + extra if extra else ''}] coordinates {{{pts}}};"


def hue_line(style: str, pts: str, second: bool = False, extra: str = "") -> str:
    """A line of a chart in which each thing has two lines: the first solid with filled marks, the second dashed
    with hollow marks in the same color and with the same mark."""
    opts = HUE[style] + (" second" if second else "") + (", " + extra if extra else "")
    return f"\\addplot[{opts}] coordinates {{{pts}}};"


class Chart:
    def __init__(self, name: str, label: str, short: str, caption: str, alt: str, body: str, state: str, block: str = "",
                 source: str = ""):
        self.name, self.label, self.short, self.caption, self.alt, self.body = name, label, short, caption, alt, body
        self.state, self.block, self.source = state, block, source
        self.lead = ""              # a paragraph that is printed before the figure and only when the figure is drawn
        self.take = ""              # for the slides: the one line to take from the chart, as plain text
        self.reading = ""           # a paragraph on the values of the chart, written to a file of its own (read-NAME.tex)

    def tikz(self) -> str:
        alt = " ".join(self.alt.split())
        if self.state == "expected":
            alt += " Source: testbed model; matching hardware run not recorded."
        return f"\\begin{{tikzpicture}}[diagram,\n    alt={{{alt}}}]\n{self.body}\n\\end{{tikzpicture}}"

    def figure(self) -> str:
        # The results file of a measured chart is listed in the appendix (table of files), no longer in the caption.
        lead = self.lead + "\n\n" if self.lead else ""
        return (f"{lead}\\begin{{figure}}[htbp]\n  \\centering\n  {self.tikz()}\n"
                f"  \\caption[{self.short}]{{{labeled(self.caption, self.state)}}}\n"
                f"  \\label{{{self.label}}}\n\\end{{figure}}\n")


def waiting(block: str, state: str, extra: str = "") -> str:
    """The note under a table. Only a blank table has one; a table of expected values is named in its caption."""
    if state == "blank":
        return f"\\par\\smallskip\\waiting{{results from {RUN_OF.get(block) or WAIT_FOR[block]}}}"
    return ""


def cap_words(state: str) -> str:
    return ""


# ----------------------------------------------------------------------------- charts of the transport runs
SIZES_E1 = (8, 64, 256, 1024, 4096, 16384, 65536)
SIZES_E2 = (4096, 65536, 262144, 1048576, 4194304, 16777216)
COLD = (("off", "none"), (262144, "256 KB"), (1048576, "1 MB"), (4194304, "4 MB"))
BLOBS = (4096, 65536, 1048576, 8388608, 33554432)
LENS = (128, 512, 1024, 2048, 4096)
HOME = "3to4"                      # the home pair is shown with server 3 as the client, as server 1 is on the lab pair


def chart_baseline(S: Source) -> Chart:
    st = S.state("R1")
    rows = [("Lab, TCP", "lab", "R1|lab|tcp"), ("Lab, Soft-RoCE, MTU 1500", "lab", "R1|lab|rxe1500"),
            ("Lab, Soft-RoCE, MTU 9000", "lab", "R1|lab|rxe9000"), ("Home, server 3 to 4", "home", "R1|home|3to4"),
            ("Home, server 4 to 3", "home", "R1|home|4to3")]
    bw = [(n, S.get("R1", tb, k + "|bw")) for n, tb, k in rows]
    lat = [(n, S.get("R1", tb, k + "|lat50")) for n, tb, k in rows]
    p99 = [(n, S.get("R1", tb, k + "|lat99")) for n, tb, k in rows]
    names = ",".join("{" + n + "}" for n, _, _ in rows)
    body = f"""  \\begin{{axis}}[thesis chart, name=bw, width=0.40\\linewidth, height=4.6cm, xbar, bar width=7pt,
      symbolic y coords={{{names}}}, ytick={{{names}}}, y dir=reverse, yticklabel style={{font=\\footnotesize, align=right, text width=4.5cm}},
      xmin=0, xmax=100, xlabel={{Bandwidth (Gb/s)}}, xmajorgrids, ymajorgrids=false, enlarge y limits=0.14,
      nodes near coords, nodes near coords style={{font=\\footnotesize, anchor=west}}, point meta=explicit symbolic]
    \\addplot[draw=dBlue, fill=dBlue!55] coordinates {{{" ".join(f"({v:.4g},{{{n}}}) [{num(v)}]" for n, v in bw if v is not None)}}};
  \\end{{axis}}
  \\begin{{semilogxaxis}}[thesis chart, at={{(bw.outer south east)}}, anchor=outer south west, width=0.40\\linewidth, height=4.6cm,
      symbolic y coords={{{names}}}, ytick=data, yticklabels={{}}, y dir=reverse, enlarge y limits=0.14,
      xmin=0.3, xmax=300, xlabel={{One-way latency (\\textmu s)}}, xmajorgrids, ymajorgrids=false,
      legend style={{at={{(0.5,1.04)}}, anchor=south, legend columns=2, /tikz/every even column/.append style={{column sep=10pt}}}}]
    \\addplot[only marks, mark=*, mark size=2.2pt, draw=dBlue, fill=dBlue] coordinates {{{" ".join(f"({v:.4g},{{{n}}})" for n, v in lat if v is not None)}}};
    \\addplot[only marks, mark=triangle*, mark size=2.6pt, draw=dOrange, fill=dOrange] coordinates {{{" ".join(f"({v:.4g},{{{n}}})" for n, v in p99 if v is not None)}}};
    \\legend{{Median, 99th percentile}}
  \\end{{semilogxaxis}}"""
    alt = ("Two charts side by side for five links. Left, horizontal bars of bandwidth in gigabits per second: "
           + "; ".join(f"{n} {plain(v)}" for n, v in bw if v is not None)
           + ". Right, one-way latency of a small message in microseconds on a logarithmic axis, median and 99th percentile: "
           + "; ".join(f"{n} {plain(a)} and {plain(b)}" for (n, a), (_, b) in zip(lat, p99) if a is not None) + ".")
    return Chart("baseline", "fig:baseline", "Link baselines of both pairs",
                 "Link baselines of both pairs: bandwidth of a stream of large writes, and one-way latency of a small write.",
                 alt, body, st, "R1")


def chart_e1(S: Source) -> Chart:
    st = S.state("E1")
    series = [("a", "lab", "1to2", "verbs", "Raw verbs, lab pair"), ("b", "lab", "1to2", "fi-msg", "libfabric connected, lab pair"),
              ("c", "lab", "1to2", "fi-rxm", "libfabric rxm, lab pair"), ("d", "home", HOME, "verbs", "Raw verbs, home pair"),
              ("e", "home", HOME, "fi-msg", "libfabric connected, home pair")]
    plots, words = [], []
    for sty, tb, dn, stack, name in series:
        pts = [(s, S.get("E1", tb, f"E1|{dn}|{stack}|{s}|p50")) for s in SIZES_E1]
        if any(v is not None for _, v in pts):
            plots.append(line(sty, coords(pts)) + f"\n    \\addlegendentry{{{name}}}")
            words.append(f"{name}: " + ", ".join(plain(v) for _, v in pts if v is not None))
    body = f"""  \\begin{{loglogaxis}}[thesis chart, height=5.2cm, xlabel={{Message size}}, ylabel={{Median one-way latency (\\textmu s)}},
      xtick={{{",".join(str(s) for s in SIZES_E1)}}}, xticklabels={{{",".join(size_label(s) for s in SIZES_E1)}}},
      ymin=0.5, ymax=200, {below(2)}]
    {chr(10).join("    " + p for p in plots).strip()}
    {tag(st, "0.015,0.97", "north west")}
  \\end{{loglogaxis}}"""
    alt = ("Line chart with both axes logarithmic: median one-way latency in microseconds against message size, for "
           + ", ".join(size_label(s) for s in SIZES_E1) + ". " + ". ".join(words) + ".")
    return Chart("e1", "fig:e1", "E1: Latency against message size for each stack",
                 "E1: Median one-way latency of a write against its size, for each stack on both pairs.", alt, body, st, "E1")


def chart_e2(S: Source) -> Chart:
    st = S.state("E2")
    series = [("a", "lab", "1to2", "verbs", "poll", "Raw verbs, lab pair"), ("b", "lab", "1to2", "fi-msg", "wait", "libfabric connected, blocking wait, lab pair"),
              ("d", "home", HOME, "verbs", "poll", "Raw verbs, home pair"), ("e", "home", HOME, "fi-msg", "wait", "libfabric connected, blocking wait, home pair")]
    plots, words = [], []
    for sty, tb, dn, stack, wait, name in series:
        pts = [(s, S.get("E2", tb, f"E2|{dn}|{stack}|{wait}|{s}|MBps")) for s in SIZES_E2]
        if any(v is not None for _, v in pts):
            plots.append(line(sty, coords(pts)) + f"\n    \\addlegendentry{{{name}}}")
            words.append(f"{name}: " + ", ".join(plain(v) for _, v in pts if v is not None))
    body = f"""  \\begin{{loglogaxis}}[thesis chart, height=5.0cm, xlabel={{Write size}}, ylabel={{Throughput (MB/s)}},
      xtick={{{",".join(str(s) for s in SIZES_E2)}}}, xticklabels={{{",".join(size_label(s) for s in SIZES_E2)}}},
      ymin=300, ymax=20000, {below(2)}]
    \\addplot[{LINE["ref"]}, forget plot] coordinates {{(4096,1225) (16777216,1225)}};
    \\addplot[{LINE["ref"]}, forget plot] coordinates {{(4096,7500) (16777216,7500)}};
    \\node[small text, anchor=south east] at (axis cs:16777216,1300) {{payload rate of a 10 Gb/s link}};
    \\node[small text, anchor=north east] at (axis cs:16777216,6700) {{limit of the eight-lane slot of the home pair, 60 Gb/s}};
    {chr(10).join("    " + p for p in plots).strip()}
    {tag(st, "0.985,0.03")}
  \\end{{loglogaxis}}"""
    alt = ("Line chart with both axes logarithmic: throughput of bulk writes in megabytes per second against write size, for "
           + ", ".join(size_label(s) for s in SIZES_E2) + ", with 16 writes in flight. Two thin gray reference lines without marks give the payload "
           "rate of a 10 gigabit link, 1,225, and the limit of the eight-lane slot of the home pair, 7,500. " + ". ".join(words) + ".")
    return Chart("e2", "fig:e2", "E2: Bandwidth of bulk writes against write size",
                 "E2: Throughput of bulk writes against write size with 16 writes in flight. The thin gray lines without marks "
                 "are the payload rates of \\cref{tab:bounds}.", alt, body, st, "E2")


def chart_e3(S: Source) -> Chart:
    st = S.state("E3")
    series = [("b", "fi-msg", "1ep", "One endpoint, libfabric"), ("a", "fi-msg", "2ep", "Two endpoints, libfabric"),
              ("c", "verbs", "2ep", "Two queue pairs, raw verbs")]
    xs = ",".join("{" + n + "}" for _, n in COLD)

    def lines(tb: str, dn: str, legend: bool) -> Tuple[List[str], List[str]]:
        plots, words = [], []
        for sty, stack, ep, name in series:
            pts = [("{" + n + "}", S.get("E3", tb, f"E3|{dn}|{stack}|{ep}|64|{c}|p99")) for c, n in COLD]
            if any(v is not None for _, v in pts):
                plots.append(line(sty, coords(pts)) + (f"\n    \\addlegendentry{{{name}}}" if legend else ""))
                words.append(f"{name.lower()}: " + ", ".join(plain(v) for _, v in pts if v is not None))
        return plots, words

    def axis(plots: List[str], title: str, opts: str, width: str, mark: bool) -> str:
        return f"""  \\begin{{semilogyaxis}}[thesis chart, {opts}, width={width}, height=5.6cm,
      title={{{title}}}, title style={{font=\\small}}, symbolic x coords={{{xs}}}, xtick=data, xlabel={{Size of the cold writes}},
      ymin=1, ymax=100000, enlarge x limits=0.12]
    {chr(10).join("    " + p for p in plots).strip()}
    {tag(st, "0.03,0.97", "north west") if mark else ""}
  \\end{{semilogyaxis}}"""

    pa, wa = lines("lab", "1to2", True)
    pb, wb = lines("home", HOME, False)
    ylabel = "ylabel={Hot 99th percentile (\\textmu s)}"
    if pb:                              # both pairs have values: two panels with one vertical axis
        left = ("name=left, " + ylabel + ", legend style={at={(0.96,0)}, anchor=north, yshift=-13mm, legend columns=3, "
                "/tikz/every even column/.append style={column sep=10pt}}")
        body = (axis(pa, "Lab pair, Soft-RoCE", left, "0.44\\linewidth", False) + "\n"
                + axis(pb, "Home pair, RoCEv2", "at={(left.south east)}, anchor=south west, xshift=7mm, yticklabels={}",
                       "0.44\\linewidth", True))
        alt = ("Two line charts with a shared logarithmic vertical axis: the 99th percentile of the round trip of 64-byte hot writes "
               "in microseconds, against the size of the cold writes that stream beside them: none, 256 KB, 1 MB and 4 MB. "
               "Lab pair, Soft-RoCE: " + "; ".join(wa) + ". Home pair, RoCEv2: " + "; ".join(wb) + ".")
        where = ""
    else:                               # the run of the home pair has no values yet: the lab pair alone
        body = axis(pa, "Lab pair, Soft-RoCE", ylabel + ", " + below(3), "0.62\\linewidth", True)
        alt = ("Line chart with a logarithmic vertical axis: the 99th percentile of the round trip of 64-byte hot writes in "
               "microseconds on the lab pair, against the size of the cold writes that stream beside them: none, 256 KB, 1 MB "
               "and 4 MB. " + "; ".join(wa) + ".")
        where = " on the lab pair"
    return Chart("e3", "fig:e3", "E3: Hot tail latency with one and two endpoints",
                 f"E3: The 99th percentile of the 64-byte hot round trip{where} against the size of the cold writes, with both "
                 "classes on one endpoint and with one endpoint for each class. The libfabric endpoints are connected endpoints.",
                 alt, body, st, "E3")


E4_ROWS = (("MSG/MSG (RC/RC)", "Connected endpoints for both classes"), ("RDM/RDM", "Reliable-datagram endpoints for both classes"),
           ("hot RDM + cold MSG", "Reliable-datagram hot, connected cold"), ("RDM/RDM, hot fi_cntr", "Hot completions through a counter"),
           ("MSG/MSG, cold wait obj", "Cold completions through a blocking wait"), ("MSG single EP (baseline)", "One endpoint for both classes (baseline)"))


def chart_e4(S: Source) -> Chart:
    st = S.state("E4")
    names = ",".join("{" + n + "}" for _, n in E4_ROWS)
    off = [(n, S.get("E4", "lab", f"E4|1to2|{k}|off|p99")) for k, n in E4_ROWS]
    on = [(n, S.get("E4", "lab", f"E4|1to2|{k}|on|p99")) for k, n in E4_ROWS]
    body = f"""  \\begin{{semilogxaxis}}[thesis chart, width=0.46\\linewidth, height=4.8cm,
      symbolic y coords={{{names}}}, ytick={{{names}}}, y dir=reverse,
      yticklabel style={{font=\\footnotesize, align=right, text width=7.6cm, execute at begin node={{\\hyphenpenalty=10000 \\exhyphenpenalty=10000 }}}},
      xmin=10, xmax=100000, xlabel={{Hot 99th percentile (\\textmu s)}}, xmajorgrids, ymajorgrids=false, enlarge y limits=0.12,
      legend style={{at={{(0.5,1.04)}}, anchor=south, legend columns=2, /tikz/every even column/.append style={{column sep=10pt}}}}]
    \\addplot[only marks, mark=o, mark size=3.6pt, draw=dInk, line width=0.8pt] coordinates {{{" ".join(f"({v:.4g},{{{n}}})" for n, v in off if v is not None)}}};
    \\addplot[only marks, mark=*, mark size=1.9pt, draw=dOrange, fill=dOrange] coordinates {{{" ".join(f"({v:.4g},{{{n}}})" for n, v in on if v is not None)}}};
    \\legend{{No cold stream, Under 1 MiB cold writes}}
    {tag(st, "0.985,0.97", "north east")}
  \\end{{semilogxaxis}}"""
    alt = ("Dot chart with a logarithmic horizontal axis: the 99th percentile of the 64-byte hot round trip in microseconds on the "
           "lab pair for six configurations of the pool, without a cold stream and under a stream of 1 MiB cold writes. "
           + "; ".join(f"{n}: {plain(a)} and {plain(b)}" for (n, a), (_, b) in zip(off, on) if a is not None) + ".")
    return Chart("e4", "fig:e4", "E4: Hot tail latency under load for six libfabric configurations",
                 "E4: The 99th percentile of the 64-byte hot round trip on the lab pair for six configurations of the pool, "
                 "without a cold stream and under one.", alt, body, st, "E4")


E5_ROWS = (("cq", "Completion with immediate data"), ("flag", "Flag in the payload"), ("sentinel", "Sentinel write"),
           ("read", "Write, then read"))


def chart_e5(S: Source) -> Chart:
    st = S.state("E5")
    names = ",".join("{" + n + "}" for _, n in E5_ROWS)

    def marks(tb: str, dn: str, q: str) -> List[Tuple[str, Optional[float]]]:
        return [(n, S.get("E5", tb, f"E5|{dn}|fi-msg|{k}|64|{q}")) for k, n in E5_ROWS]

    def pts(v: List[Tuple[str, Optional[float]]]) -> str:
        return " ".join(f"({x:.4g},{{{n}}})" for n, x in v if x is not None)
    lab50, lab99, home50, home99 = marks("lab", "1to2", "p50"), marks("lab", "1to2", "p99"), marks("home", HOME, "p50"), marks("home", HOME, "p99")
    body = f"""  \\begin{{semilogxaxis}}[thesis chart, width=0.60\\linewidth, height=4.2cm,
      symbolic y coords={{{names}}}, ytick={{{names}}}, y dir=reverse,
      yticklabel style={{font=\\footnotesize, align=right, text width=5.4cm, execute at begin node={{\\hyphenpenalty=10000 \\exhyphenpenalty=10000 }}}},
      xmin=0.5, xmax=300, xlabel={{One-way latency of a 64-byte write (\\textmu s)}}, xmajorgrids, ymajorgrids=false, enlarge y limits=0.16,
      legend style={{at={{(0.5,1.04)}}, anchor=south, legend columns=4, /tikz/every even column/.append style={{column sep=8pt}}}}]
    \\addplot[only marks, mark=*, mark size=2.4pt, draw=dBlue, fill=dBlue] coordinates {{{pts(lab50)}}};
    \\addplot[only marks, mark=o, mark size=2.4pt, draw=dBlue, line width=0.8pt] coordinates {{{pts(lab99)}}};
    \\addplot[only marks, mark=square*, mark size=2.2pt, draw=dOrange, fill=dOrange] coordinates {{{pts(home50)}}};
    \\addplot[only marks, mark=square, mark size=2.2pt, draw=dOrange, line width=0.8pt] coordinates {{{pts(home99)}}};
    \\legend{{{{Lab, median}}, {{Lab, 99th}}, {{Home, median}}, {{Home, 99th}}}}
    {tag(st, "0.5,0.5", "center")}
  \\end{{semilogxaxis}}"""
    alt = ("Dot chart with a logarithmic horizontal axis: one-way latency of a 64-byte write in microseconds for four completion "
           "signals on libfabric connected endpoints, median and 99th percentile, on the lab pair and on the home pair. "
           + "; ".join(f"{n}: lab {plain(a)} and {plain(b)}, home {plain(c)} and {plain(d)}"
                       for (n, a), (_, b), (_, c), (_, d) in zip(lab50, lab99, home50, home99) if a is not None) + ".")
    return Chart("e5", "fig:e5", "E5: Latency for four completion signals",
                 "E5: One-way latency of a 64-byte write for four completion signals on connected endpoints of libfabric.",
                 alt, body, st, "E5")


def chart_e6(S: Source) -> Chart:
    st = S.state("E6")
    series = [("a", "verbs", "Blob channel, libfabric verbs provider"), ("c", "fabric-tcp", "Blob channel, libfabric TCP provider"),
              ("b", "tcp", "Plain TCP channel")]
    plots, words = [], []
    for sty, k, name in series:
        pts = [(s, S.get("E6", "lab", f"E6|{k}|{s}|ms")) for s in BLOBS]
        if any(v is not None for _, v in pts):
            plots.append(line(sty, coords(pts)) + f"\n    \\addlegendentry{{{name}}}")
            words.append(f"{name}: " + ", ".join(plain(v) for _, v in pts if v is not None))
    wire = [(s, (s + math.ceil(s / 4096) * 82) * 8 / 10e9 * 1e3) for s in BLOBS]
    body = f"""  \\begin{{loglogaxis}}[thesis chart, height=5.2cm, xlabel={{Blob size}}, ylabel={{Time for one blob (ms)}},
      xtick={{{",".join(str(s) for s in BLOBS)}}}, xticklabels={{4 KiB, 64 KiB, 1 MiB, 8 MiB, 32 MiB}},
      ymin=0.002, ymax=100, {below(2)}]
    {chr(10).join("    " + p for p in plots).strip()}
    \\addplot[{LINE["ref"]}] coordinates {{{coords(wire)}}};
    \\addlegendentry{{Wire time at 10 Gb/s}}
    {tag(st, "0.015,0.97", "north west")}
  \\end{{loglogaxis}}"""
    alt = ("Line chart with both axes logarithmic: time to move one blob between server 1 and server 2 in milliseconds against "
           "blob size, for 4 KiB, 64 KiB, 1 MiB, 8 MiB and 32 MiB. " + ". ".join(words)
           + ". A thin gray line without marks gives the wire time at 10 gigabits per second: " + ", ".join(plain(v) for _, v in wire) + ".")
    return Chart("e6", "fig:e6", "E6: Time to move one blob over the blob channel and over TCP",
                 "E6: Median time to move one blob between server 1 and server 2 against its size, with the wire time of "
                 "\\cref{tab:bounds} as the lower bound.", alt, body, st, "E6")


E7_ROWS = (("single", "Single instance"), ("raw", "Split, connector, raw codec"), ("quant", "Split, connector, quantizer codec"),
           ("nixl", "Split, NIXL connector"))
E7_SERVER = ("lab", "server1")


def chart_e7(S: Source) -> Chart:
    st = S.state("E7")
    tb, srv = E7_SERVER
    sty = {"single": "e", "raw": "a", "quant": "b", "nixl": "c"}
    plots, words = [], []
    for k, name in E7_ROWS:
        pts = [(n, S.get("E7", tb, f"E7|{srv}|{k}|{n}")) for n in LENS]
        if any(v is not None for _, v in pts):
            plots.append(line(sty[k], coords(pts)) + f"\n    \\addlegendentry{{{name}}}")
            words.append(f"{name}: " + ", ".join(plain(v) for _, v in pts if v is not None))
    body = f"""  \\begin{{loglogaxis}}[thesis chart, height=5.2cm, xlabel={{Prompt length (tokens)}}, ylabel={{Time to first token (ms)}},
      xtick={{{",".join(str(n) for n in LENS)}}}, xticklabels={{128, 512, {{1,024}}, {{2,048}}, {{4,096}}}},
      ymin=10, ymax=200000, {below(2)}]
    {chr(10).join("    " + p for p in plots).strip()}
    {tag(st, "0.985,0.03")}
  \\end{{loglogaxis}}"""
    alt = ("Line chart with both axes logarithmic: time to first token in milliseconds on one GPU against prompt length, for 128, "
           "512, 1,024, 2,048 and 4,096 tokens. " + ". ".join(words) + ".")
    return Chart("e7", "fig:e7", "E7: Split serving on a single GPU against a single instance",
                 "E7: Time to first token on one GPU against prompt length, for one instance and for a prefill and a decode "
                 "instance joined by a connector.", alt, body, st, "E7")


E8_ROWS = (("single", "One machine, no transfer", "e"), ("verbs", "Connector over libfabric verbs", "a"),
           ("tcp", "Connector over TCP", "b"), ("nixl-ucx", "NIXL connector, UCX back end", "c"),
           ("nixl-fi", "NIXL connector, libfabric back end", "d"))


def chart_e8(S: Source) -> Chart:
    st = S.state("E8")
    plots, words = [], []
    for k, name, sty in E8_ROWS:
        pts = [(n, S.get("E8", "lab", f"E8|1to2|{k}|{n}")) for n in LENS]
        if any(v is not None for _, v in pts):
            plots.append(line(sty, coords(pts)) + f"\n    \\addlegendentry{{{name}}}")
            words.append(f"{name}: " + ", ".join(plain(v) for _, v in pts if v is not None))
    body = f"""  \\begin{{loglogaxis}}[thesis chart, height=5.6cm, xlabel={{Prompt length (tokens)}}, ylabel={{Median time to first token (ms)}},
      xtick={{{",".join(str(n) for n in LENS)}}}, xticklabels={{128, 512, {{1,024}}, {{2,048}}, {{4,096}}}},
      ymin=10, ymax=1000, {below(2)}]
    {chr(10).join("    " + p for p in plots).strip()}
    {tag(st, "0.015,0.97", "north west")}
  \\end{{loglogaxis}}"""
    alt = ("Line chart with both axes logarithmic: median time to first token in milliseconds against prompt length, for 128, 512, "
           "1,024, 2,048 and 4,096 tokens, with prefill on server 1 and decode on server 2. " + ". ".join(words) + ".")
    return Chart("e8", "fig:e8-setups", "E8: Time to first token against prompt length for five setups",
                 "E8: Median time to first token against prompt length for five setups, prefill on server 1 and decode on "
                 "server 2.", alt, body, st, "E8")


def chart_e8_terms(S: Source) -> Chart:
    st = S.state("E8")
    terms = (("prefill", "Prefill", "dBlue", "north east lines"), ("transfer", "Cache transfer", "dOrange", "crosshatch dots"),
             ("first_decode", "First decode step", "dGreen", "horizontal lines"))
    xs = ",".join(str(n) for n in LENS)
    plots, words = [], []
    for k, name, col, pat in terms:
        pts = [(n, S.get("E8", "lab", f"E8|1to2|verbs|{n}|{k}")) for n in LENS]
        plots.append(f"\\addplot[draw={col}, fill={col}!30, postaction={{pattern={pat}, pattern color={col}}}] coordinates {{{coords(pts)}}};"
                     f"\n    \\addlegendentry{{{name}}}")
        words.append(f"{name}: " + ", ".join(plain(v) for _, v in pts if v is not None))
    floor = [(n, n * 80 * 1024 * 8 * (1 + 82 / 4096) / 10e9 * 1e3) for n in LENS]
    body = f"""  \\begin{{axis}}[thesis chart, height=5.6cm, ybar stacked, bar width=16pt, symbolic x coords={{{xs}}}, xtick=data,
      xticklabels={{128, 512, {{1,024}}, {{2,048}}, {{4,096}}}}, xlabel={{Prompt length (tokens)}}, ylabel={{Time (ms)}},
      ymin=0, enlarge x limits=0.14, {below(4)}]
    {chr(10).join("    " + p for p in plots).strip()}
    \\addplot[only marks, mark=-, mark size=11pt, line width=1.4pt, draw=dInk, stack plots=false] coordinates {{{coords(floor)}}};
    \\addlegendentry{{Wire time of the cache at 10 Gb/s}}
    {tag(st, "0.015,0.97", "north west")}
  \\end{{axis}}"""
    alt = ("Stacked bar chart of the three terms of the time to first token in milliseconds for the connector over libfabric verbs, "
           "by prompt length: 128, 512, 1,024, 2,048 and 4,096 tokens. " + ". ".join(words)
           + ". A black bar across each column marks the wire time of the cache at 10 gigabits per second: "
           + ", ".join(plain(v) for _, v in floor) + ".")
    return Chart("e8terms", "fig:e8-terms", "E8: The three terms of the time to first token",
                 "E8: The three terms of \\cref{eq:ttft} for the connector over libfabric verbs, by prompt length. The black "
                 "bar is the wire time of the cache (\\cref{tab:bounds}). The connector sends during the prefill pass, so the bar "
                 "is read against the whole column.", alt, body, st, "E8")


# The nine steps of the connector path in the order of the code, and where each runs: 0 inside the forward pass of the
# prefill server, 1 in the sender and receiver threads beside that pass, 2 in the request on the decode server.
PATH_STEPS = (("gather", "Gather blocks on the GPU", 0), ("copy_out", "Copy to host memory", 0), ("pack", "Pack", 0),
              ("stage", "Copy into a staging slot", 1), ("wire", "On the wire", 1), ("consume", "Copy out of the receive slot", 1),
              ("finalize", "Assemble the blob", 1), ("unpack", "Unpack", 2), ("scatter", "Copy into the GPU", 2))
PATH_GROUPS = ("In the forward pass", "Beside the forward pass", "In the decode request")


def chart_path(S: Source) -> Chart:
    """Where the time of one transfer goes: the nine steps of the connector path at 4,096 tokens.

    No benchmark of the repository records these steps, so the chart has no measured form yet: it is drawn from the
    expected values with their mark, or not at all.
    """
    st = S.state("P")
    names = ",".join("{" + n + "}" for _, n, _ in PATH_STEPS)
    col = ("dBlue", "dGray", "dOrange")
    pat = ("north east lines", "dots", "north west lines")

    def value(tb: str, dn: str, k: str) -> Optional[float]:
        return S.get("P", tb, f"P|{dn}|granite-3.3-2b|4096|{k}")

    def panel(tb: str, dn: str, title: str, first: bool) -> Tuple[str, str]:
        vals = [(n, value(tb, dn, k), g) for k, n, g in PATH_STEPS]
        plots = []
        for g in (0, 1, 2):
            pts = " ".join(f"({v:.4g},{{{n}}}) [{num(v)}]" for n, v, gg in vals if gg == g and v is not None)
            plots.append(f"\\addplot[draw={col[g]}, fill={col[g]}!30, postaction={{pattern={pat[g]}, pattern color={col[g]}}}] coordinates {{{pts}}};"
                         + (f"\n    \\addlegendentry{{{PATH_GROUPS[g]}}}" if first else ""))
        opts = ("name=left, yticklabel style={font=\\footnotesize, align=right, text width=4.6cm}, "
                "legend style={at={(0.62,0)}, anchor=north, yshift=-13mm, legend columns=4, /tikz/every even column/.append style={column sep=8pt}}"
                if first else "at={(left.south east)}, anchor=south west, xshift=6mm")
        ax = f"""  \\begin{{axis}}[thesis chart, {opts}, width=0.34\\linewidth, height=5.8cm, xbar, bar shift=0pt, bar width=6pt,
      title={{{title}}}, title style={{font=\\small}}, symbolic y coords={{{names}}}, ytick={{{names}}}, {"" if first else "yticklabel=\\empty, "}y dir=reverse,
      xmin=0, xmax=380, xlabel={{Time for 40 layers (ms)}}, xmajorgrids, ymajorgrids=false, enlarge y limits=0.08,
      nodes near coords, nodes near coords style={{font=\\footnotesize, anchor=west, text=dInk}}, point meta=explicit symbolic]
    {chr(10).join("    " + p for p in plots).strip()}
    {"" if first else tag(st, two_lines=True)}
  \\end{{axis}}"""
        return ax, f"{title}: " + "; ".join(f"{n.lower()} {plain(v)}" for n, v, _ in vals if v is not None)

    a, wa = panel("lab", "1to2", "Lab pair", True)
    b, wb = panel("home", HOME, "Home pair", False)
    alt = ("Two horizontal bar charts of the time in milliseconds that the nine steps of the connector path take for the 40 layers "
           "of a 4,096-token prompt of Granite 3.3 2B, in the order of the path. The first three steps run in the forward pass of "
           "the prefill server, the next four beside it, and the last two in the request on the decode server. "
           + wa + ". " + wb + ".")
    c = Chart("path", "fig:path", "Time in each step of the connector path",
              "The time in each step of the connector path for a 4,096-token prompt, summed over the 40 layers of Granite 3.3 2B, "
              "from server 1 to server 2 and from server 3 to server 4. The first three steps run inside the forward pass of the "
              "prefill server, the next four in the sender and receiver threads beside it, and the last two on the decode "
              "server.", alt, a + "\n" + b, st, "P")

    def part(tb: str, dn: str, g: int) -> Optional[str]:
        v = [value(tb, dn, k) for k, _, gg in PATH_STEPS if gg == g]
        return None if any(x is None for x in v) else num(sum(v))

    need = [part("lab", "1to2", 0), part("lab", "1to2", 2), part("home", HOME, 0), part("home", HOME, 2)]
    wire = value("lab", "1to2", "wire")
    if st == "expected" and all(need) and wire:
        c.lead = ("\\Cref{fig:path} follows the cache of one 4,096-token prompt through the nine steps of the connector path. No "
                  "matching benchmark record supplies these step timings, so the figure gives model-based results. "
                  f"In the model, the three steps inside the forward pass take {need[0]} ms on the lab pair and the two steps of "
                  f"the decode request {need[1]} ms, and on the home pair they take {need[2]} and {need[3]} ms. The four steps "
                  f"between them run beside the forward pass. The wire time of {num(wire)} ms on the lab pair therefore "
                  "lengthens the time to first token only when the link carries the cache more slowly than the prefill server "
                  "produces it.")
    return c


def _stock(tb: str, dn: str, q: str) -> str:
    """The key of the stock tool's value for a link: perftest on the device that the runs use."""
    return f"R1|lab|rxe9000|{q}" if tb == "lab" else f"R1|home|{dn}|{q}"


def _blob(tb: str, dn: str, kind: str) -> str:
    return f"E6|{kind}|33554432|ms" if tb == "lab" else f"E6|{dn}|{kind}|33554432|ms"


# What the summary chart compares. Each row: the label, the ratio cell of the expected values, whether a lower value is
# better, the value of this work and the value it is compared with as (block, key), a scale for the units, and the pairs
# that the thesis runs it on.
SUMMARY_ROWS = (
    ("Small write: our pool on libfabric against perftest", "lat|fi-msg-over-stock", True,
     ("E1", lambda tb, dn: f"E1|{dn}|fi-msg|64|p50"), ("R1", lambda tb, dn: _stock(tb, dn, "lat50")), 1.0, ("lab", "home")),
    ("Bulk rate: our pool on libfabric against perftest", "bw|fi-msg-over-stock", False,
     ("E2", lambda tb, dn: f"E2|{dn}|fi-msg|poll|1048576|MBps"), ("R1", lambda tb, dn: _stock(tb, dn, "bw")), 125.0, ("lab", "home")),
    ("Hot tail under bulk writes: two endpoints against one", "hol|fi-msg|two-over-one", True,
     ("E3", lambda tb, dn: f"E3|{dn}|fi-msg|2ep|64|1048576|p99"), ("E3", lambda tb, dn: f"E3|{dn}|fi-msg|1ep|64|1048576|p99"), 1.0,
     ("lab", "home")),
    ("Bulk rate in that test: two endpoints against one", "hol|fi-msg|cold-two-over-one", False,
     ("E3", lambda tb, dn: f"E3|{dn}|fi-msg|2ep|64|1048576|MBps"), ("E3", lambda tb, dn: f"E3|{dn}|fi-msg|1ep|64|1048576|MBps"), 1.0,
     ("lab", "home")),
    ("32 MiB blob: our blob channel against plain TCP", "blob|33554432|verbs-over-tcp", True,
     ("E6", lambda tb, dn: _blob(tb, dn, "verbs")), ("E6", lambda tb, dn: _blob(tb, dn, "tcp")), 1.0, ("lab",)),
    ("First token: split against one machine", "ttft|4096|verbs-over-single", True,
     ("E8", lambda tb, dn: f"E8|{dn}|verbs|4096"), ("E8", lambda tb, dn: f"E8|{dn}|single|4096"), 1.0, ("lab",)),
    ("First token: our connector against NIXL", "ttft|4096|verbs-over-nixl", True,
     ("E8", lambda tb, dn: f"E8|{dn}|verbs|4096"), ("E8", lambda tb, dn: f"E8|{dn}|nixl-ucx|4096"), 1.0, ("lab",)),
    ("First token: our connector on verbs against on TCP", "ttft|4096|verbs-over-tcp", True,
     ("E8", lambda tb, dn: f"E8|{dn}|verbs|4096"), ("E8", lambda tb, dn: f"E8|{dn}|tcp|4096"), 1.0, ("lab",)),
)
SUMMARY_BLOCKS = ("R1", "E1", "E2", "E3", "E6", "E8")


def summary_rows(S: Source) -> Tuple[str, List[tuple]]:
    """The state of the summary chart and the comparisons it shows.

    As soon as one comparison has both of its runs, the chart shows the measured comparisons and no others, so that it
    never holds an expected value beside a table of measured ones. Before that it shows every comparison as expected.
    """
    got = [r for r in SUMMARY_ROWS if S.has(r[3][0]) and S.has(r[4][0])]
    if got:
        return "measured", got
    if S.show_expected and S.expected:
        return "expected", list(SUMMARY_ROWS)
    return "blank", []


def summary_state(S: Source) -> str:
    return summary_rows(S)[0]


def summary_ratio(S: Source, st: str, row: tuple, tb: str, dn: str) -> Optional[Tuple[float, Optional[float], Optional[float]]]:
    """(factor by which this work is ahead, low end, high end); a factor below 1 is this work behind.

    The factor is the ratio of the two values that the tables show, so that a reader who divides them gets the number of
    the chart and of the text. For expected values the ends are the 10th and 90th percentile of the ratio over the draws.
    """
    _, xkey, low, (bn, fn), (bd, fd), scale, _ = row
    if st == "blank":
        return None
    cells = S.measured[tb] if st == "measured" else {k: v[0] for k, v in S.expected.get(tb, {}).items()}
    n, d = cells.get(fn(tb, dn)), cells.get(fd(tb, dn))
    x = S.expected.get(tb, {}).get(f"X|{dn}|{xkey}") if st == "expected" else None
    if n and d:
        r = n / (d * scale)
    elif x:
        r = x[0]
    else:
        return None
    mid = 1 / r if low else r
    if x is None:
        return mid, None, None
    lo, hi = (1 / x[2], 1 / x[1]) if low else (x[1], x[2])
    return mid, min(lo, mid), max(hi, mid)


def impact_reading(S: Source) -> str:
    """A paragraph that reads the expected values together. The author writes its successor from the measured values."""
    st = summary_state(S)
    if st != "expected":
        return "% Written by the author from the measured values once the runs are recorded.\n"
    star = ""

    def ahead(i: int, tb: str, dn: str) -> Optional[float]:
        got = summary_ratio(S, st, SUMMARY_ROWS[i], tb, dn)
        return None if got is None else got[0]

    def ex(tb: str, key: str) -> Optional[float]:
        v = S.expected.get(tb, {}).get(key)
        return None if v is None else v[0]

    hol_lab, hol_home = ahead(2, "lab", "1to2"), ahead(2, "home", HOME)
    blob, single, tcp = ahead(4, "lab", "1to2"), ahead(5, "lab", "1to2"), ahead(7, "lab", "1to2")
    fi = [(ex(tb, f"E1|{dn}|fi-msg|64|p50"), ex(tb, f"E1|{dn}|verbs|64|p50")) for tb, dn in (("lab", "1to2"), ("home", HOME))]
    if None in (hol_lab, hol_home, blob, single, tcp) or any(not a or not b for a, b in fi):
        return "% The expected values do not hold every number of this paragraph.\n"
    every = [ahead(i, "lab", "1to2") for i in range(len(SUMMARY_ROWS))]
    largest = max((abs(math.log10(v)), i) for i, v in enumerate(every) if v)[1] == 2
    pct = [100 * (a / b - 1) for a, b in fi]

    def percent(v: float) -> str:                       # a share in the text: whole numbers from 10 on, one decimal below
        return f"{abs(v):.0f}" if abs(v) >= 9.95 else f"{abs(v):.1f}"
    longer = 100 * (1 / blob - 1)
    diff = 100 * abs(1 / tcp - 1)
    waited = ex("lab", "E8|1to2|verbs|4096|waited")
    out = []
    if largest:
        out.append("Read together, the model-based results place the largest effect of the middleware in the order of messages.")
    out.append(f"In the model, the portable interface {'adds' if pct[0] >= 0 else 'saves'} {percent(pct[0])}{star} percent "
               f"{'to' if pct[0] >= 0 else 'of'} the median of a small write on the lab pair and "
               f"{'adds' if pct[1] >= 0 else 'saves'} {percent(pct[1])}{star} percent on the home pair, and the blob channel takes "
               f"{percent(longer)}{star} percent {'longer' if longer >= 0 else 'less'} than a plain TCP stream for a 32 MiB blob.")
    last = ("For the first token of a 4,096-token prompt, the model puts the connector on verbs and on TCP "
            + ("level" if diff < 0.5 else f"{percent(diff)}{star} percent apart"))
    if waited is not None and waited < 1.0:
        last += ", because the link of the lab pair carries the cache as fast as server 1 produces it"
    out.append(last + ".")
    out.append("Matching controlled runs are needed to establish whether these comparisons hold empirically.")
    return " ".join(out) + "\n"


def chart_summary(S: Source) -> Chart:
    """Every part on one scale: how far this work is ahead of or behind what it is compared with."""
    st, rows = summary_rows(S)
    label = {r[0]: (r[0] + " (lower bound)" if st == "expected" and "NIXL" in r[0] else r[0]) for r in SUMMARY_ROWS}
    names = ",".join("{" + label[r[0]] + "}" for r in rows)
    marks = {"lab": ("1to2", "mark=*, mark size=2.4pt, draw=dBlue, fill=dBlue", "Lab pair", "dBlue"),
             "home": (HOME, "mark=square*, mark size=2.2pt, draw=dOrange, fill=dOrange", "Home pair", "dOrange")}
    plots, words = [], []
    for tb, (dn, style, name, col) in marks.items():
        pts, w = [], []
        for row in rows:
            got = summary_ratio(S, st, row, tb, dn) if tb in row[6] else None
            if got is None:
                continue
            mid, lo, hi = got
            n = label[row[0]]
            pts.append((n, mid))
            if lo is not None:
                plots.append(f"\\addplot[draw={col}, line width=1.1pt, forget plot] coordinates {{({lo:.4g},{{{n}}}) ({hi:.4g},{{{n}}})}};")
            w.append(f"{row[0]}: " + ("level" if 0.995 <= mid < 1.005 else
                                      f"{plain(mid) if mid >= 1 else plain(1 / mid)} times {'ahead' if mid >= 1 else 'behind'}"))
        if pts:
            plots.append(f"\\addplot[only marks, {style}] coordinates {{{' '.join(f'({m:.4g},{{{n}}})' for n, m in pts)}}};"
                         f"\n    \\addlegendentry{{{name}}}")
            words.append(f"{name}: " + "; ".join(w))
    first, last = (label[rows[0][0]], label[rows[-1][0]]) if rows else ("", "")
    height = 2.0 + 0.45 * max(len(rows), 3)
    body = f"""  \\begin{{semilogxaxis}}[thesis chart, width=0.41\\linewidth, height={height:.1f}cm,
      symbolic y coords={{{names}}}, ytick={{{names}}}, y dir=reverse,
      yticklabel style={{font=\\footnotesize, align=right, text width=9.0cm, execute at begin node={{\\hyphenpenalty=10000 \\exhyphenpenalty=10000 }}}},
      xmin=0.1, xmax=1000, xtick={{0.1,1,10,100,1000}}, xticklabels={{$\\div$10, level, $\\times$10, $\\times$100, {{$\\times$1,000}}}},
      xlabel={{Behind by this factor \\quad|\\quad ahead by this factor}},
      xticklabel style={{font=\\footnotesize}}, xmajorgrids, ymajorgrids=false, enlarge y limits=0.07,
      legend style={{at={{(0.5,1.03)}}, anchor=south, legend columns=2, /tikz/every even column/.append style={{column sep=10pt}}}}]
    \\addplot[draw=dInk, line width=0.8pt, forget plot] coordinates {{(1,{{{first}}}) (1,{{{last}}})}};
    {chr(10).join("    " + p for p in plots).strip()}
    {tag(st, "0.985,0.97", "north east")}
  \\end{{semilogxaxis}}"""
    spread = (" A mark is the ratio of the two expected values and its line the 10th to 90th percentile of that ratio."
              if st == "expected" else "")
    count = {8: "eight", 7: "seven", 6: "six", 5: "five", 4: "four", 3: "three", 2: "two", 1: "one"}.get(len(rows), str(len(rows)))
    alt = (f"Dot chart with a logarithmic horizontal axis that shows, for {count} comparisons, by what factor this work is ahead of "
           "or behind what it is compared with, on the lab pair and, for the comparisons that run there, on the home pair. A "
           "vertical line marks level." + spread + " " + ". ".join(words) + ".")
    cap = ("What each part changes, on one scale. Each row names a quantity, then the part of this work and what it is "
           "compared with. A mark right of the line is this work ahead by that factor, and a mark left of it is this work behind."
           + (" Lines give the 10th to 90th percentile of the model." if st == "expected" else "")
           + (" Comparisons without a recorded run are not shown." if st == "measured" and len(rows) < len(SUMMARY_ROWS) else ""))
    return Chart("summary", "fig:summary", "What each part of the middleware changes, on one scale", cap, alt, body, st, "ALL")


# ----------------------------------------------------------------------------- charts of results that are measured
def _json(rel: str) -> dict:
    return json.loads((RESULTS / rel).read_text(encoding="utf-8"))


SERVER_OF = {"cerberus": 1, "chimera": 2}          # the files carry host names; they are servers 1 and 2


def chart_quant_error() -> Chart:
    d = _json("scuffed_quant_llm.json")
    layers = d["layers"]
    with_, without = [(x["layer"], x["abs_err_qjl"]) for x in layers], [(x["layer"], x["abs_err_naive"]) for x in layers]
    mw, mo = statistics.mean(v for _, v in with_), statistics.mean(v for _, v in without)
    body = f"""  \\begin{{axis}}[thesis chart, height=4.6cm, xmin=-1, xmax=40, ymin=0, xlabel={{Layer}}, ylabel={{Mean error of the inner product}},
      xtick={{0,5,...,35,39}}, {below(2)}]
    {line("b", coords(without))}
    \\addlegendentry{{Without the sketch (mean {num(mo)})}}
    {line("a", coords(with_))}
    \\addlegendentry{{With the sketch (mean {num(mw)})}}
  \\end{{axis}}"""
    hi = max(without, key=lambda t: t[1])
    alt = (f"Line chart of the mean absolute error of the inner product by layer for 40 layers of Granite 3.3 2B after 3-bit "
           f"quantization, with and without the 256-bit sketch. Without the sketch the error has a mean of {plain(mo)} and with it "
           f"a mean of {plain(mw)}. The line with the sketch lies below the other at every layer. Both peak at layer {hi[0]}, "
           f"at {plain(hi[1])} without the sketch and {plain(dict(with_)[hi[0]])} with it.")
    return Chart("quanterr", "fig:quant-error", "Error of the inner product by layer, with and without the sketch",
                 "Error of the inner product between a query and the reconstructed keys by layer, with and without the sketch.",
                 alt, body, "measured", source="\\nolinkurl{scuffed_quant_llm.json}")


ARCH = (("transformer", "Granite 3.3 2B, four layers", "a"), ("granite4_hybrid", "Granite 4.0 H Micro", "b"),
        ("granite4_moe", "Granite 4.0 H Tiny", "c"), ("mamba3", "Mamba 130M", "d"))


def chart_arch() -> Chart:
    plots, words = [], []
    for key, name, sty in ARCH:
        for host, srv in SERVER_OF.items():
            d = _json(f"test_arch/{host}_{key}.json")
            pts = sorted((x["compression_ratio"], 100 * x["rank_overlap_topk"], x["bits"]) for x in d["per_bits"])
            plots.append(hue_line(sty, coords((a, b) for a, b, _ in pts), srv != 1, "" if srv == 1 else "forget plot")
                         + (f"\n    \\addlegendentry{{{name}}}" if srv == 1 else ""))
            words.append(f"{name} on server {srv}: " + ", ".join(f"{bits} bits, {plain(a)} times smaller, {plain(b)} percent" for a, b, bits in pts))
    body = f"""  \\begin{{axis}}[thesis chart, height=5.2cm, xmin=1, xmax=8, ymin=80, ymax=101,
      xlabel={{Size ratio against 32-bit floating point}}, ylabel={{Top-8 overlap (\\%)}}, {below(2)}]
    {chr(10).join("    " + p for p in plots).strip()}
    \\node[small text, anchor=south west, align=left] at (rel axis cs:0.015,0.03) {{solid, filled marks: server 1\\\\dashed, hollow marks: server 2\\\\along each line: 8, 4, and 3 bits}};
  \\end{{axis}}"""
    alt = ("Line chart of top-8 overlap in percent against the size ratio relative to 32-bit floating point, for four models at 8, "
           "4 and 3 bits per coordinate, on server 1 with solid lines and filled marks and on server 2 with dashed lines and "
           "hollow marks. " + ". ".join(words) + ".")
    return Chart("arch", "fig:arch", "Overlap against size for four models at 8, 4, and 3 bits",
                 "Top-8 overlap against the size ratio for four models at 8, 4, and 3 bits per coordinate, on servers 1 and 2. "
                 "The sequences are 18 to 36 tokens long.", alt, body, "measured",
                 source="\\nolinkurl{benchmarks/results/test_arch/}")


def chart_loopback() -> Chart:
    d = _json("ucx_comparison.json")
    rows = sorted(d["dual_qp_results"], key=lambda x: x["size"])
    p50, p99 = [(x["size"], x["p50_us"]) for x in rows], [(x["size"], x["p99_us"]) for x in rows]
    ticks = (64, 1024, 16384, 262144, 1048576)
    body = f"""  \\begin{{loglogaxis}}[thesis chart, height=4.6cm, xlabel={{Write size}}, ylabel={{Latency (\\textmu s)}},
      xtick={{{",".join(str(t) for t in ticks)}}}, xticklabels={{64 B, 1 KB, 16 KB, 256 KB, 1 MB}}, ymin=5, ymax=6000, {below(2)}]
    {line("a", coords(p50))}
    \\addlegendentry{{Median}}
    {line("b", coords(p99), "densely dashed")}
    \\addlegendentry{{99th percentile}}
  \\end{{loglogaxis}}"""
    alt = ("Line chart with both axes logarithmic: latency of one write on a looped-back Soft-RoCE device in microseconds against "
           f"its size, from 64 bytes to 1 MiB, median and 99th percentile. The median is {plain(p50[0][1])} at 64 bytes, stays "
           f"near 13 up to 1 KB, and rises to {plain(dict(p50)[65536])} at 64 KB and {plain(p50[-1][1])} at 1 MiB, in proportion to "
           f"the size from about 4 KB on. The 99th percentile is {plain(p99[0][1])} at 64 bytes and {plain(p99[-1][1])} at 1 MiB.")
    return Chart("loopback", "fig:loopback", "Python pool on a loopback device: latency against write size",
                 "Latency of one write of the Python pool on a looped-back Soft-RoCE device against its size. The sweep was "
                 "recorded with \\cref{tab:loopback}, before the benchmark checked the status of every completion.", alt, body,
                 "measured", source="\\nolinkurl{ucx_comparison.json}")


def chart_autokernel() -> Chart:
    pts_ro, pts_mx, n, fastest = [], [], 0, 0
    labels = []
    for host, srv in SERVER_OF.items():
        for r in _json(f"test_arch/{host}_auto_kernel.json")["records"]:
            n += 1
            labels.append(f"{r['rows'] // 1024}K, {r['bits']} b, s{srv}")
            pts_ro.append((n, r["compiled_reduce_overhead_us"] / r["eager_us"]))
            pts_mx.append((n, r["compiled_max_autotune_us"] / r["eager_us"]))
            fastest += r["eager_us"] <= min(r["compiled_reduce_overhead_us"], r["compiled_max_autotune_us"])
    lo, hi = min(v for _, v in pts_ro + pts_mx), max(v for _, v in pts_ro + pts_mx)
    body = f"""  \\begin{{axis}}[thesis chart, height=4.2cm, xmin=0.4, xmax={n + 0.6}, ymin=0.9, ymax=1.14,
      xtick={{1,...,{n}}}, xticklabels={{{",".join("{" + l + "}" for l in labels)}}}, xticklabel style={{font=\\scriptsize, rotate=40, anchor=east}},
      ylabel={{Time against uncompiled}}, {below(2, 17.0)}]
    \\addplot[draw=dInk, line width=0.8pt, forget plot] coordinates {{(0.4,1) ({n + 0.6},1)}};
    \\addplot[only marks, mark=*, mark size=2.2pt, draw=dBlue, fill=dBlue] coordinates {{{coords(pts_ro)}}};
    \\addlegendentry{{Compiled, reduce-overhead}}
    \\addplot[only marks, mark=square, mark size=2.2pt, draw=dOrange, line width=0.8pt] coordinates {{{coords(pts_mx)}}};
    \\addlegendentry{{Compiled, max-autotune}}
  \\end{{axis}}"""
    alt = (f"Dot chart of the time of the compiled decompression routine relative to the uncompiled one, for {n} cases of vector "
           f"count, bits per coordinate and server, with two compiler modes. A horizontal line marks 1.0, the uncompiled time. "
           f"The values lie between {plain(lo)} and {plain(hi)}, and in {fastest} of {n} cases both compiled variants are at or above 1.0.")
    return Chart("autokernel", "fig:autokernel", "Compiled against uncompiled decompression",
                 "Time of the compiled decompression routine relative to the uncompiled one. Labels give the number of vectors, the "
                 "bits per coordinate, and the server.", alt, body, "measured", source="\\nolinkurl{benchmarks/results/test_arch/}")


# ----------------------------------------------------------------------------- the two pairs side by side: the hardware
HARDWARE = THESIS / "data" / "hardware.json"
PAIRS = (("lab", "1to2", "Lab pair"), ("home", HOME, "Home pair"))
PAIR_FILL = {"lab": "draw=dBlue, fill=dBlue!55",
             "home": "draw=dOrange, fill=dOrange!25, postaction={pattern=north east lines, pattern color=dOrange}"}


def hardware() -> dict:
    """The hardware as installed, with two rates for the link of each pair in Gb/s: that of the cable, and the payload
    rate that the pair can use. The second is arithmetic: the cable less the overhead of each packet, or the slot of a
    card where the slot carries less than that."""
    hw = json.loads(HARDWARE.read_text(encoding="utf-8"))
    share = hw["packet_bytes"] / (hw["packet_bytes"] + hw["packet_overhead_bytes"])
    for p in hw["pairs"].values():
        p["usable_Gbps"] = min(p["nominal_Gbps"] * share, p.get("slot_payload_Gbps", math.inf))
        p["payload_MBps"] = p["usable_Gbps"] * 125.0
    return hw


def wire_ms(tb: str, size: int) -> float:
    """Milliseconds that size bytes of payload need on the link of a pair at its usable rate: the lower bounds of the
    results chapter."""
    return size / (hardware()["pairs"][tb]["payload_MBps"] * 1e6) * 1e3


def _low(name: str) -> str:
    """A legend name inside a sentence: first letter in lower case, an acronym (NIXL, UCX) as it is."""
    return name if name[:2].isupper() else name[0].lower() + name[1:]


def _two(a: str, b: str, same: str = "{} in both servers") -> str:
    return same.format(a) if a == b else f"{a} and {b}"


def pair_hw_rows() -> List[List[str]]:
    """The rows of the hardware table: in each cell the client and prefill side first, then the target and decode side."""
    hw = hardware()
    srv = {x["id"]: x for x in hw["servers"]}
    cols = [(hw["pairs"][tb], [srv[i] for i in hw["pairs"][tb]["servers"]]) for tb, _, _ in PAIRS]
    gpus = lambda x: (f"{x['gpu_count']} $\\times$ " if x["gpu_count"] > 1 else "") + x["gpu"]  # noqa: E731
    rows = [
        ["Servers"] + [f"{a['id']} and {b['id']}" for _, (a, b) in cols],
        ["Site"] + [p["site"] for p, _ in cols],
        ["Processors"] + [_two(a["cpu"], b["cpu"]) for _, (a, b) in cols],
        ["Memory"] + [f"{a['ram_GB']} GB {a['ram_type']} and {b['ram_GB']} GB {b['ram_type']}" for _, (a, b) in cols],
        ["GPUs"] + [f"{gpus(a)} and {gpus(b)}" for _, (a, b) in cols],
        ["GPU memory"] + [f"{a['gpu_count'] * a['vram_each_GB']} GB and {b['gpu_count'] * b['vram_each_GB']} GB" for _, (a, b) in cols],
        ["GPU generations"] + [_two(a["gpu_generation"], b["gpu_generation"]) for _, (a, b) in cols],
        ["Network cards"] + [_two(a["nic"], b["nic"]) for _, (a, b) in cols],
        ["Cable"] + [p["cable"] for p, _ in cols],
        ["RDMA"] + [p["rdma"] for p, _ in cols],
        ["Usable payload rate"] + [f"{num(p['usable_Gbps'])} Gb/s, {num(p['payload_MBps'])} MB/s" for p, _ in cols],
        ["What limits the link"] + [p["limit"] for p, _ in cols],
    ]
    return rows


def table_pair_hw() -> str:
    return table("tab:pairhw", "The hardware of the two pairs",
                 "The hardware of the two pairs. In each cell the first entry is the client and prefill side (servers 1 "
                 "and 3) and the second the target and decode side (servers 2 and 4). The usable payload rate is "
                 "arithmetic (\\cref{tab:bounds}), not a measurement.",
                 "L{3.3cm}L{5.5cm}L{5.5cm}", ["", "Lab pair", "Home pair"], pair_hw_rows(), "", "fixed")


def chart_pair_hw() -> Chart:
    """The two pairs as capacities: the links, and the memory and GPU memory of the four servers."""
    hw = hardware()
    srv = {x["id"]: x for x in hw["servers"]}
    ids = {tb: hw["pairs"][tb]["servers"] for tb, _, _ in PAIRS}
    pos = {i: n for n, i in enumerate([i for tb, _, _ in PAIRS for i in ids[tb]], 1)}
    pair_of = {i: tb for tb, _, _ in PAIRS for i in ids[tb]}
    half = 0.27                                              # half the width of a bar, in units of the horizontal axis
    common = ("width=0.33\\linewidth, height=5.0cm, xmin=0.4, xmax=4.6, xtick={1,2,3,4}, ymin=0, "
              "title style={font=\\small, text height=1.7ex, text depth=0.5ex}")
    none = "\\addplot[draw=none, forget plot] coordinates {(1,0)};"

    def bar(tb: str, x: int, parts: Sequence[float], text: str) -> str:
        """A bar at x that is stacked from its parts, with a text above it."""
        out, y = [], 0.0
        for p in parts:
            out.append(f"\\path[{PAIR_FILL[tb]}] (axis cs:{x - half:.4g},{y:.4g}) rectangle (axis cs:{x + half:.4g},{y + p:.4g});")
            y += p
        out.append(f"\\node[font=\\footnotesize, text=dInk, anchor=south, inner sep=2pt] at (axis cs:{x},{y:.4g}) {{{text}}};")
        return "\n    ".join(out)

    link = "\n    ".join(bar(tb, 2 * n + k, [hw["pairs"][tb][q]], num(hw["pairs"][tb][q]))
                         for n, (tb, _, _) in enumerate(PAIRS) for k, q in ((1, "nominal_Gbps"), (2, "usable_Gbps")))
    ram = "\n    ".join(bar(pair_of[i], pos[i], [srv[i]["ram_GB"]], str(srv[i]["ram_GB"])) for i in pos)
    vram = "\n    ".join(bar(pair_of[i], pos[i], [srv[i]["vram_each_GB"]] * srv[i]["gpu_count"],
                             str(srv[i]["gpu_count"] * srv[i]["vram_each_GB"])) for i in pos)
    servers = ",".join(str(i) for i in pos)
    legend = "\n    ".join(f"\\addlegendimage{{area legend, {PAIR_FILL[tb]}}}\n    \\addlegendentry{{{name}}}" for tb, _, name in PAIRS)
    body = f"""  \\begin{{axis}}[thesis chart, name=link, {common}, xticklabels={{cable, usable, cable, usable}},
      xticklabel style={{font=\\scriptsize}}, ymax=118, ylabel={{Rate of the link (Gb/s)}}, title={{Links}}]
    {none}
    {link}
  \\end{{axis}}
  \\begin{{axis}}[thesis chart, name=ram, at={{(link.south east)}}, anchor=south west, xshift=15mm, {common},
      xticklabels={{{servers}}}, xlabel={{Server}}, ymax=300, ylabel={{Memory (GB)}}, title={{Memory}},
      legend style={{at={{(0.5,0)}}, anchor=north, yshift=-13mm, legend columns=2, /tikz/every even column/.append style={{column sep=10pt}}}}]
    {none}
    {legend}
    {ram}
  \\end{{axis}}
  \\begin{{axis}}[thesis chart, at={{(ram.south east)}}, anchor=south west, xshift=15mm, {common},
      xticklabels={{{servers}}}, xlabel={{Server}}, ymax=88, ylabel={{GPU memory (GB)}}, title={{GPU memory by card}}]
    {none}
    {vram}
  \\end{{axis}}"""
    name = {tb: n.lower() for tb, _, n in PAIRS}
    alt = ("Three bar charts of the hardware of the two pairs. Left, the rate of the link in gigabits per second: "
           + "; ".join(f"{name[tb]}, cable {plain(hw['pairs'][tb]['nominal_Gbps'])} and usable {plain(hw['pairs'][tb]['usable_Gbps'])}" for tb, _, _ in PAIRS)
           + ". Middle, memory in gigabytes: "
           + "; ".join(f"server {i} {srv[i]['ram_GB']}" for i in pos)
           + ". Right, GPU memory in gigabytes, with one segment of the bar for each card: "
           + "; ".join(f"server {i} {srv[i]['gpu_count'] * srv[i]['vram_each_GB']} in {srv[i]['gpu_count']} {srv[i]['gpu']} card{'s' if srv[i]['gpu_count'] > 1 else ''}" for i in pos)
           + f". Servers {ids['lab'][0]} and {ids['lab'][1]} are the lab pair and servers {ids['home'][0]} and {ids['home'][1]} the home pair.")
    c = Chart("pairhw", "fig:pairhw", "The two pairs as capacities",
              "The two pairs as capacities: the rate of each cable beside the payload rate that the pair can use, and the "
              "memory and GPU memory of the four servers, with one segment for each GPU card. The usable rate is arithmetic: "
              "the cable less the overhead of each packet on the lab pair, and the eight-lane slot of server 4 on the home "
              "pair (\\cref{tab:bounds}).",
              alt, body, "measured", source="\\nolinkurl{thesis/data/hardware.json}")
    c.take = (f"The home pair has the faster link, {plain(hw['pairs']['home']['usable_Gbps'])} Gb/s of payload against "
              f"{plain(hw['pairs']['lab']['usable_Gbps'])}, and the lab pair the larger GPUs on its prefill side.")
    return c


MEASURED_CHARTS: Tuple[Callable[[], Chart], ...] = (chart_quant_error, chart_arch, chart_autokernel, chart_loopback,
                                                         chart_pair_hw)


def chart_e8_pair(S: Source) -> Chart:
    """E8 in one figure for the thesis: the five setups on the left, the three terms of the connector on the right."""
    st = S.state("E8")
    short = {"single": "One machine", "verbs": "Connector, verbs", "tcp": "Connector, TCP", "nixl-ucx": "NIXL, UCX", "nixl-fi": "NIXL, libfabric"}
    plots, words = [], []
    for k, name, sty in E8_ROWS:
        pts = [(n, S.get("E8", "lab", f"E8|1to2|{k}|{n}")) for n in LENS]
        if any(v is not None for _, v in pts):
            plots.append(line(sty, coords(pts)) + f"\n    \\addlegendentry{{{short[k]}}}")
            words.append(f"{name}: " + ", ".join(plain(v) for _, v in pts if v is not None))
    terms = (("prefill", "Prefill", "dBlue", "north east lines"), ("transfer", "Cache transfer", "dOrange", "crosshatch dots"),
             ("first_decode", "First decode step", "dGreen", "horizontal lines"))
    bars, bwords = [], []
    for k, name, col, pat in terms:
        pts = [(n, S.get("E8", "lab", f"E8|1to2|verbs|{n}|{k}")) for n in LENS]
        bars.append(f"\\addplot[draw={col}, fill={col}!30, postaction={{pattern={pat}, pattern color={col}}}] coordinates {{{coords(pts)}}};"
                    f"\n    \\addlegendentry{{{name}}}")
        bwords.append(f"{name}: " + ", ".join(plain(v) for _, v in pts if v is not None))
    floor = [(n, n * 80 * 1024 * 8 * (1 + 82 / 4096) / 10e9 * 1e3) for n in LENS]
    ticks = f"xtick={{{','.join(str(n) for n in LENS)}}}, xticklabels={{128, 512, {{1,024}}, {{2,048}}, {{4,096}}}}"
    leg = "legend style={at={(0.5,0)}, anchor=north, yshift=-13mm, legend columns=2, /tikz/every even column/.append style={column sep=8pt}}"
    body = f"""  \\begin{{loglogaxis}}[thesis chart, name=left, width=0.47\\linewidth, height=5.6cm, xlabel={{Prompt length (tokens)}},
      ylabel={{Time to first token (ms)}}, {ticks}, xticklabel style={{font=\\scriptsize}}, ymin=10, ymax=1000, {leg}]
    {chr(10).join("    " + p for p in plots).strip()}
    {tag(st, "0.03,0.97", "north west")}
  \\end{{loglogaxis}}
  \\begin{{axis}}[thesis chart, at={{(left.south east)}}, anchor=south west, xshift=17mm, width=0.47\\linewidth, height=5.6cm,
      ybar stacked, bar width=11pt, symbolic x coords={{{",".join(str(n) for n in LENS)}}}, xtick=data,
      xticklabels={{128, 512, {{1,024}}, {{2,048}}, {{4,096}}}}, xticklabel style={{font=\\scriptsize}}, xlabel={{Prompt length (tokens)}},
      ylabel={{Time (ms)}}, ymin=0, enlarge x limits=0.14, {leg}]
    {chr(10).join("    " + p for p in bars).strip()}
    \\addplot[only marks, mark=-, mark size=8pt, line width=1.4pt, draw=dInk, stack plots=false] coordinates {{{coords(floor)}}};
    \\addlegendentry{{Wire time, 10 Gb/s}}
  \\end{{axis}}"""
    alt = ("Two charts. Left, a line chart with both axes logarithmic: median time to first token in milliseconds against prompt "
           "length, for 128, 512, 1,024, 2,048 and 4,096 tokens, with prefill on server 1 and decode on server 2. "
           + ". ".join(words) + ". Right, a stacked bar chart of the three terms of the time to first token for the connector over "
           "libfabric verbs at the same prompt lengths. " + ". ".join(bwords) + ". A black bar across each column marks the wire "
           "time of the cache at 10 gigabits per second: " + ", ".join(plain(v) for _, v in floor) + ".")
    return Chart("e8pair", "fig:e8", "E8: Time to first token by setup, and its three terms",
                 "E8: Median time to first token against prompt length for five setups (left), and the three terms of "
                 "\\cref{eq:ttft} for the connector over libfabric verbs (right). The black bar is the wire time of the cache "
                 "(\\cref{tab:bounds}). The connector sends during the prefill pass, so the bar is read against the whole column.",
                 alt, body, st, "E8")


# ----------------------------------------------------------------------------- the two pairs side by side: the runs
E7_OF = {"lab": "server1", "home": "server3"}     # the GPU machine of each pair in E7: its client and prefill side
UNIT_WORDS = {"Gb/s": "gigabits per second", "\\textmu s": "microseconds", "MB/s": "megabytes per second", "ms": "milliseconds"}
# One operating point of each run on both pairs. Each row: the name of the quantity in the chart, what the table adds to
# it, the unit, the block, the key of the value on a pair, and whether a lower value is better.
PAIR_ROWS = (
    ("R1: bandwidth of the link", "", "Gb/s", "R1", lambda tb, dn: _stock(tb, dn, "bw"), False),
    ("R1: latency of a small write", ", median", "\\textmu s", "R1", lambda tb, dn: _stock(tb, dn, "lat50"), True),
    ("E1: 64-byte write through libfabric", ", median", "\\textmu s", "E1", lambda tb, dn: f"E1|{dn}|fi-msg|64|p50", True),
    ("E2: rate of bulk writes", " of 1 MiB", "MB/s", "E2", lambda tb, dn: f"E2|{dn}|fi-msg|poll|1048576|MBps", False),
    ("E3: hot tail under cold writes, one endpoint", "", "\\textmu s", "E3", lambda tb, dn: f"E3|{dn}|fi-msg|1ep|64|1048576|p99", True),
    ("E3: hot tail under cold writes, two endpoints", "", "\\textmu s", "E3", lambda tb, dn: f"E3|{dn}|fi-msg|2ep|64|1048576|p99", True),
    ("E4: hot tail, reliable-datagram endpoints", "", "\\textmu s", "E4", lambda tb, dn: f"E4|{dn}|RDM/RDM|on|p99", True),
    ("E5: write, then read", ", median", "\\textmu s", "E5", lambda tb, dn: f"E5|{dn}|fi-msg|read|64|p50", True),
    ("E6: 32 MiB blob through the blob channel", "", "ms", "E6", lambda tb, dn: _blob(tb, dn, "verbs"), True),
    ("E7: first token, split on one GPU", "", "ms", "E7", lambda tb, dn: f"E7|{E7_OF[tb]}|raw|{E7_LEN}", True),
    ("E8: first token on one machine", "", "ms", "E8", lambda tb, dn: f"E8|{dn}|single|4096", True),
    ("E8: first token through the connector", "", "ms", "E8", lambda tb, dn: f"E8|{dn}|verbs|4096", True),
    ("E8: first token through NIXL", "", "ms", "E8", lambda tb, dn: f"E8|{dn}|nixl-ucx|4096", True),
)
NOT_ON_BOTH = " Comparisons without a recorded run on both pairs are not shown."


def pair_point() -> str:
    """The prompt lengths of the serving rows, said once in a caption."""
    return f"E7 at {E7_LEN:,} tokens, E8 at 4,096"


def pair_rows(S: Source) -> Tuple[str, List[tuple]]:
    """The state of the comparison of the two pairs and its rows, each as (row, value on the lab pair, value on the home
    pair).

    One kind only, as in the summary chart. As soon as one run is recorded on both pairs, the rows are the recorded
    comparisons and no others. Before that they are the model-based ones, without the rows of a run that is recorded
    on one pair: the table of that run no longer shows the model, so the comparison does not either.
    """
    def both(r: tuple) -> Optional[tuple]:
        a, b = (S.get(r[3], tb, r[4](tb, dn)) for tb, dn, _ in PAIRS)
        return (r, a, b) if a and b else None

    recorded = [x for x in (both(r) for r in PAIR_ROWS if S.has(r[3])) if x]
    if recorded:
        return "measured", recorded
    if S.show_expected and S.expected:
        rows = [x for x in (both(r) for r in PAIR_ROWS if not S.has(r[3])) if x]
        if rows:
            return "expected", rows
    return "blank", []


def pair_factor(row: tuple, lab: float, home: float) -> float:
    """By what factor the home pair is ahead of the lab pair on a row, in the direction that is better for the quantity.
    Below 1 the home pair is behind. It is the ratio of the two values that the table shows."""
    return lab / home if row[5] else home / lab


def _ahead(f: float) -> str:
    return "level" if 0.995 <= f < 1.005 else f"{plain(f) if f >= 1 else plain(1 / f)} times {'ahead' if f >= 1 else 'behind'}"


def table_pairs(S: Source) -> str:
    st, rows = pair_rows(S)
    shown = rows or [(r, None, None) for r in PAIR_ROWS]            # a blank table keeps its rows
    body = [[f"{r[0]}{r[1]}", r[2], cell(a), cell(b), _ahead(pair_factor(r, a, b)).replace(",", "{,}") if a and b else ""]
            for r, a, b in shown]
    rest = NOT_ON_BOTH if st == "measured" and len(rows) < len(PAIR_ROWS) else ""
    return table("tab:pairs", "The two pairs at one operating point of each run",
                 f"The two pairs at one operating point of each run ({pair_point()}). The last column is the factor by which the "
                 "home pair is ahead of or behind the lab pair, in the direction that is better for the quantity." + rest,
                 "L{7.0cm}L{1.0cm}L{1.4cm}L{1.8cm}L{2.9cm}", ["Run and quantity", "Unit", "Lab pair", "Home pair", "Home pair is"], body,
                 "PAIRS", st)


def _val(rows: Sequence[tuple], start: str) -> Optional[tuple]:
    """(lab, home, factor) of the row whose name starts with the given words, when the comparison shows it."""
    for r, a, b in rows:
        if r[0].startswith(start):
            return a, b, pair_factor(r, a, b)
    return None


PAIR_MARK = {"home": ("dOrange", "square*"), "lab": ("dBlue", "*")}     # a bar is drawn in the colour of the pair that is ahead


def chart_pairs(S: Source) -> Chart:
    """Every run on one scale: by what factor the home pair is ahead of or behind the lab pair."""
    st, rows = pair_rows(S)
    n = len(rows)
    fs = [pair_factor(r, a, b) for r, a, b in rows]
    xmin, xmax = min([0.4] + [f / 1.7 for f in fs]), max([64.0] + [f * 2.7 for f in fs])
    steps = ((0.0001, 0.001, 0.01, 0.1, 1, 10, 100, 1000, 10000) if xmax / xmin > 3000 else
             (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000))
    ticks = [t for t in steps if xmin <= t <= xmax]
    tick_text = lambda t: "level" if t == 1 else ((f"$\\times${t:,g}" if t > 1 else f"$\\div${1 / t:,.0f}").replace(",", "{,}"))  # noqa: E731
    bars, marks, notes, words = [], {"home": [], "lab": []}, [], []
    for i, ((r, a, b), f) in enumerate(zip(rows, fs), 1):
        level = 0.995 <= f < 1.005
        who = "home" if f >= 1 else "lab"
        text = "level" if level else (f"$\\times${num(f)}" if f >= 1 else f"$\\div${num(1 / f)}")
        if not level:
            bars.append(f"\\addplot[draw={PAIR_MARK[who][0]}, line width=3pt, forget plot] coordinates {{(1,{i}) ({f:.4g},{i})}};")
        marks[who].append(f"({f:.4g},{i})")
        notes.append(f"\\node[font=\\footnotesize, text=dInk, anchor=west, inner sep=5pt] at (axis cs:{max(f, 1.0):.4g},{i}) {{{text}}};")
        words.append(f"{r[0]}{r[1]}: {_ahead(f)}, {plain(a)} on the lab pair and {plain(b)} on the home pair in {UNIT_WORDS[r[2]]}")
    dots = [f"\\addplot[only marks, mark={PAIR_MARK[who][1]}, mark size=2.3pt, color={PAIR_MARK[who][0]}, forget plot] "
            f"coordinates {{{' '.join(pts)}}};" for who, pts in marks.items() if pts]
    plots = "\n    ".join(bars + dots + notes)
    body = f"""  \\begin{{semilogxaxis}}[thesis chart, scale only axis, width=0.5\\linewidth, height={0.5 + 0.45 * max(n, 3):.1f}cm, clip=false,
      ytick={{{",".join(str(i) for i in range(1, n + 1))}}}, yticklabels={{{",".join("{" + r[0] + "}" for r, _, _ in rows)}}},
      y dir=reverse, ymin=0.4, ymax={n + 0.6},
      yticklabel style={{font=\\footnotesize, align=right, text width=7.4cm, execute at begin node={{\\hyphenpenalty=10000 \\exhyphenpenalty=10000 }}}},
      xmin={xmin:.4g}, xmax={xmax:.4g}, xtick={{{",".join(f"{t:g}" for t in ticks)}}}, xticklabels={{{",".join("{" + tick_text(t) + "}" for t in ticks)}}},
      xlabel={{Factor between the two pairs (logarithmic scale)}}, xminorticks=false,
      xticklabel style={{font=\\footnotesize}}, xmajorgrids, ymajorgrids=false]
    \\addplot[draw=dInk, line width=0.8pt, forget plot] coordinates {{(1,0.4) (1,{n + 0.6})}};
    \\node[font=\\footnotesize, text=dInk, anchor=south east, inner sep=3pt] at (axis cs:1,0.4) {{$\\leftarrow$ home pair behind}};
    \\node[font=\\footnotesize, text=dInk, anchor=south west, inner sep=3pt] at (axis cs:1,0.4) {{home pair ahead $\\rightarrow$}};
    {plots}
  \\end{{semilogxaxis}}"""
    count = {13: "thirteen", 12: "twelve", 11: "eleven", 10: "ten", 9: "nine", 8: "eight", 7: "seven", 6: "six", 5: "five", 4: "four",
             3: "three", 2: "two", 1: "one"}.get(n, str(n))
    alt = (f"Bar chart with a logarithmic horizontal axis that shows, for {count} quantities, by what factor the home pair is ahead "
           "of or behind the lab pair, in the direction that is better for each quantity. A vertical line marks level, a bar to "
           f"its right is the home pair ahead and a bar to its left the home pair behind. The rows of E7 are at {E7_LEN:,} tokens "
           "and the rows of E8 at 4,096 tokens. " + ". ".join(words) + ".")
    cap = (f"The home pair against the lab pair at one operating point of each run ({pair_point()}). A bar right of the "
           "line is the home pair ahead by that factor, in the direction that is better for the quantity, and a bar to its "
           "left the home pair behind." + (NOT_ON_BOTH if st == "measured" and n < len(PAIR_ROWS) else ""))
    c = Chart("pairs", "fig:pairs", "The home pair against the lab pair, run by run", cap, alt, body, st, "PAIRS")
    bw, lat, one, two = (_val(rows, k) for k in ("R1: bandwidth", "E1:", "E3: hot tail under cold writes, one", "E3: hot tail under cold writes, two"))
    single, split, nixl = (_val(rows, k) for k in ("E8: first token on one machine", "E8: first token through the connector", "E8: first token through NIXL"))
    c.take = "Each bar is the factor between the two pairs at one operating point of a run."
    if bw and split:
        c.take = (f"The home pair is {plain(bw[2])} times ahead on the bandwidth of the link and "
                  f"{plain(1 / split[2])} times behind on the first token through the connector."
                  if bw[2] >= 1 > split[2] else
                  f"On the bandwidth of the link the home pair is {_ahead(bw[2])}, and on the first token through the "
                  f"connector it is {_ahead(split[2])}.")
    tr = [S.get("E8", tb, f"E8|{dn}|nixl-ucx|4096|transfer") for tb, dn, _ in PAIRS]
    if st == "expected" and all((bw, lat, one, two, single, split, nixl)) and all(tr) and split[2] < 1 and single[2] < 1 and nixl[2] > 1:
        c.reading = ("\\Cref{fig:pairs} sets one operating point of every run on the lab pair beside the same point on the home "
                  "pair, as the factor between the two. In the model, the home pair is ahead wherever the network decides the value. Its link "
                  f"carries {num(bw[1])} Gb/s against {num(bw[0])}, a factor of {num(bw[2])}. A 64-byte write through libfabric "
                  f"has a median of {num(lat[1])}\\us{{}} against {num(lat[0])}\\us, a factor of {num(lat[2])}, and the hot tail "
                  f"under cold writes is lower by a factor of {num(one[2])} on one endpoint and of {num(two[2])} on two. The "
                  "home pair is behind wherever the serving path decides. The first token of a 4,096-token prompt takes "
                  f"{num(single[1])} ms against {num(single[0])} ms on one machine and {num(split[1])} ms against "
                  f"{num(split[0])} ms through the connector, {num(1 / single[2])} and {num(1 / split[2])} times as long, "
                  f"although the cache crosses a link that is {num(bw[2])} times faster. Of the serving setups only NIXL "
                  f"gains, with {num(nixl[1])} ms against {num(nixl[0])} ms: its transfer runs after the prefill pass and "
                  f"takes {num(tr[1])} ms on the home pair against {num(tr[0])} ms.")
    return c


def _log_axis(values: Sequence[float]) -> Tuple[float, float, List[float]]:
    """Limits and ticks at 1, 2 and 5 of each decade for a logarithmic axis that holds the values with some room."""
    steps = [m * 10.0 ** e for e in range(-3, 7) for m in (1, 2, 5)]
    lo, hi = min(values) * 0.8, max(values) * 1.25
    low = max([s for s in steps if s <= lo] or steps[:1])
    high = min([s for s in steps if s >= hi] or steps[-1:])
    return low, high, [s for s in steps if low <= s <= high]


def chart_pair_ttft(S: Source) -> Chart:
    """The serving path on both pairs: E7 on the GPU of each server, E8 by prompt length, and the three terms of E8."""
    recorded = [b for b in ("E7", "E8") if S.has(b)]
    st = "measured" if recorded else ("expected" if S.show_expected and S.expected else "blank")
    use = set(recorded) if recorded else ({"E7", "E8"} if st == "expected" else set())

    def get(block: str, tb: str, key: str) -> Optional[float]:
        return S.get(block, tb, key) if block in use else None

    title = "title style={font=\\small, text height=1.7ex, text depth=0.5ex}"
    under = "legend style={{at={{({},0)}}, anchor={}, yshift=-16.5mm, legend columns={}, font=\\scriptsize, /tikz/every even column/.append style={{column sep=6pt}}}}"
    thousands = lambda v: f"{v:,g}".replace(",", "{,}")  # noqa: E731
    # -- left: one GPU, every server
    one = (("single", "Single instance", "draw=dGray, fill=dGray!30"),
           ("raw", "Split, connector", "draw=dBlue, fill=dBlue!55"),
           ("nixl", "Split, NIXL", "draw=dGreen, fill=dGreen!25, postaction={pattern=horizontal lines, pattern color=dGreen}"))
    pair_of = {s: tb for tb, _, _ in PAIRS for s in hardware()["pairs"][tb]["servers"]}
    gpu = {k: [(s, get("E7", pair_of[s], f"E7|server{s}|{k}|{E7_LEN}")) for s in sorted(pair_of)] for k, _, _ in one}
    # -- middle: across machines, by prompt length
    setups = (("single", "One machine", "e"), ("verbs", "Connector on verbs", "a"), ("nixl-ucx", "NIXL, UCX", "c"))
    lines = {(tb, k): [(L, get("E8", tb, f"E8|{dn}|{k}|{L}")) for L in LENS] for tb, dn, _ in PAIRS for k, _, _ in setups}
    # -- right: the three terms of the connector at the longest prompt
    terms = (("prefill", "Prefill", "dBlue", "north east lines"), ("transfer", "Cache transfer", "dOrange", "crosshatch dots"),
             ("first_decode", "First decode step", "dGreen", "horizontal lines"))
    stack = {k: [(x, get("E8", tb, f"E8|{dn}|verbs|4096|{k}")) for x, (tb, dn, _) in enumerate(PAIRS, 1)] for k, _, _, _ in terms}
    cache = 4096 * 80 * KB                                   # bytes of the cache of a 4,096-token prompt of Granite 3.3 2B
    have = [x for x, _ in next(iter(stack.values())) if all(dict(stack[k]).get(x) is not None for k, _, _, _ in terms)]
    wire = [(x, wire_ms(tb, cache)) for x, (tb, _, _) in enumerate(PAIRS, 1) if x in have]

    def panel_gpu(at: str) -> str:
        plots = [f"\\addplot[area legend, {sty}] coordinates {{{coords(gpu[k])}}};\n    \\addlegendentry{{{name}}}" for k, name, sty in one
                 if any(v is not None for _, v in gpu[k])]
        ticks = ",".join("{" + f"{s}\\\\{pair_of[s]}" + "}" for s in sorted(pair_of))
        return f"""  \\begin{{axis}}[thesis chart, {at}, width=0.325\\linewidth, height=5.6cm, ybar=0.6pt, bar width=4.4pt,
      xmin=0.4, xmax=4.6, xtick={{1,2,3,4}}, xticklabels={{{ticks}}}, xticklabel style={{font=\\scriptsize, align=center}},
      xlabel={{Server and pair}}, ymin=0, enlarge y limits={{upper, value=0.06}}, ylabel={{Time to first token (ms)}},
      title={{E7: one GPU, {thousands(E7_LEN)} tokens}}, {title}, {under.format("0.5", "north", 1)}]
    {chr(10).join("    " + p for p in plots).strip()}
  \\end{{axis}}"""

    def panel_lines(at: str) -> str:
        shown = [tb for tb, _, _ in PAIRS if any(v is not None for k, _, _ in setups for _, v in lines[(tb, k)])]
        first = shown[0]                                      # the pair whose lines carry the legend entries of the setups
        dashes = {"lab": "", "home": ", densely dashed"}
        names = {tb: n.lower() for tb, _, n in PAIRS}
        key = [f"\\draw[draw=dInk, line width=0.9pt{dashes[tb]}] (rel axis cs:0.05,{0.93 - 0.085 * i:.3f}) -- (rel axis cs:0.19,{0.93 - 0.085 * i:.3f}) "
               f"node[right, font=\\scriptsize, text=dInk, inner sep=2.5pt] {{{names[tb]}}};" for i, tb in enumerate(shown)] if len(shown) > 1 else []
        plots = []
        for k, name, sty in setups:
            for tb in shown:
                pts = lines[(tb, k)]
                if not any(v is not None for _, v in pts):
                    continue
                if tb == first:
                    plots.append(hue_line(sty, coords(pts), tb != "lab") + f"\n    \\addlegendentry{{{name}}}")
                else:
                    plots.append(hue_line(sty, coords(pts), tb != "lab", "forget plot"))
        plots += key
        low, high, yt = _log_axis([v for pts in lines.values() for _, v in pts if v is not None])
        return f"""  \\begin{{loglogaxis}}[thesis chart, {at}, width=0.355\\linewidth, height=5.6cm,
      xlabel={{Prompt length (tokens)}}, xtick={{{",".join(str(L) for L in LENS)}}}, xticklabels={{{",".join("{" + ("" if L == 2048 else thousands(L)) + "}" for L in LENS)}}},
      xticklabel style={{font=\\scriptsize}}, xminorticks=false, yminorticks=false, ymin={low:g}, ymax={high:g},
      ytick={{{",".join(f"{t:g}" for t in yt)}}}, yticklabels={{{",".join("{" + thousands(t) + "}" for t in yt)}}},
      yticklabel style={{font=\\scriptsize}}, ylabel={{Time to first token (ms)}}, title={{E8: across machines}}, {title},
      {under.format("0.5", "north", 1)}]
    {chr(10).join("    " + p for p in plots).strip()}
  \\end{{loglogaxis}}"""

    def panel_terms(at: str) -> str:
        bars = [f"\\addplot[area legend, draw={col}, fill={col}!30, postaction={{pattern={pat}, pattern color={col}}}] coordinates "
                f"{{{coords((x, v) for x, v in stack[k] if x in have)}}};\n    \\addlegendentry{{{name}}}" for k, name, col, pat in terms]
        names = ",".join(PAIRS[x - 1][2].split()[0] for x in have)
        return f"""  \\begin{{axis}}[thesis chart, {at}, width=0.285\\linewidth, height=5.6cm, ybar stacked, bar width=15pt,
      xmin=0.3, xmax=2.7, xtick={{{",".join(str(x) for x in have)}}}, xticklabels={{{names}}}, xticklabel style={{font=\\scriptsize}},
      xlabel={{Pair, 4{{,}}096 tokens}}, ymin=0, enlarge y limits={{upper, value=0.06}}, ylabel={{Time (ms)}}, title={{E8: three terms}}, {title},
      {under.format("1", "north east", 1)}]
    {chr(10).join("    " + p for p in bars).strip()}
    \\addplot[only marks, mark=-, mark size=10pt, line width=1.4pt, draw=dInk, stack plots=false,
        legend image code/.code={{\\draw[draw=dInk, line width=1.4pt] (0cm,0cm) -- (0.6cm,0cm);}}] coordinates {{{coords(wire)}}};
    \\addlegendentry{{Wire time of the cache}}
  \\end{{axis}}"""

    panels = []
    if any(v is not None for pts in gpu.values() for _, v in pts):
        panels.append(("gpu", panel_gpu, 0))
    if any(v is not None for pts in lines.values() for _, v in pts):
        panels.append(("len", panel_lines, 16))
    if have:
        panels.append(("terms", panel_terms, 14))
    if not panels and st == "measured":
        st = "blank"                                         # the records hold none of the values of this figure
    parts, prev = [], ""
    for name, f, gap in panels:
        parts.append(f(f"name={name}" + (f", at={{({prev}.south east)}}, anchor=south west, xshift={gap}mm" if prev else "")))
        prev = name
    w_gpu = "; ".join(f"server {s}: " + ", ".join(f"{_low(name)} {plain(dict(gpu[k])[s])}" for k, name, _ in one if dict(gpu[k])[s] is not None)
                      for s in sorted(pair_of) if any(dict(gpu[k])[s] is not None for k, _, _ in one))
    w_len = ". ".join(f"{pn}, {_low(name)}: " + ", ".join(plain(v) for _, v in lines[(tb, k)] if v is not None)
                      for tb, _, pn in PAIRS for k, name, _ in setups if any(v is not None for _, v in lines[(tb, k)]))
    w_terms = "; ".join(f"{PAIRS[x - 1][2].lower()}: " + ", ".join(f"{_low(name)} {plain(dict(stack[k])[x])}" for k, name, _, _ in terms)
                        + f", wire time of the cache {plain(dict(wire)[x])}" for x in have)
    said = []
    if w_gpu:
        said.append(f"A bar chart for one GPU of each of the four servers at {E7_LEN:,} tokens, where servers 1 and 2 are the lab "
                    "pair and servers 3 and 4 the home pair: " + w_gpu + ".")
    if w_len:
        said.append("A line chart with both axes logarithmic against prompt length, for 128, 512, 1,024, 2,048 and 4,096 "
                    "tokens, with solid lines for the lab pair and dashed lines for the home pair. " + w_len + ".")
    if w_terms:
        said.append("A stacked bar chart of the three terms for the connector on verbs at 4,096 tokens, with a black bar "
                    "for the wire time of the cache: " + w_terms + ".")
    order = ("Left", "Middle", "Right") if len(said) == 3 else ("Left", "Right")
    alt = (f"{ {3: 'Three charts', 2: 'Two charts', 1: 'A chart'}.get(len(said), 'Charts') } of the time to first token in "
           "milliseconds on both pairs. "
           + " ".join((f"{order[i]}: " + s[0].lower() + s[1:]) if len(said) > 1 else s for i, s in enumerate(said)))
    cap_of = {"gpu": "E7: time to first token on one GPU of each server",
              "len": "E8: time to first token against prompt length, with prefill on servers 1 and 3 and decode on servers 2 and 4",
              "terms": "the three terms of \\cref{eq:ttft} for the connector at 4{,}096 tokens, with the wire time of the cache "
                       "at the payload rate of each link (\\cref{tab:bounds})"}
    where = ("Left", "Middle", "Right") if len(panels) == 3 else ("Left", "Right")
    cap = ("The serving path on both pairs. "
           + " ".join(f"{where[i]}, {cap_of[name]}." if len(panels) > 1 else cap_of[name][0].upper() + cap_of[name][1:] + "."
                      for i, (name, _, _) in enumerate(panels))
           + (" The protocol specifies E8 on the lab pair, and the values of the home pair come from the testbed model alone."
              if st == "expected" else ""))
    c = Chart("pairttft", "fig:pairttft", "Time to first token on both pairs", cap, alt, "\n".join(parts), st, "SERVE")
    t = {(x, k): dict(stack[k]).get(x) for x in (1, 2) for k, _, _, _ in terms}
    first = [dict(lines[(tb, "verbs")]).get(4096) for tb, _, _ in PAIRS]
    c.take = "The time to first token on one GPU and across machines, as far as it is recorded."
    if first[0] and not first[1]:
        c.take = f"A 4,096-token prompt reaches its first token through the connector in {plain(first[0])} ms on the lab pair."
    if all(first):
        c.take = (f"A 4,096-token prompt reaches its first token through the connector in {plain(first[0])} ms on the lab pair "
                  f"and in {plain(first[1])} ms on the home pair" + (", whose link is faster and whose GPUs are slower."
                                                                      if first[1] > first[0] else "."))
    g = {s: dict(gpu["single"]).get(s) for s in (1, 2, 3, 4)}
    if st == "expected" and len(have) == 2 and all(first) and all(g.values()) and first[1] > first[0]:
        c.reading = ("\\Cref{fig:pairttft} gives the serving path on both pairs as the testbed model computes it. On one GPU the order of the servers is that of "
                  f"their cards: at {E7_LEN:,} tokens a single instance reaches its first token after {num(g[1])} ms on server 1, "
                  f"{num(g[3])} ms on server 3, {num(g[2])} ms on server 2 and {num(g[4])} ms on server 4. Across machines the "
                  "three terms of the connector show where the time of the home pair goes. At 4,096 tokens its prefill pass "
                  f"takes {num(t[(2, 'prefill')])} ms on server 3 against {num(t[(1, 'prefill')])} ms on server 1, and its "
                  f"transfer term, the loading of the cache on the decode side, {num(t[(2, 'transfer')])} ms against "
                  f"{num(t[(1, 'transfer')])} ms, while the wire time of the cache falls from {num(dict(wire)[1])} to "
                  f"{num(dict(wire)[2])} ms. On both pairs the connector sends each layer while the next is computed, so the "
                  "faster link shortens a time that was already hidden behind the prefill pass."
                  ).replace(f"{E7_LEN:,}", f"{E7_LEN:,}".replace(",", "{,}")).replace("4,096", "4{,}096")
    return c


# How close each pair comes to its own reference. Each row: the label, the blocks it reads, and two functions of
# (get, pair, direction, hardware of the pair) whose quotient is the share: the reference over the value for a time,
# the value over the reference for a rate.
PAIR_EFF = (
    ("Rate of the link, against the rate of its cable", ("R1",),
     lambda g, tb, dn, hw: g("R1", _stock(tb, dn, "bw")), lambda g, tb, dn, hw: hw["nominal_Gbps"]),
    ("Small write on libfabric, against perftest", ("R1", "E1"),
     lambda g, tb, dn, hw: g("R1", _stock(tb, dn, "lat50")), lambda g, tb, dn, hw: g("E1", f"E1|{dn}|fi-msg|64|p50")),
    ("Bulk writes, against the payload ceiling of the link", ("E2",),
     lambda g, tb, dn, hw: g("E2", f"E2|{dn}|fi-msg|poll|1048576|MBps"), lambda g, tb, dn, hw: hw["payload_MBps"]),
    ("Hot tail beside cold writes, against the unloaded tail", ("E3",),
     lambda g, tb, dn, hw: g("E3", f"E3|{dn}|fi-msg|2ep|64|off|p99"), lambda g, tb, dn, hw: g("E3", f"E3|{dn}|fi-msg|2ep|64|1048576|p99")),
    ("32 MiB blob, against its wire time", ("E6",),
     lambda g, tb, dn, hw: wire_ms(tb, 32 * MB), lambda g, tb, dn, hw: g("E6", _blob(tb, dn, "verbs"))),
    ("First token of the split, against one machine", ("E8",),
     lambda g, tb, dn, hw: g("E8", f"E8|{dn}|single|4096"), lambda g, tb, dn, hw: g("E8", f"E8|{dn}|verbs|4096")),
)


def pair_eff(S: Source) -> Tuple[str, List[tuple]]:
    """The state of the efficiency chart and its rows, each as (label, share on the lab pair, share on the home pair) in
    percent. One kind only, by the rule of pair_rows; a row needs its value on one pair at least."""
    hw = hardware()["pairs"]

    def row(r: tuple) -> Optional[tuple]:
        out = []
        for tb, dn, _ in PAIRS:
            g = lambda block, key: S.get(block, tb, key)  # noqa: E731
            a, b = r[2](g, tb, dn, hw[tb]), r[3](g, tb, dn, hw[tb])
            out.append(100.0 * a / b if a and b else None)
        return (r[0], out[0], out[1]) if any(v is not None for v in out) else None

    recorded = [x for x in (row(r) for r in PAIR_EFF if all(S.has(b) for b in r[1])) if x]
    if recorded:
        return "measured", recorded
    if S.show_expected and S.expected:
        rows = [x for x in (row(r) for r in PAIR_EFF if not any(S.has(b) for b in r[1])) if x]
        if rows:
            return "expected", rows
    return "blank", []


def chart_pair_eff(S: Source) -> Chart:
    """How much of its own reference each pair reaches, in percent."""
    st, rows = pair_eff(S)
    n = len(rows)
    whole = lambda v: f"{min(v, 100.0):.0f}"  # noqa: E731
    plots = []
    for x, (tb, _, name) in reversed(list(enumerate(PAIRS, 1))):       # drawn from the bottom of a row: the lab pair ends on top
        pts = " ".join(f"({min(r[x], 100.0):.4g},{i}) [{whole(r[x])}]" for i, r in enumerate(rows, 1) if r[x] is not None)
        if pts:
            plots.append(f"\\addplot[area legend, {PAIR_FILL[tb]}] coordinates {{{pts}}};\n    \\addlegendentry{{{name}}}")
    body = f"""  \\begin{{axis}}[thesis chart, scale only axis, width=0.42\\linewidth, height={0.4 + 0.95 * max(n, 3):.1f}cm, xbar=1.5pt, bar width=6.5pt,
      ytick={{{",".join(str(i) for i in range(1, n + 1))}}}, yticklabels={{{",".join("{" + r[0] + "}" for r in rows)}}},
      y dir=reverse, ymin=0.4, ymax={n + 0.6},
      yticklabel style={{font=\\footnotesize, align=right, text width=8.2cm, execute at begin node={{\\hyphenpenalty=10000 \\exhyphenpenalty=10000 }}}},
      xmin=0, xmax=116, xtick={{0,25,50,75,100}}, xlabel={{Share of the reference (\\%)}}, xmajorgrids, ymajorgrids=false,
      nodes near coords, nodes near coords style={{font=\\scriptsize, text=dInk, anchor=west, inner sep=2.5pt}}, point meta=explicit symbolic,
      reverse legend, legend style={{at={{(0.5,1.02)}}, anchor=south, legend columns=2, /tikz/every even column/.append style={{column sep=10pt}}}}]
    {chr(10).join("    " + p for p in plots).strip()}
  \\end{{axis}}"""
    capped = any(v is not None and v > 100.5 for r in rows for v in r[1:])
    words = "; ".join(f"{r[0]}: " + " and ".join(f"{whole(v)} percent on the {name.lower()}" for v, (_, _, name) in zip(r[1:], PAIRS) if v is not None)
                      for r in rows)
    alt = ("Horizontal bar chart that shows, for each quantity, how much of its reference each pair reaches, in percent, where "
           "100 is the reference itself. " + words + ".")
    cap = ("How much of its own reference each pair reaches. A time divides its reference and a rate is divided by its "
           "reference, so 100 percent is the reference itself and a longer bar is closer to what the hardware allows. The last "
           "row is the speed-up of the split against one machine for a single request."
           + (" A value above 100 is drawn as 100." if capped else ""))
    c = Chart("paireff", "fig:paireff", "How much of its reference each pair reaches", cap, alt, body, st, "EFF")
    by = {r[0].split(",")[0]: r for r in rows}
    link, blob, small, split = (by.get(k) for k in ("Rate of the link", "32 MiB blob", "Small write on libfabric", "First token of the split"))
    c.take = "Each bar is the share of its own reference that a pair reaches."
    if link and blob and None not in link[1:] + blob[1:]:
        c.take = (f"The lab pair uses {whole(link[1])} % of its cable and the home pair {whole(link[2])} %; a 32 MiB blob moves at "
                  f"{whole(blob[1])} % of the wire rate on the lab pair and at {whole(blob[2])} % on the home pair.")
    if st == "expected" and all((link, blob, small, split)) and None not in link[1:] + blob[1:] + small[1:] + split[1:]:
        c.reading = ("\\Cref{fig:paireff} asks a different question of the same values: how much of its own reference each pair "
                  f"reaches. In the model, the lab pair carries {whole(link[1])} percent of the rate of its cable and the home pair "
                  f"{whole(link[2])} percent, the share that the slot of server 4 leaves. A small write through libfabric stays at "
                  f"{whole(small[1])} and {whole(small[2])} percent of perftest, as the same library code weighs more on a path "
                  f"that is shorter. A 32 MiB blob moves at {whole(blob[1])} percent of the wire rate on the lab pair and at "
                  f"{whole(blob[2])} percent on the home pair, where the copies through host memory set the pace and the link "
                  f"does not. The last row is the speed-up of the split against one machine for a single request, "
                  f"{num(split[1] / 100)} on the lab pair and {num(split[2] / 100)} on the home pair: on both pairs the split is "
                  "a cost for one request at a time. The lab pair is therefore the slower pair that uses its hardware fully, "
                  "and the home pair the faster one whose link waits on the machines at its ends.")
    return c


# ----------------------------------------------------------------------------- before and after, on both pairs
# The comparisons of the summary chart as values. For each row of SUMMARY_ROWS, in its order: the quantity, its unit,
# what stands before the part of this work that the row names, what stands after it, and what divides the values of
# the tables to give that unit (the tables of E2 and E3 hold MB/s, and 125 MB/s are 1 Gb/s).
SPEEDUP_NAMES = (
    ("Small write, median", "\\textmu s", "perftest", "our pool on libfabric", 1.0),
    ("Bulk rate", "Gb/s", "perftest", "our pool on libfabric", 125.0),
    ("Hot tail under bulk writes", "\\textmu s", "one endpoint", "two endpoints", 1.0),
    ("Bulk rate in that test", "Gb/s", "one endpoint", "two endpoints", 125.0),
    ("32 MiB blob", "ms", "plain TCP", "our blob channel", 1.0),
    ("First token", "ms", "one machine", "the split", 1.0),
    ("First token", "ms", "NIXL", "our connector", 1.0),
    ("First token", "ms", "our connector on TCP", "on verbs", 1.0),
)
SPEEDUP_POINT = ("Small writes are 64 bytes (the median, and the 99th percentile for the hot tail), bulk writes 1 MiB, and "
                 "prompts 4{,}096 tokens.")
SPEEDUP_FILL = "draw=dGray, fill=dGray!30"          # the bar of the value before; the bar after it has the fill of its pair


def speedup_rows(S: Source) -> Tuple[str, List[tuple]]:
    """The state of the before-and-after comparison and its rows, each as (index into SUMMARY_ROWS, the cell of the lab
    pair, the cell of the home pair). A cell is (value before, value after, factor) or None, and the factor is that of
    summary_ratio: above 1 this work is ahead, in the direction that is better for the quantity.

    One kind only, by the rule of pair_rows. As soon as one comparison has a record of both of its runs, the rows are
    the recorded comparisons and no others. Before that they are the model-based ones whose runs have no record.
    """
    def cell_of(row: tuple, tb: str, dn: str, shown: float) -> Optional[tuple]:
        _, _, low, (bn, fn), (bd, fd), scale, _ = row
        after, before = S.get(bn, tb, fn(tb, dn)), S.get(bd, tb, fd(tb, dn))
        if not after or not before:
            return None
        before *= scale
        return before / shown, after / shown, (before / after if low else after / before)

    def one(i: int) -> Optional[tuple]:
        cells = [cell_of(SUMMARY_ROWS[i], tb, dn, SPEEDUP_NAMES[i][4]) for tb, dn, _ in PAIRS]
        return (i, cells[0], cells[1]) if any(cells) else None

    blocks = [(r[3][0], r[4][0]) for r in SUMMARY_ROWS]
    recorded = [x for x in (one(i) for i, (a, b) in enumerate(blocks) if S.has(a) and S.has(b)) if x]
    if recorded:
        return "measured", recorded
    if S.show_expected and S.expected:
        rows = [x for x in (one(i) for i, (a, b) in enumerate(blocks) if not S.has(a) and not S.has(b)) if x]
        if rows:
            return "expected", rows
    return "blank", []


def _factor(f: float) -> str:
    return "level" if 0.995 <= f < 1.005 else (f"$\\times${num(f)}" if f >= 1 else f"$\\div${num(1 / f)}")


def table_speedup(S: Source) -> str:
    st, rows = speedup_rows(S)
    shown = rows or [(i, None, None) for i in range(len(SUMMARY_ROWS))]             # a blank table keeps its rows
    body = []
    for i, lab, home in shown:
        q, unit, before, after, _ = SPEEDUP_NAMES[i]
        r = [f"{q} ({unit}): {before}, then {after}"]
        for c in (lab, home):
            r += [cell(c[0]), cell(c[1]), _factor(c[2])] if c else ["", "", ""]
        body.append(r)
    rest = " Comparisons without a recorded run are not shown." if st == "measured" and len(rows) < len(SUMMARY_ROWS) else ""
    return table("tab:speedup", "Before and after on both pairs",
                 "Before and after on both pairs: each quantity without the part of this work that the row names and with "
                 "it. The factor is the speed-up ($\\times$) or the loss ($\\div$), in the direction that is better for the "
                 "quantity. " + SPEEDUP_POINT + rest,
                 "L{5.4cm}" + "L{1.35cm}" * 6,
                 ["Quantity, before and after", "Lab, before", "Lab, after", "Lab, factor", "Home, before", "Home, after", "Home, factor"],
                 body, "ALL", st)


def chart_speedup(S: Source) -> Chart:
    """Before and after on both pairs: the two values of each comparison as bars, and the factor between them."""
    st, rows = speedup_rows(S)
    n = len(rows)
    xmax, half, off = 205.0, 0.15, 0.185       # a full bar is 100; a pair of bars sits off above and below its row
    height = 0.2 + 0.9 * max(n, 3)
    labels = ",".join("{" + f"{SPEEDUP_NAMES[i][0]} ({SPEEDUP_NAMES[i][1]})\\\\{SPEEDUP_NAMES[i][2]} $\\rightarrow$ {SPEEDUP_NAMES[i][3]}" + "}"
                      for i, _, _ in rows)
    ticks = ",".join(str(k) for k in range(1, n + 1))

    def panel(x: int) -> str:
        tb = PAIRS[x][0]
        out = []
        for k, row in enumerate(rows, 1):
            c = row[1 + x]
            if c is None:
                continue
            top = max(c[0], c[1])
            for v, y, fill in ((c[0], k - off, SPEEDUP_FILL), (c[1], k + off, PAIR_FILL[tb])):
                out.append(f"\\path[{fill}] (axis cs:0,{y - half:.4g}) rectangle (axis cs:{100 * v / top:.4g},{y + half:.4g});")
                out.append(f"\\node[font=\\footnotesize, text=dInk, anchor=west, inner sep=2.5pt] at (axis cs:{100 * v / top:.4g},{y:.4g}) {{{num(v)}}};")
            out.append(f"\\node[font=\\small, text=dInk, anchor=east, inner sep=0pt] at (axis cs:{xmax:.4g},{k}) {{{_factor(c[2])}}};")
        out.append(f"\\node[font=\\small, text=dInk, anchor=base west, inner sep=0pt, yshift=6pt] at (axis cs:0,0.4) {{{PAIRS[x][2]}}};")
        out.append(f"\\node[font=\\small, text=dInk, anchor=base east, inner sep=0pt, yshift=6pt] at (axis cs:{xmax:.4g},0.4) {{factor}};")
        return "\n    ".join(out)

    common = (f"thesis chart, scale only axis, width=4.6cm, height={height:.1f}cm, clip=false, xmin=0, xmax={xmax:.4g}, "
              f"ymin=0.4, ymax={n + 0.6}, y dir=reverse, axis x line=none, ymajorgrids=false, ytick={{{ticks}}}, "
              "ytick style={draw=none}")
    none = "\\addplot[draw=none, forget plot] coordinates {(0,1)};"
    shown = [x for x in range(len(PAIRS)) if any(row[1 + x] for row in rows)]          # a pair without a value has no panel
    legend = "\n    ".join([f"\\addlegendimage{{area legend, {SPEEDUP_FILL}}}\n    \\addlegendentry{{Before}}"]
                           + [f"\\addlegendimage{{area legend, {PAIR_FILL[PAIRS[x][0]]}}}\n    \\addlegendentry{{After, {PAIRS[x][2].lower()}}}"
                              for x in shown])
    axes = []
    for k, x in enumerate(shown):
        opts = common + (f", name=panel{k}, yticklabels={{{labels}}},\n      yticklabel style={{font=\\footnotesize, align=right, text width=6.1cm, "
                         "execute at begin node={\\hyphenpenalty=10000 \\exhyphenpenalty=10000 }}" if k == 0 else
                         f", name=panel{k}, at={{(panel{k - 1}.south east)}}, anchor=south west, xshift=5mm, yticklabels={{}}")
        last = k == len(shown) - 1
        if last:                          # the legend under the panels: under the middle of two, or under the one
            opts += (",\n      legend style={at={(" + ("0,0" if k else "0.5,0") + ")}, anchor=north, " + ("xshift=-2.5mm, " if k else "")
                     + f"yshift=-3mm, legend columns={1 + len(shown)}, /tikz/every even column/.append style={{column sep=10pt}}}}")
        axes.append(f"  \\begin{{axis}}[{opts}]\n    {none}\n    " + (legend + "\n    " if last else "") + f"{panel(x)}\n  \\end{{axis}}")
    body = "\n".join(axes)
    words = []
    for i, lab, home in rows:
        q, unit, before, after, _ = SPEEDUP_NAMES[i]
        parts = [f"{name.lower()} {plain(c[0])} before and {plain(c[1])} after, "
                 + ("level" if 0.995 <= c[2] < 1.005 else f"{plain(c[2]) if c[2] >= 1 else plain(1 / c[2])} times {'ahead' if c[2] >= 1 else 'behind'}")
                 for c, (_, _, name) in zip((lab, home), PAIRS) if c]
        words.append(f"{q} in {UNIT_WORDS[unit]}, {before} then {after}: " + "; ".join(parts))
    count = {8: "eight", 7: "seven", 6: "six", 5: "five", 4: "four", 3: "three", 2: "two", 1: "one"}.get(n, str(n))
    where = ("in two panels, one for the lab pair and one for the home pair," if len(shown) == 2 else
             f"for the {PAIRS[shown[0]][2].lower()}," if shown else "")
    alt = (f"Bar chart {where} with {count} comparisons as rows. In each "
           "row an upper bar gives the value before the part of this work that the row names and a lower bar the value after "
           "it, each drawn against the larger of the two, with the value at its end and the factor between the two at the "
           "right. " + ". ".join(words) + ".")
    serving = any(SUMMARY_ROWS[i][3][0] in ("E6", "E8") and home for i, _, home in rows)
    cap = (("Before and after on both pairs" if len(shown) != 1 else f"Before and after on the {PAIRS[shown[0]][2].lower()}")
           + ". In each row the upper bar is the value before the part of this work that the row "
           "names and the lower bar the value after it, each drawn against the larger of the two; the factor is the speed-up "
           "($\\times$) or the loss ($\\div$). " + SPEEDUP_POINT
           + (" The protocol specifies E6 and E8 on the lab pair, so the last four rows of the home pair come from the testbed "
              "model alone." if st == "expected" and serving and n == len(SUMMARY_ROWS) else "")
           + (" Comparisons without a recorded run are not shown." if st == "measured" and n < len(SUMMARY_ROWS) else ""))
    c = Chart("speedup", "fig:speedup", "Before and after on both pairs", cap, alt, body, st, "ALL")
    by = {i: (lab, home) for i, lab, home in rows}
    hol = by.get(2)
    rest = [x[2] for i, pair in by.items() if i != 2 for x in pair if x]
    c.take = "Each pair of bars is one quantity before and after a part of this work, with the factor between the two."
    tails = [(x[2], name.lower()) for x, (_, _, name) in zip(hol or (), PAIRS) if x]
    if tails and min(f for f, _ in tails) > max(rest + [1.005]):        # the separation of the classes leads: say so, then the rest
        def side(f: float) -> str:
            return "level" if 0.995 <= f < 1.005 else f"{plain(f)} times ahead" if f >= 1 else f"{plain(1 / f)} times behind"
        c.take = "Two endpoints shorten the hot tail " + " and ".join(f"{plain(f)} times on the {name}" for f, name in tails) + "."
        if rest and side(min(rest)) == side(max(rest)):
            c.take += f" The other comparison{'s are' if len(rest) > 1 else ' is'} {side(min(rest))}."
        elif rest:
            c.take += f" The other comparisons lie between {side(min(rest))} and {side(max(rest))}."
    full = st == "expected" and n == len(SUMMARY_ROWS) and all(lab and home for _, lab, home in rows)
    if full:
        _, _, _, _, blob, single, nixl, _ = [by[i] for i in range(len(SUMMARY_ROWS))]
        if (hol[0][2] > 1 and hol[1][2] > 1 and blob[0][2] < 1 < blob[1][2] and single[0][2] < single[1][2] < 1
                and nixl[0][2] > 1 > nixl[1][2]):
            c.reading = ("\\Cref{tab:speedup} holds the values of \\cref{fig:speedup}. In the model, the two pairs agree on the "
                         "transport rows: the separation of the classes is the one large gain on both, and the bulk stream keeps "
                         "its rate on both. They differ on the serving rows, which the protocol specifies on the lab pair and "
                         "which the testbed model alone gives for the home pair. There the blob channel is "
                         f"{num(blob[1][2])} times ahead of a plain TCP stream where it is {num(1 / blob[0][2])} times behind on "
                         f"the lab pair, a single request pays {num(1 / single[1][2])} times for the split against "
                         f"{num(1 / single[0][2])}, and the connector is {num(1 / nixl[1][2])} times behind NIXL where it is "
                         f"{num(nixl[0][2])} times ahead on the lab pair: the transfer of NIXL after the prefill pass shortens with "
                         "the faster link, and the steps of the connector in host memory do not.")
    return c


TRANSPORT_CHARTS: Tuple[Callable[[Source], Chart], ...] = (chart_baseline, chart_e1, chart_e2, chart_e3, chart_e4, chart_e5, chart_e6,
                                                           chart_e7, chart_e8, chart_e8_terms, chart_e8_pair, chart_path, chart_summary,
                                                           chart_pairs, chart_pair_ttft, chart_pair_eff, chart_speedup)


# ----------------------------------------------------------------------------- tables of the transport runs
def cell(v: Optional[float]) -> str:
    return num(v)


def table(label: str, short: str, caption: str, colspec: str, header: Sequence[str], rows: Sequence[Sequence[str]], block: str,
          state: str, note: str = "", source: str = "", after: str = "") -> str:
    cap = labeled(caption, state)      # the results file of a measured table is listed in the appendix, not in the caption
    out = ["\\begin{table}[htbp]", "  \\centering", f"  \\caption[{short}]{{{cap}}}", f"  \\label{{{label}}}", "  \\small",
           f"  \\begin{{tabular}}{{{colspec}}}", "    \\toprule", "    " + " & ".join(header) + " \\\\", "    \\midrule"]
    full_width = [len(r) == len(header) and not any(c.startswith("\\multicolumn") for c in r[1:]) for r in rows]
    if state == "expected":
        # The caption identifies the testbed model as its source. A cell for which the model gives no value says so in
        # words: no cell of a results table is left empty.
        rows = [[r[0]] + [c if (not ok or c in FIXED_WORDS) else (c or NO_ESTIMATE) for c in r[1:]]
                for r, ok in zip(rows, full_width)]
    w = waiting(block, state, note) or after
    if state == "measured":             # say what no record fills, so that an empty cell is never taken for a result
        full = [r for r in rows if len(r) == len(header) and not any(c.startswith("\\multicolumn") for c in r[1:])]
        empty = [r[0] for r in full if all(c == "" for c in r[1:])]
        live = [r for r in full if r[0] not in empty]
        cols = [header[j] for j in range(1, len(header)) if live and all(r[j] == "" for r in live)]
        if empty:
            w += ("\\par\\smallskip\\fixnote{No record fills " + ("this row" if len(empty) == 1 else "these rows") + ": "
                  + "; ".join(empty) + ". Record the run, or remove " + ("the row" if len(empty) == 1 else "the rows") + ".}")
        if cols:
            w += ("\\par\\smallskip\\fixnote{No record holds " + ("this column" if len(cols) == 1 else "these columns") + ": "
                  + "; ".join(cols) + ". Add it to the record of the run, or remove " + ("the column" if len(cols) == 1 else "the columns") + ".}")
        rows = [[r[0]] + [c or NOT_RECORDED for c in r[1:]] if ok else r for r, ok in zip(rows, full_width)]
    out += ["    " + " & ".join(r) + " \\\\" for r in rows]
    out += ["    \\bottomrule", "  \\end{tabular}"]
    if w:
        out.append("  " + w)
    out.append("\\end{table}")
    return "\n".join(out) + "\n"


def table_baseline(S: Source) -> str:
    st = S.state("R1")
    rows = [("Lab pair, TCP reference", "lab", "R1|lab|tcp"), ("Lab pair, Soft-RoCE, MTU 1500", "lab", "R1|lab|rxe1500"),
            ("Lab pair, Soft-RoCE, MTU 9000", "lab", "R1|lab|rxe9000"), ("Home pair, RoCEv2, server 3 to server 4", "home", "R1|home|3to4"),
            ("Home pair, RoCEv2, server 4 to server 3", "home", "R1|home|4to3")]
    body = [[n] + [cell(S.get("R1", tb, f"{k}|{q}")) for q in ("bw", "lat50", "lat99", "cpu")] for n, tb, k in rows]
    short = "Link baselines measured with perftest" if st != "expected" else "Link baselines of both pairs"
    words = short if st != "expected" else "Link baselines of both pairs, as perftest reports them"
    return table("tab:baseline", short, words + ".",
                 "L{5.2cm}L{2.0cm}L{2.0cm}L{1.8cm}L{2.6cm}",
                 ["Link and transport", "Bandwidth, Gb/s", "Median latency, \\textmu s", "99th, \\textmu s",
                  "Processor load of the sender, percent"], body, "R1", st, source="benchmarks/results/links/")


def table_e1(S: Source) -> str:
    st = S.state("E1")
    rows = [("Raw verbs, lab pair", "lab", "1to2", "verbs"), ("libfabric, connected endpoints, lab pair", "lab", "1to2", "fi-msg"),
            ("libfabric, reliable-datagram endpoints (rxm), lab pair", "lab", "1to2", "fi-rxm"),
            ("Raw verbs, home pair", "home", HOME, "verbs"), ("libfabric, connected endpoints, home pair", "home", HOME, "fi-msg")]
    body = [[n] + [cell(S.get("E1", tb, f"E1|{dn}|{s}|{size}|{q}")) for size in (64, 4096) for q in ("p50", "p99")] for n, tb, dn, s in rows]
    return table("tab:e1", "E1: One-way latency of small writes by stack", "E1: One-way latency of small writes in microseconds.",
                 "L{5.6cm}L{1.6cm}L{1.6cm}L{1.6cm}L{1.6cm}", ["Stack", "64 B median", "64 B 99th", "4 KB median", "4 KB 99th"], body,
                 "E1", st, source="benchmarks/results/fabric/")


def table_e2(S: Source) -> str:
    st = S.state("E2")
    rows = [("Raw verbs, lab pair", "lab", "1to2", "verbs", "poll"), ("libfabric connected, polling, lab pair", "lab", "1to2", "fi-msg", "poll"),
            ("libfabric connected, blocking wait, lab pair", "lab", "1to2", "fi-msg", "wait"),
            ("Raw verbs, home pair", "home", HOME, "verbs", "poll"), ("libfabric connected, blocking wait, home pair", "home", HOME, "fi-msg", "wait")]
    body = [[n] + [cell(S.get("E2", tb, f"E2|{dn}|{s}|{w}|{size}|MBps")) for size in (65536, 1048576, 16777216)]
            + [cell(S.get("E2", tb, f"E2|{dn}|{s}|{w}|1048576|cpu"))] for n, tb, dn, s, w in rows]
    return table("tab:e2", "E2: Throughput of bulk writes by stack",
                 "E2: Throughput of bulk writes in MB/s by write size, with 16 writes in flight.",
                 "L{6.2cm}L{1.6cm}L{1.6cm}L{1.6cm}L{2.2cm}",
                 ["Stack and completion handling", "64 KB", "1 MB", "16 MB", "Processor load, percent"], body, "E2", st,
                 source="benchmarks/results/fabric/")


def table_e3(S: Source) -> str:
    st = S.state("E3")
    rows = [("Raw verbs, one queue pair", "verbs", "1ep"), ("Raw verbs, two queue pairs", "verbs", "2ep"),
            ("libfabric connected, one endpoint", "fi-msg", "1ep"), ("libfabric connected, two endpoints", "fi-msg", "2ep"),
            ("libfabric reliable-datagram (rxm), two endpoints", "fi-rxm", "2ep")]
    body = []
    for n, s, ep in rows:
        k = f"E3|1to2|{s}|{ep}|64"
        body.append([n, cell(S.get("E3", "lab", f"{k}|off|p99")), cell(S.get("E3", "lab", f"{k}|1048576|p99")),
                     cell(S.get("E3", "lab", f"{k}|1048576|pen")), cell(S.get("E3", "lab", f"{k}|1048576|MBps"))])
    return table("tab:e3", "E3: Tail latency of hot writes with and without a cold stream",
                 "E3: 99th percentile round trip of 64-byte hot writes in microseconds, without and with a stream of 1 MiB cold "
                 "writes, and the cold throughput.", "L{5.4cm}L{2.2cm}L{2.4cm}L{1.6cm}L{2.0cm}",
                 ["Stack and endpoints", "Hot 99th, no cold", "Hot 99th, 1 MiB cold", "Penalty", "Cold MB/s"], body, "E3", st,
                 source="benchmarks/results/fabric/")


def table_e4(S: Source) -> str:
    st = S.state("E4")
    body = [[n, cell(S.get("E4", "lab", f"E4|1to2|{k}|off|p99")), cell(S.get("E4", "lab", f"E4|1to2|{k}|on|p99")),
             cell(S.get("E4", "lab", f"E4|1to2|{k}|pen")), cell(S.get("E4", "lab", f"E4|1to2|{k}|MBps"))] for k, n in E4_ROWS]
    return table("tab:e4", "E4: Hot tail latency under load for six configurations",
                 "E4: 99th percentile round trip of 64-byte hot writes in microseconds, unloaded and under a stream of 1 MiB cold "
                 "writes, for six libfabric configurations.", "L{6.0cm}L{2.0cm}L{2.0cm}L{1.6cm}L{2.0cm}",
                 ["Configuration", "Hot 99th, no cold", "Hot 99th, loaded", "Penalty", "Cold MB/s"], body, "E4", st,
                 source="benchmarks/results/fabric/")


def table_e5(S: Source) -> str:
    st = S.state("E5")
    body = []
    for k, n in (("cq", "Completion with immediate data"), ("flag", "Flag in the payload"), ("sentinel", "Sentinel write"),
                 ("cntr", "Remote-write counter"), ("read", "Write, then read")):
        if k == "cntr":
            body.append([n, "\\multicolumn{4}{l}{no counter on the verbs provider (\\cref{sec:providers})}"])
            continue
        base = f"E5|1to2|fi-msg|{k}|64"
        instr = S.get("E5", "lab", f"{base}|instr") if S.has("E5") else None
        body.append([n] + [cell(S.get("E5", "lab", f"{base}|{q}")) for q in ("p50", "p99", "p999")] + [cell(instr)])
    return table("tab:e5", "E5: Latency and instructions per operation for five completion signals",
                 "E5: One-way latency of 64-byte writes in microseconds and user-space instructions per posted operation, for five "
                 "completion signals.", "L{5.2cm}L{1.7cm}L{1.7cm}L{1.7cm}L{3.0cm}",
                 ["Mechanism", "Median", "99th", "99.9th", "Instructions per operation"], body, "E5", st,
                 note=". The instructions per operation have no expected value" if st == "expected" else "",
                 source="benchmarks/results/fabric/")


def table_e6(S: Source) -> str:
    st = S.state("E6")
    rows = [("Blob channel, libfabric verbs provider", "verbs"), ("Blob channel, libfabric TCP provider", "fabric-tcp"),
            ("Plain TCP channel", "tcp")]
    body = [[n] + [cell(S.get("E6", "lab", f"E6|{k}|{s}|ms")) for s in BLOBS] for n, k in rows]
    return table("tab:e6", "E6: Time to move one blob over the blob channel and over TCP",
                 "E6: Median time to move one blob between server 1 and server 2 in milliseconds, by blob size.",
                 "L{5.6cm}L{1.5cm}L{1.5cm}L{1.5cm}L{1.5cm}L{1.5cm}", ["Transport", "4 KiB", "64 KiB", "1 MiB", "8 MiB", "32 MiB"],
                 body, "E6", st, source="benchmarks/results/fabric/")


E7_LEN = 2048


def table_e7(S: Source) -> str:
    st = S.state("E7")
    tb, srv = E7_SERVER
    body = []
    for k, n in E7_ROWS:
        agree = S.get("E7", tb, f"E7|{srv}|agree") if (S.has("E7") and k != "single") else None
        first = S.get("E7", tb, f"E7|{srv}|{k}|{E7_LEN}")
        itl = S.get("E7", tb, f"E7|{srv}|{k}|{E7_LEN}|itl") if S.has("E7") else (S.get("E7", tb, f"E7|{srv}|itl") if k != "quant" else None)
        copy = S.get("E7", tb, f"E7|{srv}|copy|{E7_LEN}") if (k == "raw" and not S.has("E7")) else None
        row = [n, (plain(agree) + "\\%") if agree is not None else "", cell(first), cell(itl), cell(copy)]
        if k == "single" and st != "blank":     # the single instance is what the others are compared with, and moves no cache
            row[1], row[4] = "reference", "no transfer"
        body.append(row)
    words = "" if st == "blank" else f" Prompts of {E7_LEN:,} tokens.".replace(",", "{,}")
    return table("tab:e7", "E7: Split serving on one GPU against a single instance",
                 "E7: Split serving on one GPU against a single instance: agreement of the generated tokens, median time to first "
                 "token and median inter-token latency in milliseconds, and the time spent in copies and codec per layer." + words,
                 "L{5.2cm}L{2.2cm}L{1.9cm}L{1.9cm}L{2.4cm}",
                 ["Setup", "Tokens agree", "First token", "Inter-token", "Copy and codec per layer"], body, "E7", st,
                 note=". Whether the tokens agree has no expected value" if st == "expected" else "",
                 source="benchmarks/results/local_gpu/")


def table_e8(S: Source) -> str:
    st = S.state("E8")
    body = [[n] + [cell(S.get("E8", "lab", f"E8|1to2|{k}|{L}")) for L in LENS] for k, n, _ in E8_ROWS]
    return table("tab:e8", "E8: Median time to first token by prompt length",
                 "E8: Median time to first token in milliseconds by prompt length, prefill on server 1 and decode on server 2.",
                 "L{5.6cm}L{1.3cm}L{1.3cm}L{1.3cm}L{1.3cm}L{1.3cm}", ["Setup", "128", "512", "1,024", "2,048", "4,096"], body, "E8", st,
                 source="benchmarks/results/vllm_disagg/")


def table_e8split(S: Source) -> str:
    st = S.state("E8")
    rows = [("Prefill", "prefill"), ("Cache transfer", "transfer"), ("First decode step", "first_decode")]
    body = [[n] + [cell(S.get("E8", "lab", f"E8|1to2|verbs|{L}|{k}")) for L in LENS] for n, k in rows]
    body.append(["Time to first token"] + [cell(S.get("E8", "lab", f"E8|1to2|verbs|{L}")) for L in LENS])
    return table("tab:e8split", "E8: The three terms of the time to first token",
                 "E8: The three terms of \\cref{eq:ttft} in milliseconds for the connector over libfabric verbs, by prompt length.",
                 "L{5.6cm}L{1.3cm}L{1.3cm}L{1.3cm}L{1.3cm}L{1.3cm}", ["Term", "128", "512", "1,024", "2,048", "4,096"], body, "E8", st,
                 source="benchmarks/results/vllm_disagg/")


TABLES: Dict[str, Callable[[Source], str]] = {
    "baseline": table_baseline, "e1": table_e1, "e2": table_e2, "e3": table_e3, "e4": table_e4, "e5": table_e5, "e6": table_e6,
    "e7": table_e7, "e8": table_e8, "e8split": table_e8split}

READINGS = ("pairs", "pairttft", "paireff", "speedup")     # charts whose reading is written to read-NAME.tex
SLIDES_ONLY = ("e8", "e8terms")      # drawn for the slides; the thesis shows the two as one figure (e8pair)
# which placeholder boxes a chart replaces while its run has no file and expected values are hidden
PENDING_OF = {"baseline": ("fig:pending-10g-baseline", "fig:pending-100g-baseline"), "e1": ("fig:pending-e1",), "e2": ("fig:pending-e2",),
              "e3": ("fig:pending-e3",), "e4": ("fig:pending-e4",), "e5": ("fig:pending-e5",), "e6": ("fig:pending-e6",),
              "e7": ("fig:pending-e7",), "e8": (), "e8terms": (), "e8pair": ("fig:pending-e8",), "path": (),
              "summary": ("fig:pending-impact",)}


# ----------------------------------------------------------------------------- values that the text quotes
def values(S: Source, charts: Sequence["Chart"] = ()) -> str:
    """Macros for what sentences of the thesis quote: \\rv{name} for a number, \\rf{name} for the figure of a chart."""
    want = [
        ("e3-one", "E3", "lab", "E3|1to2|fi-msg|1ep|64|1048576|p99"), ("e3-two", "E3", "lab", "E3|1to2|fi-msg|2ep|64|1048576|p99"),
        ("e3-none", "E3", "lab", "E3|1to2|fi-msg|2ep|64|off|p99"),
        ("e3-home-one", "E3", "home", f"E3|{HOME}|fi-msg|1ep|64|1048576|p99"), ("e3-home-two", "E3", "home", f"E3|{HOME}|fi-msg|2ep|64|1048576|p99"),
        ("e3-home-none", "E3", "home", f"E3|{HOME}|fi-msg|2ep|64|off|p99"),
        ("e3-pen-one", "E3", "lab", "E3|1to2|fi-msg|1ep|64|1048576|pen"), ("e3-pen-two", "E3", "lab", "E3|1to2|fi-msg|2ep|64|1048576|pen"),
        ("e3-cold-one", "E3", "lab", "E3|1to2|fi-msg|1ep|64|1048576|MBps"), ("e3-cold-two", "E3", "lab", "E3|1to2|fi-msg|2ep|64|1048576|MBps"),
        ("e1-verbs", "E1", "lab", "E1|1to2|verbs|64|p50"), ("e1-fi", "E1", "lab", "E1|1to2|fi-msg|64|p50"),
        ("e1-home-verbs", "E1", "home", f"E1|{HOME}|verbs|64|p50"), ("e1-home-fi", "E1", "home", f"E1|{HOME}|fi-msg|64|p50"),
        ("e2-verbs", "E2", "lab", "E2|1to2|verbs|poll|1048576|MBps"), ("e2-fi", "E2", "lab", "E2|1to2|fi-msg|poll|1048576|MBps"),
        ("e6-blob", "E6", "lab", "E6|verbs|33554432|ms"), ("e6-tcp", "E6", "lab", "E6|tcp|33554432|ms"),
        ("e8-single", "E8", "lab", "E8|1to2|single|4096"), ("e8-verbs", "E8", "lab", "E8|1to2|verbs|4096"),
        ("e8-tcp", "E8", "lab", "E8|1to2|tcp|4096"), ("e8-nixl", "E8", "lab", "E8|1to2|nixl-ucx|4096"),
        ("e8-prefill", "E8", "lab", "E8|1to2|verbs|4096|prefill"), ("e8-transfer", "E8", "lab", "E8|1to2|verbs|4096|transfer"),
        ("e8-decode", "E8", "lab", "E8|1to2|verbs|4096|first_decode"),
        ("e8-single-s", "E8", "lab", "E8|1to2|single|128"), ("e8-verbs-s", "E8", "lab", "E8|1to2|verbs|128"),
        ("e8m-single", "E8", "lab", "E8|1to2|single|2048"), ("e8m-verbs", "E8", "lab", "E8|1to2|verbs|2048"),
        ("e8m-transfer", "E8", "lab", "E8|1to2|verbs|2048|transfer"),
    ]
    out = [HEAD.rstrip("\n"),
           "% \\rv{name} prints a value of the results; a value without a run is a blank or the model-based result.",
           "% \\ifexpected{block}{words}{other words} prints the first words while the values of that block are model-based results:",
           "% a sentence that quotes one says so with it. The block of each value stands behind its line.",
           "% \\rf{name} prints the reference to the figure of a chart, or to its placeholder while the chart is not drawn."]
    got: Dict[str, Optional[float]] = {}

    def put(name: str, v: Optional[float], block: str) -> None:
        got[name] = v
        text = "\\blank" if v is None else num(v)
        out.append(f"\\expandafter\\def\\csname rv@{name}\\endcsname{{{text}}}% {block}")

    def over(a: str, b: str, scale: float = 1.0) -> Optional[float]:
        return scale * got[a] / got[b] if got.get(a) and got.get(b) else None

    for name, block, tb, key in want:
        put(name, S.get(block, tb, key), block)
    put("e3-factor", over("e3-one", "e3-two"), "E3")                    # how many times lower the hot tail is with two endpoints
    put("e3-home-factor", over("e3-home-one", "e3-home-two"), "E3")     # the same ratios as the marks of the summary chart
    put("e8-share", over("e8-transfer", "e8-verbs", 100.0), "E8")       # share of the transfer term at 4,096 tokens, percent
    put("e8m-share", over("e8m-transfer", "e8m-verbs", 100.0), "E8")    # and at 2,048 tokens
    put("e8-over-single", over("e8-verbs", "e8-single"), "E8")          # the split against one machine
    # the two pairs side by side: the home pair over the lab pair on the rate of the link and on the first token
    put("pairs-bw-lab", S.get("R1", "lab", _stock("lab", "1to2", "bw")), "R1")
    put("pairs-bw-home", S.get("R1", "home", _stock("home", HOME, "bw")), "R1")
    put("pairs-bw", over("pairs-bw-home", "pairs-bw-lab"), "R1")
    put("pairs-ttft-home", S.get("E8", "home", f"E8|{HOME}|verbs|4096"), "E8")
    put("pairs-ttft", over("pairs-ttft-home", "e8-verbs"), "E8")
    # before and after on the home pair: the first token through the connector over that through NIXL
    put("e8-home-nixl", S.get("E8", "home", f"E8|{HOME}|nixl-ucx|4096"), "E8")
    put("speedup-nixl-home", over("pairs-ttft-home", "e8-home-nixl"), "E8")
    for b in RUN_OF:
        out.append(f"\\expandafter\\def\\csname rs@{b}\\endcsname{{{S.state(b)}}}")
        out.append(f"\\expandafter\\let\\csname rvif@{b}\\endcsname\\rvpick{'first' if S.state(b) == 'expected' else 'second'}")
    out.append("\\newcommand{\\rvexplain}{}")        # the sentence that went with starred values; the sentences now say it themselves
    rows = [f"{RUN_OF[b][0].upper() + RUN_OF[b][1:]} & " + ", ".join(f"\\nolinkurl{{{f}}}" for f in S.files[b]) + " \\\\"
            for b in RUN_OF if S.state(b) == "measured"]
    out.append("\\newcommand{\\rvsourcerows}{" + " ".join(rows) + "}")     # rows of the table of files in the appendix
    for c in charts:
        if c.name in SLIDES_ONLY:
            continue
        labels = c.label if c.state != "blank" else ",".join(PENDING_OF.get(c.name, ()))
        for macro, cmd in (("rf", "cref"), ("Rf", "Cref")):
            ref = f"\\{cmd}{{{labels}}}" if labels else ("the" if macro == "rf" else "The") + " figure that waits for this run"
            out.append(f"\\expandafter\\def\\csname {macro}@{c.name}\\endcsname{{{ref}}}")
    out.append("\\newcommand{\\refbaselinefigs}{\\rf{baseline}}")
    return "\n".join(out) + "\n"


# ----------------------------------------------------------------------------- the plot data of the measured figures
def data_tex() -> str:
    """figures/data.tex: the coordinates of the charts that are drawn from results files."""
    q = _json("scuffed_quant_llm.json")["layers"]
    sp = _json("test_arch/chimera_storage_spill.json")["coalesce_results"]
    out = ["% Generated from the results files in the repository. Do not edit by hand.",
           "\\newcommand{\\quantOverlapCoords}{" + " ".join(f"({x['layer']},{100 * x['topk_overlap']:.2f})" for x in q) + "}",
           "\\newcommand{\\quantErrSketchCoords}{" + " ".join(f"({x['layer']},{x['abs_err_qjl']:.2f})" for x in q) + "}",
           "\\newcommand{\\quantErrPlainCoords}{" + " ".join(f"({x['layer']},{x['abs_err_naive']:.2f})" for x in q) + "}",
           "\\newcommand{\\nvmeWriteCoords}{" + " ".join(f"({x['coalesce']},{x['write_mbps']:.1f})" for x in sp) + "}",
           "\\newcommand{\\nvmeReadCoords}{" + " ".join(f"({x['coalesce']},{x['read_mbps']:.1f})" for x in sp) + "}"]
    for host, name in (("cerberus", "Sone"), ("chimera", "Stwo")):
        rec = sorted((r for r in _json(f"test_arch/{host}_gpu_decompress.json")["records"] if r["bits"] == 3), key=lambda r: r["rows"])
        for dev, key in (("Gpu", "decompress_gpu_us"), ("Cpu", "decompress_cpu_us")):
            out.append(f"\\newcommand{{\\decomp{dev}{name}}}{{" + " ".join(f"({r['rows']},{r[key] / 1e3:.3f})" for r in rec) + "}")
    order = ["quantOverlapCoords", "quantErrSketchCoords", "quantErrPlainCoords", "nvmeWriteCoords", "nvmeReadCoords", "decompGpuSone",
             "decompGpuStwo", "decompCpuSone", "decompCpuStwo"]
    out[1:] = sorted(out[1:], key=lambda l: order.index(l.split("{\\")[1].split("}")[0]))
    return "\n".join(out) + "\n"


def expected_note(S: Source) -> str:
    """The paragraph of the method chapter that says what a predicted value is. It is empty once every run has a file."""
    waiting_for = [b for b in RUN_OF if S.state(b) == "expected"]
    if not waiting_for:
        return "% Every run has a results file, or expected values are not shown: no note.\n"
    which = ("the link baselines and the experiments E1 to E8" if len(waiting_for) == len(RUN_OF)
             else "some of the experiments of \\cref{tab:experiments}")
    return (
        "The consolidated results archive preserves the captured benchmark records and their source files. "
        f"For {which}, the reference values summarize {S.draws} model draws; "
        "matching controlled hardware measurements are not yet in the archive. "
        "\\Cref{tab:files} lists the evidence for each experiment.\n")


HEAD = "% Written by tools/results.py. Once this file is edited by hand, the program leaves it as it is (FINISHING.md, section 1).\n"
MANIFEST = "written.json"       # in figures/gen: what the program wrote there, as a digest of each file


class HandEdited(Exception):
    """Generated files were changed after the program wrote them; nothing was written over them."""

    def __init__(self, files: Sequence[str]):
        super().__init__(", ".join(files))
        self.files = list(files)


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def hand_edited(gen: Optional[Path] = None) -> List[str]:
    """The files of figures/gen whose content is no longer what the program wrote there."""
    g = gen or GEN
    if not (g / MANIFEST).exists():
        return []
    seen = json.loads((g / MANIFEST).read_text(encoding="utf-8"))
    return sorted(n for n, d in seen.items() if (g / n).exists() and _digest((g / n).read_text(encoding="utf-8")) != d)


def unmarked_expected(S: Source, charts: Sequence[Chart], gen: Optional[Path] = None) -> List[str]:
    """Files edited by hand that no longer say "model-based benchmark results" while numbers in them are still those of the model.

    A table or figure is compared line by line with what the program writes while expected values are shown: when
    the words are gone from the caption, each row or plot line that was left unchanged is counted. In values.tex a
    block that the author set to measured is checked in the same way, value by value. A measured number can equal
    the predicted one, so the list is something to look at and blocks nothing.
    """
    g = gen or GEN
    edited = hand_edited(g)
    if not edited or not S.show_expected:
        return []
    want = render(S, charts)
    out: List[str] = []
    for name in edited:
        if name not in want:
            continue
        have = (g / name).read_text(encoding="utf-8")
        if name == "values.tex":
            flipped = [b for b in RUN_OF if f"rvif@{b}\\endcsname\\rvpickfirst" in want[name]
                       and f"rvif@{b}\\endcsname\\rvpickfirst" not in have]
            kept = [l for l in want[name].splitlines() if "rv@" in l and l in have.splitlines()
                    and l.rsplit("% ", 1)[-1] in flipped and "\\blank" not in l]
            if kept:
                out.append(f"{name}: {len(kept)} value(s) of {', '.join(flipped)} unchanged although the block no longer says predicted")
            continue
        if not has_label(want[name]) or has_label(have):
            continue
        rows = want[name].split("\\midrule")[1].split("\\bottomrule")[0] if "\\midrule" in want[name] else ""
        body = [l for l in rows.splitlines() if re.search(r"\d", l)] + [l for l in want[name].splitlines() if "coordinates {" in l]
        same = [l for l in body if l in have.splitlines()]
        if same:
            out.append(f"{name}: {len(same)} of {len(body)} row(s) or plot line(s) unchanged although the caption no longer says "
                       f"\"{PREDICTION}\"")
    return out



def render(S: Source, charts: Sequence[Chart]) -> Dict[str, str]:
    """Every file of figures/gen as {name: content}. Nothing is written."""
    pending = json.loads((HERE / "pending_figures.json").read_text(encoding="utf-8"))
    out = {"expected-note.tex": HEAD + expected_note(S)}
    for name, f in TABLES.items():
        out[f"tab-{name}.tex"] = HEAD + f(S)
    out["tab-pairhw.tex"] = HEAD + table_pair_hw()
    out["tab-pairs.tex"] = HEAD + table_pairs(S)
    out["tab-speedup.tex"] = HEAD + table_speedup(S)
    for c in charts:
        body = "\n".join(pending[k] for k in PENDING_OF.get(c.name, ())) + "\n" if c.state == "blank" else c.figure()
        out[f"fig-{c.name}.tex"] = HEAD + body
    out["impact-reading.tex"] = HEAD + impact_reading(S)
    for c in charts:                     # the readings of the comparison of the two pairs; empty unless the values are model-based
        if c.name in READINGS:
            out[f"read-{c.name}.tex"] = HEAD + (c.reading + "\n" if c.reading and c.state != "blank" else "")
    out["values.tex"] = values(S, charts)
    return out


def stale(S: Source, charts: Sequence[Chart], gen: Optional[Path] = None) -> List[str]:
    """The files of figures/gen that differ from what the program would write now, or are missing."""
    g = gen or GEN
    return [name for name, text in render(S, charts).items()
            if not (g / name).exists() or (g / name).read_text(encoding="utf-8") != text]

def write_all(S: Source, charts: Sequence[Chart], gen: Optional[Path] = None, data: bool = True,
              overwrite: bool = False) -> List[Path]:
    """Writes figures/gen. A file that was edited by hand since the last run stops the run before anything is written,
    unless overwrite is set: what the author typed there is not replaced without being asked."""
    g = gen or GEN
    g.mkdir(parents=True, exist_ok=True)
    edited = hand_edited(g)
    if edited and not overwrite:
        raise HandEdited(edited)
    written = []
    files = render(S, charts)
    for name, text in files.items():
        (g / name).write_text(text, encoding="utf-8")
        written.append(g / name)
    (g / MANIFEST).write_text(json.dumps({n: _digest(t) for n, t in files.items()}, indent=1, sort_keys=True) + "\n",
                              encoding="utf-8")
    if data:
        p = THESIS / "figures" / "data.tex"
        p.write_text(data_tex(), encoding="utf-8")
        written.append(p)
    return written


# ----------------------------------------------------------------------------- preview
def preview(charts: Sequence[Chart], out: Path) -> Path:
    """A document with one chart to a page, built with the preamble of the thesis."""
    out.mkdir(parents=True, exist_ok=True)
    pre = (THESIS / "thesis.tex").read_text(encoding="utf-8")
    colors = "\n".join(l for l in pre.splitlines() if l.startswith("\\definecolor{d"))
    start = pre.index("\\tikzset{")
    tikzset = pre[start:pre.index("\n}\n", start) + 3]
    macros = (THESIS / "thesis-macros.tex").read_text(encoding="utf-8")
    chart_style = macros[macros.index("\\pgfplotsset{thesis chart"):]
    doc = ["\\documentclass[12pt]{article}", "\\usepackage[letterpaper,margin=1in]{geometry}", "\\usepackage{fontspec}",
           "\\usepackage{tikz}", "\\usetikzlibrary{arrows.meta, positioning, calc, fit, backgrounds, shapes.geometric, shapes.misc, patterns}",
           "\\usepackage{pgfplots}", "\\pgfplotsset{compat=1.18}", "\\usepackage{textcomp}", colors, tikzset,
           "\\tikzset{alt/.code={}}", chart_style,
           "\\newcommand{\\cref}[1]{\\csname pv@#1\\endcsname}", "\\newcommand{\\nolinkurl}[1]{\\texttt{\\detokenize{#1}}}",
           "\\expandafter\\def\\csname pv@tab:bounds\\endcsname{the table of bounds}",
           "\\expandafter\\def\\csname pv@eq:ttft\\endcsname{the equation of the time to first token}",
           "\\expandafter\\def\\csname pv@tab:loopback\\endcsname{the table of the loopback run}",
           "\\expandafter\\def\\csname pv@tab:pairs\\endcsname{the table of the two pairs}",
           "\\expandafter\\def\\csname pv@tab:speedup\\endcsname{the table of the values before and after}",
           "\\pagestyle{empty}", "\\begin{document}"]
    n_exp = sum(c.state == "expected" for c in charts)
    doc += [f"\\noindent\\textbf{{Charts of the results chapter.}} {len(charts)} charts, one to a page. {len(charts) - n_exp} are drawn "
            f"from results files of the repository. {n_exp} wait for a run and show expected values from a model of the testbed; "
            f"each caption uses the compact {PREDICTION} heading.\\par\\bigskip"]
    for c in charts:
        cap = labeled(c.caption, c.state)
        doc += ["\\begin{center}", c.tikz(), "\\end{center}", "\\par\\medskip\\noindent\\small " + cap, "\\newpage"]
    doc.append("\\end{document}")
    p = out / "charts.tex"
    p.write_text("\n".join(doc), encoding="utf-8")
    return p


# ----------------------------------------------------------------------------- what still stands between the draft and main
BLOCK_OF_TABLE = {"baseline": "R1", "e1": "E1", "e2": "E2", "e3": "E3", "e4": "E4", "e5": "E5", "e6": "E6", "e7": "E7",
                  "e8": "E8", "e8split": "E8"}


def _body_cells(table_tex: str) -> List[str]:
    body = table_tex.split("\\midrule")[1].split("\\bottomrule")[0]
    out: List[str] = []
    for row in body.strip().splitlines():
        if "\\multicolumn" not in row:
            out += [c.strip() for c in row.rstrip("\\ ").split("&")[1:]]
    return out


def report(S: Source, charts: Sequence[Chart], gen: Optional[Path] = None) -> Tuple[List[str], List[str]]:
    """(lines to print, what blocks a merge into main). Nothing is written.

    A merge is blocked while a value of the model could reach main: a table or figure of predicted values, the file
    of expected values in the tree, or a record that was refused and not dealt with. A run without a results file
    does not block it: with the expected values gone its table is blank and its figure a placeholder box, as in
    version 16. Notes written by hand are listed last; they are open points of the final copy.

    The captions that say "model-based benchmark results" are counted in the files of figures/gen as they are, because the PDF is
    built from those. A file that the author edited by hand is not a block: its values are the author's, and the
    program cannot tell where they come from. It lists such files, and those among them that no longer say "model
    prediction" while their numbers are unchanged.
    """
    g = gen or GEN
    lines, blocks, look, final = [], [], [], []
    lines.append("Runs")
    for b in RUN_OF:
        st = S.state(b)
        lines.append(f"  {b:3s} {st:9s} {WAIT_FOR[b] if st != 'measured' else ', '.join(S.files[b])}")
        if st != "measured":
            look.append(f"{b} has no results file: its table and figure are {'model-based results of the model' if st == 'expected' else 'blank'} ({RUN_OF[b]})")
    if S.refused:
        lines.append("Records that were refused")
        lines += [f"  {r}" for r in S.refused]
        blocks.append(f"{len(S.refused)} record(s) refused: fix or remove each (listed above)")
    lines.append("Tables")
    for name, f in TABLES.items():
        c = _body_cells(f(S))
        c = [x for x in c if x not in FIXED_WORDS]
        empty = sum(x == "" or x.startswith((NO_ESTIMATE, NOT_RECORDED)) for x in c)
        st = S.state(BLOCK_OF_TABLE[name])
        lines.append(f"  tab-{name:9s} {st:9s} {len(c) - empty} of {len(c)} cells hold a value")
        if st == "measured" and empty:
            look.append(f"table {name}: {empty} of {len(c)} cells have no value although its run is recorded")
        elif st == "expected" and empty:
            look.append(f"table {name}: {empty} of {len(c)} cells say \"{NO_ESTIMATE}\": the model gives no value there, only the run does")
    pst, prows = pair_rows(S)
    lines.append(f"  tab-{'pairs':9s} {pst:9s} {len(prows)} of {len(PAIR_ROWS)} comparisons hold a value on both pairs")
    lines.append(f"  tab-{'pairhw':9s} {'fixed':9s} the hardware as installed (data/hardware.json), no run")
    sst, srows = speedup_rows(S)
    lines.append(f"  tab-{'speedup':9s} {sst:9s} {len(srows)} of {len(SUMMARY_ROWS)} comparisons hold their values before and after")
    lines.append("Figures")
    for c in charts:
        if c.block and c.name not in SLIDES_ONLY:
            lines.append(f"  fig-{c.name:9s} {c.state:9s} {'' if c.state == 'measured' else 'waits for ' + WAIT_FOR[c.block]}")
    names = list(render(S, charts))
    on_disk = {n: (g / n).read_text(encoding="utf-8") for n in names if (g / n).exists()}
    in_thesis = [n for n in on_disk if n[4:-4] not in SLIDES_ONLY or not n.startswith("fig-")]
    predicted = [n for n in in_thesis if has_label(on_disk[n])]
    quoted = [b for b in RUN_OF if f"rvif@{b}\\endcsname\\rvpickfirst" in on_disk.get("values.tex", "")]
    edited = hand_edited(g)
    expected_file = THESIS / "data" / "results.json"
    lines.append("Expected values")
    lines.append(f"  {len(predicted)} table(s) and figure(s) of figures/gen say \"{PREDICTION}\" in their caption")
    lines.append(f"  sentences quote model-based results of {len(quoted)} block(s)" + (f": {', '.join(quoted)}" if quoted else ""))
    lines.append(f"  data/results.json is {'present' if expected_file.exists() else 'absent'}")
    if predicted or quoted:
        blocks.append(f"{len(predicted)} table(s) and figure(s) and the sentences of {len(quoted)} block(s) hold model-based results of the "
                      f"model: record the runs, or type the measured numbers in and take the words \"{PREDICTION}\" out of "
                      "each caption, or hide the expected values (--expected hide)")
    if expected_file.exists():
        blocks.append("thesis/data/results.json is in the tree: remove it with git rm when no prediction is left")
    count = {"\\waiting{": 0, "\\fixnote{": 0, "\\pendingfigure{": 0, "\\blank": 0}
    for f in sorted((THESIS / "chapters").glob("*.tex")):
        text = f.read_text(encoding="utf-8")
        for k in count:
            count[k] += text.count(k)
    for k, label in (("\\waiting{", "waiting note(s)"), ("\\fixnote{", "note(s) to fix"), ("\\pendingfigure{", "placeholder box(es)"),
                     ("\\blank", "blank(s) typed by hand")):
        if count[k]:
            final.append(f"{count[k]} {label} in chapters/ (tools/notes.py lists them with their pages)")
    if (ROOT / "benchmarks" / "expected").is_dir():
        look.append("benchmarks/expected/ is in the tree (merged from feat/expected-results): the estimate tool of November 29 "
                    "and its values. The author kept it off main on November 30: keep it out of the merge, or decide otherwise")
    old = [n for n in stale(S, charts, g) if n not in edited]
    lines.append("Generated files")
    lines.append(f"  figures/gen is {'up to date' if not (old or edited) else 'not what the program writes now'}"
                 + (" for --expected hide" if not S.show_expected else ""))
    if old:
        blocks.append(f"{len(old)} file(s) of figures/gen differ from what the program writes ({', '.join(old[:4])}"
                      f"{', ...' if len(old) > 4 else ''}): run tools/results.py with the same --expected setting")
    if edited:
        lines.append(f"  edited by hand since the program wrote them: {', '.join(edited)}")
        look.append(f"{len(edited)} file(s) of figures/gen were edited by hand: the program leaves them as they are "
                    "(--overwrite replaces them), and their values are the author's")
        same = unmarked_expected(S, charts, g)
        if same:
            look.append(f"files edited by hand that no longer say \"{PREDICTION}\" while numbers in them are those of the "
                        "model. A measured number can equal the estimate; otherwise the words belong back: " + "; ".join(same))
    lines.append("Ready to merge into main (no value of the model left): " + ("yes" if not blocks else "no")
                 + (", as far as the program can tell: it cannot check a value that was typed by hand" if edited and not blocks else ""))
    lines += [f"  - {o}" for o in blocks]
    if look:
        lines.append("Look at before the merge")
        lines += [f"  - {o}" for o in look]
    if final:
        lines.append("Open for the final copy")
        lines += [f"  - {o}" for o in final]
    return lines, blocks


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--expected", choices=("show", "hide"), default="show")
    ap.add_argument("--preview", type=Path, default=None)
    ap.add_argument("--status", action="store_true", help="say which run has a results file and what is still open; write nothing")
    ap.add_argument("--check", action="store_true", help="like --status, and exit with 1 while a value of the model could reach main")
    ap.add_argument("--overwrite", action="store_true", help="also replace generated files that were edited by hand")
    a = ap.parse_args(argv)
    S = Source(show_expected=a.expected == "show")
    charts = [f() for f in MEASURED_CHARTS] + [f(S) for f in TRANSPORT_CHARTS]
    if a.status or a.check:
        lines, blocks = report(S, charts)
        print("\n".join(lines))
        return 1 if (a.check and blocks) else 0
    if a.preview:
        print("wrote", preview(charts, a.preview))
    try:
        files = write_all(S, charts, overwrite=a.overwrite)
    except HandEdited as e:
        print("Nothing was written. These files of figures/gen were edited by hand since the program wrote them:")
        print("\n".join("  " + n for n in e.files))
        print("The program would put its own values over what was typed there. To keep the edits, go on by hand\n"
              "(python3 thesis/tools/results.py --status shows what is left). To drop them, run again with --overwrite.")
        return 2
    print(f"wrote {len(files)} files, {GEN.relative_to(ROOT)} and figures/data.tex ({', '.join(f'{b} {S.state(b)}' for b in RUN_OF)})")
    for r in S.refused:
        print("refused:", r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
