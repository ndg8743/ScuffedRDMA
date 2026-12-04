"""Tests of thesis/tools/results.py: the program that builds the tables, charts and quoted values of the results chapter.

What they guard:

- a value without a run is a blank, or carries its mark; it is never printed as if it had been measured;
- a table or chart holds one kind of value only;
- a record that says it is simulated, or that a notebook wrote in local mode, is refused;
- a record of a run replaces the expected values of its block and removes the marks.

The records below are fixtures in the format of the benchmarks with round numbers. They live in a temporary folder.
"""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "thesis" / "tools"))

import results as R  # noqa: E402

STACKS = ("libibverbs RC (native)", "libfabric verbs MSG", "libfabric verbs;ofi_rxm RDM")
RAW = [{"tool": "sf_bench", "hot": "prov=verbs ep=msg domain=rxe0 fabric=10.0.0.0/24"}]


def hol_record(mode="cluster", **extra):
    rows = []
    for stack in STACKS:
        for single in (1, 0):
            for cold_on, cold in ((0, 1048576), (1, 262144), (1, 1048576), (1, 4194304)):
                rows.append({"label": f"{stack} | {'single EP' if single else 'dual EP'}", "single_ep": single, "cold_on": cold_on,
                             "cold_size": cold, "hot_size": 64, "hot_p50_us": 20.0,
                             "hot_p99_us": 100.0 if not cold_on else (4000.0 if single else 120.0),
                             "cold_MBps": 1000.0 if cold_on else 0.0, "n": 20000})
    return {"host": "s1", "mode": mode, "rows": rows, "raw": RAW, **extra}


def ttft_record(label, first, prefill=None, itl=8.0):
    res = [{"prompt_len": n, "ttft_p50_ms": first * n / 4096, "itl_p50_ms": itl,
            "proxy_prefill_p50_ms": None if prefill is None else prefill * n / 4096} for n in R.LENS]
    return {"host": "s1", "mode": "cluster", "label": label, "results": res}


def write(folder: Path, name: str, record: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps(record), encoding="utf-8")


HOSTS = {"s1": 1, "s2": 2, "s3": 3, "s4": 4}
HAS_EXPECTED = (ROOT / "thesis" / "data" / "expected.json").exists()
needs_expected = pytest.mark.skipif(not HAS_EXPECTED, reason="thesis/data/expected.json is removed once every run is recorded")


def source(tmp_path: Path, show=True) -> R.Source:
    return R.Source(show_expected=show, results=tmp_path / "benchmarks" / "results", hosts=HOSTS)


def charts(S: R.Source):
    return [f() for f in R.MEASURED_CHARTS] + [f(S) for f in R.TRANSPORT_CHARTS]


def cells(table: str):
    """The cells of the body of a generated table, without the first column."""
    body = table.split("\\midrule")[1].split("\\bottomrule")[0]
    out = []
    for line in body.strip().splitlines():
        if "\\multicolumn" in line:
            continue
        out += [c.strip() for c in line.rstrip("\\ ").split("&")[1:]]
    return out


# ----------------------------------------------------------------------------- numbers
def test_numbers_have_three_significant_digits():
    assert R.num(6851.2) == "6{,}851"
    assert R.num(77.34) == "77.3"
    assert R.num(0.884) == "0.88"
    assert R.num(None) == ""
    assert R.plain(1224.9) == "1,225"


# ----------------------------------------------------------------------------- no run, expected values hidden
def test_hidden_expected_values_leave_blanks(tmp_path):
    S = source(tmp_path, show=False)
    assert all(S.state(b) == "blank" for b in R.RUN_OF)
    for name, f in R.TABLES.items():
        t = f(S)
        assert all(c == "" for c in cells(t)), name
        assert "Expected" not in t and "rvstar" not in t
    v = R.values(S, charts(S))
    assert "rvstar" not in v
    assert "\\csname rv@e3-one\\endcsname{\\blank}" in v
    assert "\\newcommand{\\rvexplain}{}" in v
    assert R.expected_note(S).startswith("%")
    assert R.impact_reading(S).startswith("%")
    assert all(c.state == "blank" for c in charts(S) if c.block)


