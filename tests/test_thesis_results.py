"""Tests of thesis/tools/results.py: the program that builds the tables, charts and quoted values of the results chapter.

What they guard:

- a value without a run is a blank, or stands in a table or chart whose caption says model-based results; it is
  never printed as if it had been measured;
- a table or chart holds one kind of value only;
- a record that says it is simulated, or that a notebook wrote in local mode, is refused;
- a record of a run replaces the expected values of its block, and the caption no longer says predicted.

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
import wording as W  # noqa: E402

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
HAS_EXPECTED = (ROOT / "thesis" / "data" / "results.json").exists()
needs_expected = pytest.mark.skipif(not HAS_EXPECTED, reason="thesis/data/results.json is removed once every run is recorded")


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


@needs_expected
def test_every_table_and_chart_of_expected_values_says_so(tmp_path):
    S = source(tmp_path)
    assert all(S.state(b) == "expected" for b in R.RUN_OF)
    for name, f in R.TABLES.items():
        t = f(S)
        assert R.has_label(t), name
        assert t.lower().count(R.PREDICTION + ": ") == 1, name     # in the caption under the table
        assert R.PREDICTION not in t.split("\\caption[")[1].split("]{")[0].lower(), name   # the entry of the list of tables is the plain title
        filled = [c for c in cells(t) if c not in R.FIXED_WORDS]
        assert filled and all(filled), name                     # no cell of a results table is left empty
        assert "rvstar" not in t and "\\fixnote" not in t and "Source: testbed model" not in t, name
    for c in charts(S):
        if not c.block:                      # drawn from a results file of the repository
            assert c.state == "measured" and not R.has_label(c.figure()) and "Source: testbed model; matching hardware run not recorded." not in c.tikz()
            continue
        assert c.state == "expected", c.name
        assert R.has_label(c.figure()), c.name
        assert c.figure().lower().count(R.PREDICTION + ": ") == 1, c.name            # under the figure, and not in the list of figures
        assert "Source: testbed model; matching hardware run not recorded." in c.tikz(), c.name
        assert "not measured};" not in c.tikz() and "\\thesislognote" not in c.figure(), c.name   # nothing drawn into the plot
    v = R.values(S, charts(S))
    assert "rvstar" not in v
    for b in R.RUN_OF:                       # a sentence that quotes a value of the block says that the model predicts it
        assert f"\\csname rvif@{b}\\endcsname\\rvpickfirst" in v, b
    note = R.expected_note(S)
    assert "matching controlled hardware measurements are not yet in the archive" in note and "model draws" in note
    assert "In the model" in R.impact_reading(S)


@needs_expected
def test_generated_text_has_one_name_for_the_values_of_the_model(tmp_path):
    """The thesis calls them model-based results; the files that it includes use none of the names of earlier drafts."""
    S = source(tmp_path)
    text = "".join(f(S) for f in R.TABLES.values()) + "".join(c.figure() for c in charts(S)) + R.values(S, charts(S))
    text += R.expected_note(S) + R.impact_reading(S)
    assert R.PREDICTION == "model-based benchmark results" and R.PREDICTION in text.lower()
    for phrase in W.RETIRED:                 # the names that thesis/tools/wording.py refuses in the sources
        assert not re.search(phrase, text, re.I), phrase


# ----------------------------------------------------------------------------- a run replaces its block, and only its block
def test_a_record_of_a_run_replaces_expected_values(tmp_path):
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", hol_record())
    S = source(tmp_path)
    assert S.state("E3") == "measured" and S.state("E1") == ("expected" if HAS_EXPECTED else "blank")
    assert S.files["E3"] == ["benchmarks/results/fabric/s1_hol_blocking.json"]
    t = R.table_e3(S)
    assert not R.has_label(t) and "rvstar" not in t and "Source:" not in t     # the file is listed in the appendix
    assert "4{,}000" in t and "40.0" in t                 # the loaded tail on one endpoint and its penalty, 4000 / 100
    c = R.chart_e3(S)
    assert c.state == "measured" and "expected" not in c.tikz()
    v = R.values(S, charts(S))
    assert "\\csname rv@e3-one\\endcsname{4{,}000}" in v
    assert "\\csname rv@e3-factor\\endcsname{33.3}" in v  # 4000 / 120
    assert "\\csname rvif@E3\\endcsname\\rvpicksecond" in v
    assert "\\nolinkurl{benchmarks/results/fabric/s1_hol_blocking.json}" in v.split("\\rvsourcerows}")[1].splitlines()[0]
    if HAS_EXPECTED:
        assert "\\csname rvif@E1\\endcsname\\rvpickfirst" in v              # the other blocks stay predictions
        assert R.has_label(R.table_e1(S))
    else:
        assert "\\csname rv@e1-fi\\endcsname{\\blank}" in v


def test_a_table_never_holds_both_kinds(tmp_path):
    """A table is measured as a whole or predicted as a whole, and its caption says which."""
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", hol_record())
    S = source(tmp_path)
    for name, f in R.TABLES.items():
        st = S.state(R.BLOCK_OF_TABLE[name])
        assert R.has_label(f(S)) == (st == "expected"), name
    assert not R.has_label(R.table_e3(S)) and S.state("E3") == "measured"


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
    assert "Comparisons without a recorded run are not shown." in c.figure()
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
    t = R.table_e3(S)
    assert R.has_label(t) or all(c == "" for c in cells(t))      # still predicted, or blank: never a result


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
def test_a_caption_that_lost_its_words_over_unchanged_numbers_is_listed(tmp_path):
    """By hand, the words "model-based results" leave a caption when the measured numbers are typed in. A file whose
    caption lost them while its rows are still those of the model is named in the status report."""
    S = source(tmp_path)
    ch = charts(S)
    gen = tmp_path / "gen"
    R.write_all(S, ch, gen=gen, data=False)
    assert R.unmarked_expected(S, ch, gen=gen) == []
    f = gen / "tab-e3.tex"
    t = f.read_text(encoding="utf-8")
    row = next(line for line in t.splitlines() if line.strip().startswith("libfabric connected, two endpoints"))
    typed = t.replace(row, row.replace("81.2", "84.9", 1))               # one row holds a typed number, the caption still says it
    f.write_text(typed, encoding="utf-8")
    assert R.unmarked_expected(S, ch, gen=gen) == []                     # edited by hand, and still named a prediction
    f.write_text(typed.replace("E3, model-based benchmark results: ", "E3: "), encoding="utf-8")
    found = R.unmarked_expected(S, ch, gen=gen)
    assert len(found) == 1 and found[0].startswith("tab-e3.tex: 4 of 5 row(s)")
    lines, blocks = R.report(S, ch, gen=gen)
    assert "no longer say \"model-based benchmark results\" while numbers in them are those of the model" in "\n".join(lines)
    assert any("hold model-based results of the model" in b for b in blocks)     # the other tables and figures still do
    v = gen / "values.tex"
    v.write_text(v.read_text(encoding="utf-8").replace("rvif@E3\\endcsname\\rvpickfirst", "rvif@E3\\endcsname\\rvpicksecond"),
                 encoding="utf-8")
    assert any(x.startswith("values.tex") and "E3" in x for x in R.unmarked_expected(S, ch, gen=gen))


@needs_expected
def test_the_label_is_in_the_caption_and_nowhere_in_the_table_or_plot(tmp_path):
    """Nothing is added to a cell or drawn into a plot, so a table or figure has the same size in both states."""
    S = source(tmp_path)
    for c in charts(S):
        if c.state == "expected":
            t = c.tikz()
            assert "\\addlegendentry{\\textbf{*}" not in t and "\\textbf{*}" not in t, c.name
    for name, f in R.TABLES.items():
        body = f(S).split("\\midrule")[1].split("\\bottomrule")[0]
        assert "*" not in body and "rvstar" not in body, name
    macros = (ROOT / "thesis" / "thesis-macros.tex").read_text(encoding="utf-8")
    assert "\\newcommand{\\ifexpected}[1]" in macros and "rvstar" not in macros
    assert R.labeled("E3: Tail latency", "expected") == "E3, model-based benchmark results: Tail latency"
    assert R.labeled("Link baselines", "expected") == "Model-based benchmark results: Link baselines"
    assert R.labeled("E3: Tail latency", "measured") == "E3: Tail latency"


def test_a_prediction_blocks_the_merge_and_a_blank_does_not(tmp_path):
    S = source(tmp_path, show=False)
    R.write_all(S, charts(S), gen=tmp_path / "hidden", data=False)
    lines, blocks = R.report(S, charts(S), gen=tmp_path / "hidden")
    assert not any("hold model-based results of the model" in b for b in blocks)
    assert any(line.strip().startswith("0 table(s) and figure(s)") for line in lines)
    if HAS_EXPECTED:
        S = source(tmp_path)
        R.write_all(S, charts(S), gen=tmp_path / "shown", data=False)
        _, blocks = R.report(S, charts(S), gen=tmp_path / "shown")
        assert any("hold model-based results of the model" in b for b in blocks)
        assert any("results.json is in the tree" in b for b in blocks)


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
    """Words stand where no number exists, in a table of expected values and in a measured table."""
    if HAS_EXPECTED:
        t = R.table_e5(source(tmp_path))
        assert t.count(R.NO_ESTIMATE) == 4 and "rvstar" not in t   # the instructions per operation of four mechanisms
    rec = hol_record()
    for r in rec["rows"]:
        r.pop("cold_MBps")
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", rec)
    t = R.table_e3(source(tmp_path))
    assert R.NOT_RECORDED in t and R.NOT_RECORDED + "\\rvstar" not in t
    assert all(c for c in cells(t))


# ----------------------------------------------------------------------------- the two pairs side by side
def test_the_hardware_of_the_two_pairs_is_no_result():
    """The hardware table and chart read thesis/data/hardware.json. They hold no value of a run and carry no label."""
    hw = R.hardware()
    assert [p["servers"] for p in hw["pairs"].values()] == [[1, 2], [3, 4]]
    lab, home = hw["pairs"]["lab"], hw["pairs"]["home"]
    assert home["usable_Gbps"] == 60 and abs(lab["usable_Gbps"] - 10 * 4096 / 4178) < 1e-9
    assert round(lab["payload_MBps"]) == 1225 and round(home["payload_MBps"]) == 7500     # the ceilings of the table of bounds
    assert abs(R.wire_ms("lab", 32 * R.MB) - 27.4) < 0.05 and abs(R.wire_ms("home", 32 * R.MB) - 4.47) < 0.01
    t = R.table_pair_hw()
    assert not R.has_label(t) and "\\waiting" not in t
    assert "9.80 Gb/s, 1{,}225 MB/s & 60.0 Gb/s, 7{,}500 MB/s" in t
    assert "2 $\\times$ RTX 5090 and 3 $\\times$ RTX 3090 & RTX 5070 Ti and 2 $\\times$ Tesla V100" in t
    c = R.chart_pair_hw()
    assert c.state == "measured" and not c.block and not R.has_label(c.figure())
    assert "Source: testbed model" not in c.tikz() and c.take


@needs_expected
def test_the_hardware_file_agrees_with_the_results_file():
    """Two files name the hardware while the results file of the model is in the tree. They say the same."""
    doc = json.loads((ROOT / "thesis" / "data" / "results.json").read_text(encoding="utf-8"))
    theirs = {x["id"]: x for x in doc["hardware"]["servers"]}
    for x in R.hardware()["servers"]:
        y = theirs[x["id"]]
        assert y["cpu"].endswith(x["cpu"]) and y["ram_type"].startswith(x["ram_type"]), x["id"]
        for k in ("ram_GB", "gpu", "gpu_count", "vram_each_GB", "nic"):
            assert x[k] == y[k], (x["id"], k)
        assert x["nic_rate_Gbps"] == y["nominal_link_Gbps"], x["id"]


def test_the_comparison_of_the_pairs_shows_one_kind_only(tmp_path):
    S = source(tmp_path)
    st, rows = R.pair_rows(S)
    assert (st, len(rows)) == (("expected", len(R.PAIR_ROWS)) if HAS_EXPECTED else ("blank", 0))
    assert R.has_label(R.table_pairs(S)) == HAS_EXPECTED
    assert [c.state for c in charts(S) if c.name in R.READINGS] == [st] * len(R.READINGS)
    # a run on the lab pair alone: its rows leave the model-based comparison, and nothing is called measured
    d = tmp_path / "benchmarks" / "results" / "fabric"
    write(d, "s1_hol_blocking.json", hol_record())
    S = source(tmp_path)
    st, rows = R.pair_rows(S)
    if HAS_EXPECTED:
        assert st == "expected" and len(rows) == len(R.PAIR_ROWS) - 2 and not any(r[3] == "E3" for r, _, _ in rows)
        assert R.has_label(R.table_pairs(S)) and "E3:" not in R.table_pairs(S)
    else:
        assert (st, rows) == ("blank", [])
    # the same run on both pairs: the comparison is the recorded one, and no row of the model stays beside it
    rec = hol_record()
    rec["host"] = "s3"
    for r in rec["rows"]:
        r["hot_p99_us"] /= 4
    write(d, "s3_hol_blocking.json", rec)
    S = source(tmp_path)
    st, rows = R.pair_rows(S)
    assert st == "measured" and [r[3] for r, _, _ in rows] == ["E3", "E3"]
    t = R.table_pairs(S)
    assert not R.has_label(t) and t.count("4.00 times ahead") == 2 and R.NOT_ON_BOTH.strip() in t
    assert "E1:" not in t and "E8:" not in t
    c = R.chart_pairs(S)
    assert c.state == "measured" and not R.has_label(c.figure()) and c.tikz().count("$\\times$4.00") == 2
    assert "Source: testbed model" not in c.tikz() and not c.reading
    files = R.render(S, charts(S))
    assert files["read-pairs.tex"] == R.HEAD             # the reading of model-based values goes when a recorded one arrives


def test_the_share_of_the_reference_shows_one_kind_only(tmp_path):
    S = source(tmp_path)
    st, rows = R.pair_eff(S)
    assert (st, len(rows)) == (("expected", len(R.PAIR_EFF)) if HAS_EXPECTED else ("blank", 0))
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", hol_record())
    S = source(tmp_path)
    st, rows = R.pair_eff(S)
    assert st == "measured" and len(rows) == 1 and rows[0][0].startswith("Hot tail") and rows[0][2] is None
    assert abs(rows[0][1] - 100.0 * 100.0 / 120.0) < 1e-9         # the unloaded tail over the tail beside cold writes
    c = R.chart_pair_eff(S)
    assert c.state == "measured" and not R.has_label(c.figure()) and "Home pair" not in c.tikz() and not c.reading


def test_hidden_expected_values_leave_the_comparison_blank(tmp_path):
    S = source(tmp_path, show=False)
    files = R.render(S, charts(S))
    for name in R.READINGS:
        assert files[f"read-{name}.tex"] == R.HEAD, name
        assert files[f"fig-{name}.tex"].strip() == R.HEAD.strip(), name          # no figure and no placeholder
    t = files["tab-pairs.tex"]
    body = [line.rstrip("\\ ").split("&") for line in t.split("\\midrule")[1].split("\\bottomrule")[0].strip().splitlines()]
    assert len(body) == len(R.PAIR_ROWS) and all(c.strip() == "" for r in body for c in r[2:])   # the units stay, the values go
    assert "\\waiting{" in t and not R.has_label(t)
    assert "fig:pairhw" in files["fig-pairhw.tex"] and "60.0 Gb/s" in files["tab-pairhw.tex"]   # the hardware is no expected value
    v = files["values.tex"]
    assert "\\csname rv@pairs-bw\\endcsname{\\blank}" in v and "\\csname rv@pairs-ttft\\endcsname{\\blank}" in v


@needs_expected
def test_the_comparison_of_the_pairs_names_the_model(tmp_path):
    S = source(tmp_path)
    cs = {c.name: c for c in charts(S)}
    files = R.render(S, list(cs.values()))
    text = files["tab-pairs.tex"] + files["tab-pairhw.tex"]
    for name in R.READINGS:
        c = cs[name]
        assert c.state == "expected" and R.has_label(c.figure()) and c.take and c.reading, name
        assert "model" in " ".join(c.reading.split(". ")[:2]), name      # said where the paragraph starts
        assert files[f"read-{name}.tex"] == R.HEAD + c.reading + "\n", name
        assert "\\begin{figure}" in files[f"fig-{name}.tex"] and c.reading not in files[f"fig-{name}.tex"], name
        text += files[f"fig-{name}.tex"] + files[f"read-{name}.tex"] + c.take
    for phrase in W.RETIRED:
        assert not re.search(phrase, text, re.I), phrase
    assert "6.12 times ahead" in files["tab-pairs.tex"] and "1.33 times behind" in files["tab-pairs.tex"]
    v = files["values.tex"]
    assert "\\csname rv@pairs-bw\\endcsname{6.12}" in v and "\\csname rv@pairs-ttft\\endcsname{1.33}" in v



# ----------------------------------------------------------------------------- before and after, on both pairs
def test_before_and_after_shows_one_kind_only(tmp_path):
    S = source(tmp_path)
    st, rows = R.speedup_rows(S)
    assert (st, len(rows)) == (("expected", len(R.SUMMARY_ROWS)) if HAS_EXPECTED else ("blank", 0))
    write(tmp_path / "benchmarks" / "results" / "fabric", "s1_hol_blocking.json", hol_record())
    S = source(tmp_path)
    st, rows = R.speedup_rows(S)
    assert st == "measured" and [i for i, _, _ in rows] == [i for i, r in enumerate(R.SUMMARY_ROWS) if r[3][0] == "E3"]
    _, lab, home = rows[0]                     # the record is of server 1: the lab pair has the row, the home pair has not
    assert home is None and lab[:2] == (4000.0, 120.0) and abs(lab[2] - 4000.0 / 120.0) < 1e-9
    assert rows[1][1] == (8.0, 8.0, 1.0)       # 1,000 MB/s beside one endpoint and beside two, in Gb/s
    c = R.chart_speedup(S)
    assert c.state == "measured" and not R.has_label(c.figure()) and not c.reading
    assert "$\\times$33.3" in c.tikz() and "33.3 times ahead" in c.tikz() and "Home pair" not in c.tikz() and "home pair" not in c.tikz()
    assert "Comparisons without a recorded run are not shown." in c.figure() and "testbed model" not in c.figure()
    t = R.table_speedup(S)
    assert not R.has_label(t) and "$\\times$33.3" in t and R.NOT_RECORDED in t and R.NO_ESTIMATE not in t


def test_hidden_expected_values_leave_before_and_after_blank(tmp_path):
    S = source(tmp_path, show=False)
    files = R.render(S, charts(S))
    t = files["tab-speedup.tex"]
    assert len(cells(t)) == 6 * len(R.SUMMARY_ROWS) and all(c == "" for c in cells(t))
    assert "\\waiting{" in t and not R.has_label(t)
    assert "\\csname rv@speedup-nixl-home\\endcsname{\\blank}" in files["values.tex"]


@needs_expected
def test_before_and_after_agrees_with_the_summary_chart(tmp_path):
    """The factor of a row is the factor of the summary chart, and the rows that the protocol does not specify on the
    home pair are named as values of the model."""
    S = source(tmp_path)
    st, rows = R.speedup_rows(S)
    assert st == "expected" and len(rows) == len(R.SUMMARY_ROWS)
    for i, lab, home in rows:
        for (tb, dn, _), c in zip(R.PAIRS, (lab, home)):
            got = R.summary_ratio(S, "expected", R.SUMMARY_ROWS[i], tb, dn)
            assert c and got and abs(c[2] - got[0]) <= 1e-9 * got[0], (R.SUMMARY_ROWS[i][0], tb)
    c = R.chart_speedup(S)
    assert R.has_label(c.figure()) and "testbed model alone" in c.caption and c.take.startswith("Two endpoints shorten")
    t = R.table_speedup(S)
    assert R.has_label(t) and len(cells(t)) == 6 * len(R.SUMMARY_ROWS) and all(cells(t))
    assert "$\\times$88.6" in t and "$\\times$60.6" in t and "$\\div$1.65" in t
    assert "\\csname rv@speedup-nixl-home\\endcsname{1.65}" in R.values(S, [c])
