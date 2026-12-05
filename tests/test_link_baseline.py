"""Tests of benchmarks/fabric/link_baseline.py: the saved output of the link baselines becomes one results record.

The sample output below is laid out with the format strings of perftest (src/perftest_parameters.h: RESULT_FMT_G,
RESULT_FMT, RESULT_FMT_LAT, RESULT_EXT_CPU_UTIL and the REPORT_* lines). The numbers in it are round fixtures.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "thesis" / "tools"))

from benchmarks.fabric import link_baseline as L  # noqa: E402

LINE = "-" * 87 + "\n"
HEAD = (LINE + "                    RDMA_Write BW Test\n"
        " Dual-port       : OFF\t\tDevice         : rxe0\n"
        " Number of qps   : 1\t\tTransport type : IB\n"
        " Connection type : RC\t\tUsing SRQ      : OFF\n"
        " TX depth        : 128\n CQ Moderation   : 1\n Mtu             : 4096[B]\n Link type       : Ethernet\n"
        " GID index       : 1\n Max inline data : 0[B]\n rdma_cm QPs\t : OFF\n Data ex. method : Ethernet\n" + LINE
        + " local address: LID 0000 QPN 0x0011 PSN 0x5b3f7e RKey 0x000208 VAddr 0x007f3c5e2b0000\n"
        " GID: 00:00:00:00:00:00:00:00:00:00:255:255:10:00:00:01\n" + LINE)


def bw_output(avg: float, unit: str = "Gb/sec", cpu=None, size: int = 65536, iters: int = 500000) -> str:
    header = f" #bytes     #iterations    BW peak[{unit}]    BW average[{unit}]   MsgRate[Mpps]"
    row = " %-7d    %-10d       %-7.2f            %-7.2f\t\t     %-7.6f" % (size, iters, 0.0, avg, 0.017)
    if cpu is None:
        return HEAD + header + "\n" + row + "\n" + LINE
    return HEAD + header + "    CPU_Util[%]\n" + row + "\t    %-3.2f\n" % cpu + LINE


def lat_output(typical: float, p99: float, size: int = 64, iters: int = 100000) -> str:
    header = (" #bytes #iterations    t_min[usec]    t_max[usec]  t_typical[usec]    t_avg[usec]    t_stdev[usec]"
              "   99% percentile[usec]   99.9% percentile[usec] ")
    row = " %-7d %d          %-7.2f        %-7.2f      %-7.2f  \t       %-7.2f     \t%-7.2f\t\t%-7.2f \t\t%-7.2f" % (
        size, iters, typical - 2, typical * 9, typical, typical + 1, 3.5, p99, p99 * 2)
    return HEAD.replace("BW Test", "Latency Test") + header + "\n" + row + "\n" + LINE


def iperf_output(bits: float, cpu: float) -> str:
    return json.dumps({"start": {}, "intervals": [], "end": {
        "sum_sent": {"bits_per_second": bits * 1.001, "retransmits": 0},
        "sum_received": {"bits_per_second": bits},
        "cpu_utilization_percent": {"host_total": cpu, "remote_total": 80.0}}})


def test_bandwidth_in_gigabits_with_processor_load():
    r = L.read_bw(bw_output(9.41, cpu=84.5))
    assert r["bw"] == pytest.approx(9.41) and r["cpu"] == pytest.approx(84.5) and r["bytes"] == 65536
    assert L.perftest_info(bw_output(9.41))["Device"] == "rxe0"
    assert L.perftest_info(bw_output(9.41))["Mtu"] == "4096[B]"


@pytest.mark.parametrize("unit", ["MiB/sec", "MB/sec"])
def test_bandwidth_in_the_default_unit_is_converted(unit):
    r = L.read_bw(bw_output(1000.0, unit=unit))
    assert r["bw"] == pytest.approx(1000.0 * 2**20 * 8 / 1e9)       # 8.39 Gb/s
    assert r["cpu"] is None


def test_latency_takes_the_typical_value_and_the_99th_percentile():
    r = L.read_lat(lat_output(21.4, 40.25))
    assert r["lat50"] == pytest.approx(21.4) and r["lat99"] == pytest.approx(40.25) and r["bytes"] == 64


def test_a_latency_run_of_fixed_duration_has_no_percentiles():
    text = HEAD + " #bytes        #iterations       t_avg[usec]    tps average\n 64            500000            21.50        46000.00\n" + LINE
    with pytest.raises(ValueError, match="without -D"):
        L.read_lat(text)


def test_output_without_a_result_is_an_error():
    with pytest.raises(ValueError, match="#bytes"):
        L.read_bw(HEAD + " Couldn't connect to 10.0.0.2:18515\n")
    with pytest.raises(ValueError, match="iperf3 reports an error"):
        L.read_iperf(json.dumps({"error": "unable to connect to server"}))


def test_the_record_holds_the_median_over_repeats(tmp_path):
    raw = tmp_path / "links" / "raw"
    raw.mkdir(parents=True)
    for i, (bw, cpu) in enumerate(((9.2, 80.0), (9.4, 85.0), (9.9, 90.0)), 1):
        (raw / f"rxe9000_bw_{i}.txt").write_text("$ ib_write_bw -d rxe0 -D 10 --cpu_util --report_gbits 10.0.0.2\n" + bw_output(bw, cpu=cpu))
    for i, (t, p) in enumerate(((21.0, 40.0), (22.0, 44.0), (20.0, 39.0)), 1):
        (raw / f"rxe9000_lat_{i}.txt").write_text(lat_output(t, p))
    (raw / "tcp_iperf_1.json").write_text(iperf_output(9.9e9, 46.0))
    (raw / "3to4_bw_1.txt").write_text(bw_output(55.0))
    (raw / "ethtool_before.txt").write_text("Speed: 10000Mb/s\n")
    (raw / "rxe900_bw_1.txt").write_text(bw_output(9.0))
    rec = L.build(raw)
    rows = {r["link"]: r for r in rec["rows"]}
    assert rec["tool"] == "link_baseline"
    assert rows["rxe9000"]["bw"] == pytest.approx(9.4) and rows["rxe9000"]["cpu"] == pytest.approx(85.0)
    assert rows["rxe9000"]["lat50"] == pytest.approx(21.0) and rows["rxe9000"]["lat99"] == pytest.approx(40.0)
    assert rows["rxe9000"]["runs_bw"] == 3 and rows["rxe9000"]["runs_lat"] == 3
    assert rows["tcp"]["bw"] == pytest.approx(9.9) and rows["tcp"]["lat50"] is None
    assert rows["3to4"]["lat50"] is None
    assert rec["runs"][0]["command"] or any(r["command"] for r in rec["runs"])
    assert rec["other_files"] == ["ethtool_before.txt"]
    assert [p for p in rec["problems"] if p.startswith("rxe900_bw_1.txt")]        # a mistyped link name is not skipped silently


def test_the_thesis_program_reads_the_record(tmp_path):
    import results as R
    raw = tmp_path / "benchmarks" / "results" / "links" / "raw"
    raw.mkdir(parents=True)
    (raw / "rxe9000_bw_1.txt").write_text(bw_output(9.4, cpu=85.0))
    (raw / "rxe9000_lat_1.txt").write_text(lat_output(21.0, 40.0))
    assert L.main([str(raw)]) == 0
    S = R.Source(results=tmp_path / "benchmarks" / "results", hosts={})
    assert S.state("R1") == "measured"
    assert S.get("R1", "lab", "R1|lab|rxe9000|bw") == pytest.approx(9.4)
    t = R.table_baseline(S)
    assert "9.40" in t and "21.0" in t and "rvstar" not in t
    assert "No record fills these rows" in t          # the other four links have no run yet