# ----------------------------------------------------------------------------- no run, expected values shown
@needs_expected
def test_every_expected_value_carries_its_mark(tmp_path):
    S = source(tmp_path)
    assert all(S.state(b) == "expected" for b in R.RUN_OF)
    for name, f in R.TABLES.items():
        t = f(S)
        assert "Expected values, not measured." in t, name
        assert "not measurements" in t, name
        filled = [c for c in cells(t) if c not in R.FIXED_WORDS]
        assert filled and all(filled), name                     # no cell of a results table is left empty
        assert all(c.endswith("\\rvstar") for c in filled), name
        assert "Source:" not in t, name
    for c in charts(S):
        if not c.block:                      # drawn from a results file of the repository
            assert c.state == "measured" and "expected" not in c.tikz()
            continue
        assert c.state == "expected", c.name
        assert re.search(r"expected,(?: |\\\\)not measured\};", c.tikz()), c.name
        assert "All values in this chart are expected values, not measurements." in c.tikz(), c.name
        assert "Expected values, not measured." in c.figure(), c.name
    v = R.values(S, charts(S))
    for line in v.splitlines():
        if "rv@" in line and "\\blank" not in line:
            assert line.endswith("\\rvstar}"), line
    assert "have not been measured" in v
    assert "It is not a measurement" in R.expected_note(S)


@needs_expected
def test_no_generated_text_uses_the_word_for_the_method_behind_the_values(tmp_path):
    """The thesis calls them expected values from a model; the files that it includes say nothing else."""
    S = source(tmp_path)
    text = "".join(f(S) for f in R.TABLES.values()) + "".join(c.figure() for c in charts(S)) + R.values(S, charts(S))
    text += R.expected_note(S) + R.impact_reading(S)
    assert "simulat" not in text.lower()


# ----------------------------------------------------------------------------- a run replaces its block, and only its block
def test_a_record_of_a_run_replaces_expected_values(tmp_path):
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", hol_record())
    S = source(tmp_path)
    assert S.state("E3") == "measured" and S.state("E1") == ("expected" if HAS_EXPECTED else "blank")
    assert S.files["E3"] == ["benchmarks/results/fabric/s1_hol_blocking.json"]
    t = R.table_e3(S)
    assert "rvstar" not in t and "Expected" not in t
    assert "Source: \\nolinkurl{benchmarks/results/fabric/}" in t
    assert "4{,}000" in t and "40.0" in t                 # the loaded tail on one endpoint and its penalty, 4000 / 100
    c = R.chart_e3(S)
    assert c.state == "measured" and "expected" not in c.tikz()
    v = R.values(S, charts(S))
    assert "\\csname rv@e3-one\\endcsname{4{,}000}" in v
    assert "\\csname rv@e3-factor\\endcsname{33.3}" in v  # 4000 / 120
    if HAS_EXPECTED:
        assert re.search(r"rv@e1-fi\\endcsname\{[0-9.]+\\rvstar\}", v)   # the other blocks keep their marks
    else:
        assert "\\csname rv@e1-fi\\endcsname{\\blank}" in v


def test_a_table_never_holds_both_kinds(tmp_path):
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", hol_record())
    S = source(tmp_path)
    for name, f in R.TABLES.items():
        filled = [c for c in cells(f(S)) if c and c not in R.FIXED_WORDS]
        starred = [c for c in filled if c.endswith("\\rvstar")]
        assert len(starred) in (0, len(filled)), name


def test_the_summary_chart_shows_one_kind_only(tmp_path):
    S = source(tmp_path)
    st, rows = R.summary_rows(S)
    assert (st, len(rows)) == (("expected", len(R.SUMMARY_ROWS)) if HAS_EXPECTED else ("blank", 0))
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", hol_record())
    S = source(tmp_path)
    st, rows = R.summary_rows(S)
    assert st == "measured" and [r[0] for r in rows] == [r[0] for r in R.SUMMARY_ROWS if r[3][0] == "E3"]
    c = R.chart_summary(S)
    assert "expected" not in c.tikz() and "33.3 times ahead" in c.tikz()
    assert "Comparisons that wait for a run are not shown." in c.figure()
    assert R.impact_reading(S).startswith("%")           # the reading of expected values goes when a measured one arrives


def test_repeats_of_a_run_give_the_median(tmp_path):
    d = tmp_path / "benchmarks" / "results" / "fabric"
    for i, tail in enumerate((3000.0, 4000.0, 9000.0)):
        rec = hol_record()
        for r in rec["rows"]:
            if r["single_ep"] and r["cold_on"]:
                r["hot_p99_us"] = tail
        write(d, f"s1_hol_blocking{'' if i == 0 else '_2026120%dT000000Z' % i}.json", rec)
    S = source(tmp_path)
    assert S.get("E3", "lab", "E3|1to2|fi-msg|1ep|64|1048576|p99") == 4000.0
    assert len(S.files["E3"]) == 3


# ----------------------------------------------------------------------------- what is not a result
@pytest.mark.parametrize("record, reason", [
    (hol_record(mode="local"), "smoke test"),
    (hol_record(simulated=True), "simulated"),
    (hol_record(mode="simulated"), "simulated"),
])
def test_records_that_are_not_results_are_refused(tmp_path, record, reason):
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", record)
    S = source(tmp_path)
    assert S.state("E3") != "measured"
    assert any(reason in r for r in S.refused), S.refused
    assert all(c == "" or c.endswith("\\rvstar") for c in cells(R.table_e3(S)))


def test_a_record_from_a_machine_that_is_not_a_server_is_refused(tmp_path):
    rec = hol_record()
    rec["host"] = "desktop"
    write(tmp_path / "benchmarks" / "results" / "fabric", "desktop_hol_blocking.json", rec)
    S = source(tmp_path)
    assert S.state("E3") != "measured"
    assert any("'desktop' is not in thesis/data/hosts.json" in r for r in S.refused), S.refused


def test_the_direction_of_a_run_follows_from_its_host(tmp_path):
    rec = hol_record()
    rec["host"] = "s4"
    write(tmp_path / "benchmarks" / "results" / "fabric", "s4_hol_blocking.json", rec)
    S = source(tmp_path)
    assert S.measured["home"]["E3|4to3|fi-msg|2ep|64|1048576|p99"] == 120.0
    assert not S.measured["lab"]


def test_a_measured_table_names_the_rows_that_no_record_fills(tmp_path):
    rec = hol_record()
    rec["rows"] = [r for r in rec["rows"] if "rxm" not in r["label"]]
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", rec)
    t = R.table_e3(source(tmp_path))
    assert "No record fills this row: libfabric reliable-datagram (rxm), two endpoints." in t


def test_rows_with_an_error_are_not_values(tmp_path):
    rec = hol_record()
    for r in rec["rows"]:
        if r["single_ep"]:
            r["error"] = "timeout"
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", rec)
    S = source(tmp_path)
    assert S.get("E3", "lab", "E3|1to2|fi-msg|1ep|64|1048576|p99") is None
    assert S.get("E3", "lab", "E3|1to2|fi-msg|2ep|64|1048576|p99") == 120.0


# ----------------------------------------------------------------------------- E8: the three terms of a run
def test_the_three_terms_come_from_the_record_of_the_run(tmp_path):
    d = tmp_path / "benchmarks" / "results" / "vllm_disagg"
    write(d, "s1_ttft_single.json", ttft_record("single", 150.0))
    write(d, "s1_ttft_scuffed-fabric-verbs.json", ttft_record("scuffed-fabric-verbs", 480.0, prefill=340.0))
    write(d, "s1_ttft_scuffed-tcp.json", ttft_record("scuffed-tcp", 470.0))
    S = source(tmp_path)
    assert S.state("E8") == "measured"
    lab = S.measured["lab"]
    assert lab["E8|1to2|verbs|4096|prefill"] == 340.0
    assert lab["E8|1to2|verbs|4096|first_decode"] == 8.0
    assert lab["E8|1to2|verbs|4096|transfer"] == pytest.approx(480.0 - 340.0 - 8.0)
    t = R.table_e8split(S)
    assert "rvstar" not in t and "132" in t
    v = R.values(S, charts(S))
    assert "\\csname rv@e8-share\\endcsname{27.5}" in v
    assert "\\csname rv@e8-over-single\\endcsname{3.20}" in v


# ----------------------------------------------------------------------------- the files that the thesis includes
def test_the_plot_data_of_the_measured_figures_is_reproduced():
    assert R.data_tex() == (ROOT / "thesis" / "figures" / "data.tex").read_text(encoding="utf-8")


def test_writing_to_another_folder_leaves_the_thesis_alone(tmp_path):
    S = source(tmp_path, show=False)
    files = R.write_all(S, charts(S), gen=tmp_path / "gen", data=False)
    assert all(tmp_path in p.parents for p in files)
    names = {p.name for p in files}
    assert {"values.tex", "expected-note.tex", "impact-reading.tex", "tab-e3.tex", "fig-e3.tex", "fig-summary.tex"} <= names
    assert "pendingfigure" in (tmp_path / "gen" / "fig-e3.tex").read_text(encoding="utf-8")


# ----------------------------------------------------------------------------- the checks before a merge
def test_generated_files_that_were_edited_by_hand_are_found(tmp_path):
    S = source(tmp_path, show=False)
    ch = charts(S)
    gen = tmp_path / "gen"
    R.write_all(S, ch, gen=gen, data=False)
    assert R.stale(S, ch, gen=gen) == [] and R.hand_edited(gen) == []
    f = gen / "tab-e3.tex"
    f.write_text(f.read_text(encoding="utf-8").replace("\\toprule", "\\toprule % edited"), encoding="utf-8")
    assert R.stale(S, ch, gen=gen) == ["tab-e3.tex"] and R.hand_edited(gen) == ["tab-e3.tex"]
    (gen / "values.tex").unlink()
    assert R.stale(S, ch, gen=gen) == ["tab-e3.tex", "values.tex"]
    assert R.hand_edited(gen) == ["tab-e3.tex"]                 # a missing file is written again, it holds nothing typed


def test_a_file_edited_by_hand_is_not_written_over(tmp_path):
    """What the author typed into a generated file stays, until the author says otherwise."""
    S = source(tmp_path, show=False)
    ch = charts(S)
    gen = tmp_path / "gen"
    R.write_all(S, ch, gen=gen, data=False)
    f = gen / "tab-e3.tex"
    typed = f.read_text(encoding="utf-8").replace("\\toprule", "\\toprule % typed by hand")
    f.write_text(typed, encoding="utf-8")
    other = (gen / "tab-e1.tex").read_text(encoding="utf-8")
    with pytest.raises(R.HandEdited) as e:
        R.write_all(S, ch, gen=gen, data=False)
    assert e.value.files == ["tab-e3.tex"]
    assert f.read_text(encoding="utf-8") == typed and (gen / "tab-e1.tex").read_text(encoding="utf-8") == other
    lines, blocks = R.report(S, ch, gen=gen)
    assert any("edited by hand" in line and "tab-e3.tex" in line for line in lines)
    assert not any("differ from what the program writes" in b for b in blocks)        # a hand edit is the author's, no block
    R.write_all(S, ch, gen=gen, data=False, overwrite=True)
    assert "typed by hand" not in f.read_text(encoding="utf-8") and R.hand_edited(gen) == []


@needs_expected
def test_a_star_taken_off_an_unchanged_number_is_listed(tmp_path):
    """By hand, a star comes off with the number it marks. One that came off alone is named in the status report."""
    S = source(tmp_path)
    ch = charts(S)
    gen = tmp_path / "gen"
    R.write_all(S, ch, gen=gen, data=False)
    assert R.unmarked_expected(S, ch, gen=gen) == []
    f = gen / "tab-e3.tex"
    t = f.read_text(encoding="utf-8")
    row = next(line for line in t.splitlines() if line.strip().startswith("libfabric connected, two endpoints"))
    first, second = R.STARRED.findall(row)[:2]
    assert first != second
    new = row.replace(first + "\\rvstar", "111", 1).replace(second + "\\rvstar", second, 1)   # one typed, one only unmarked
    f.write_text(t.replace(row, new), encoding="utf-8")
    found = R.unmarked_expected(S, ch, gen=gen)
    assert len(found) == 1 and found[0].startswith("tab-e3.tex: 1 (" + second.replace("{,}", ","))
    lines, blocks = R.report(S, ch, gen=gen)
    text = "\n".join(lines)
    assert "equal the expected value of their place and carry no star" in text
    assert any("star(s) on expected values" in b for b in blocks)        # the other stars of the folder are still there
    v = gen / "fig-e3.tex"
    v.write_text(re.sub(r"\n[^\n]*not measured\};", "", v.read_text(encoding="utf-8")), encoding="utf-8")
    assert any(x.startswith("fig-e3.tex") for x in R.unmarked_expected(S, ch, gen=gen))   # mark gone, lines of the plot unchanged


@needs_expected
def test_the_marks_take_no_room(tmp_path):
    """A table or a figure has the same size with and without the marks: nothing moves when a mark is deleted."""
    S = source(tmp_path)
    for c in charts(S):
        if c.state != "expected":
            continue
        t = c.tikz()
        assert "\\addlegendentry{\\textbf{*}" not in t, c.name                 # a legend entry makes the legend wider
        nodes = re.findall(r"\\node\[small text[^\]]*\] at \(([^)]*)\) \{[^}]*\}[^;\n]*not measured\};", t)
        assert nodes, c.name
        for at in nodes:
            if at == "bw.north west":                                          # baseline chart: beside the legend, above the plot
                continue
            x, y = (float(v) for v in at.replace("rel axis cs:", "").split(","))
            assert at.startswith("rel axis cs:") and 0 < x < 1 and 0 < y < 1, (c.name, at)
    macros = (ROOT / "thesis" / "thesis-macros.tex").read_text(encoding="utf-8")
    assert "\\AddToHook{env/tabular/begin}{\\let\\rvstar\\rvstarflat}" in macros
    assert "\\newcommand{\\rvstarflat}{\\leavevmode\\rlap{" in macros


def test_a_star_blocks_the_merge_and_a_blank_does_not(tmp_path):
    S = source(tmp_path, show=False)
    R.write_all(S, charts(S), gen=tmp_path / "hidden", data=False)
    lines, blocks = R.report(S, charts(S), gen=tmp_path / "hidden")
    assert not any("star(s) on expected values" in b for b in blocks)
    assert any(line.strip().startswith("0 star(s) and 0 label(s)") for line in lines)
    if HAS_EXPECTED:
        S = source(tmp_path)
        R.write_all(S, charts(S), gen=tmp_path / "shown", data=False)
        _, blocks = R.report(S, charts(S), gen=tmp_path / "shown")
        assert any("star(s) on expected values" in b for b in blocks)
        assert any("expected.json is in the tree" in b for b in blocks)


def test_a_refused_record_blocks_the_merge(tmp_path):
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", hol_record(mode="local"))
    S = source(tmp_path, show=False)
    lines, blocks = R.report(S, charts(S))
    assert any("record(s) refused" in b for b in blocks)
    assert any("smoke test" in line for line in lines)


def test_a_measured_table_names_the_columns_that_no_record_holds(tmp_path):
    rec = hol_record()
    for r in rec["rows"]:
        r.pop("cold_MBps")
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", rec)
    t = R.table_e3(source(tmp_path))
    assert "No record holds this column: Cold MB/s." in t


def test_a_cell_without_a_number_says_so_in_words(tmp_path):
    """Words stand where no number exists: with a star in a table of expected values, without one in a measured table."""
    if HAS_EXPECTED:
        t = R.table_e5(source(tmp_path))
        assert t.count(R.NO_ESTIMATE + "\\rvstar") == 4            # the instructions per operation of four mechanisms
    rec = hol_record()
    for r in rec["rows"]:
        r.pop("cold_MBps")
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", rec)
    t = R.table_e3(source(tmp_path))
    assert R.NOT_RECORDED in t and R.NOT_RECORDED + "\\rvstar" not in t
    assert all(c for c in cells(t))
