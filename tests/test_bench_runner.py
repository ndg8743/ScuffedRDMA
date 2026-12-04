"""The runner that notebooks 01 to 03 use to start a benchmark pair: its limits and its ports."""
import itertools

from benchmarks.fabric import runner


def test_limit_of_a_pair_is_an_hour_unless_the_environment_says_otherwise(monkeypatch):
    monkeypatch.delenv("SCUFFED_BENCH_TIMEOUT", raising=False)
    assert runner.default_timeout() == 3600
    monkeypatch.setenv("SCUFFED_BENCH_TIMEOUT", "7200")
    assert runner.default_timeout() == 7200
    monkeypatch.setenv("SCUFFED_BENCH_TIMEOUT", " ")
    assert runner.default_timeout() == 3600


def test_runs_do_not_share_a_port(monkeypatch):
    # sf_bench uses its port for the out-of-band connection and the next two for its endpoints
    assert runner.PORT_STEP >= 3
    monkeypatch.setattr(runner, "_ports", itertools.count(20000, runner.PORT_STEP))
    a, b = next(runner._ports), next(runner._ports)
    assert set(range(a, a + 3)).isdisjoint(range(b, b + 3))


def test_ports_stay_below_the_range_of_outgoing_connections():
    first = next(runner._ports)
    assert 20000 <= first and first + 100 * runner.PORT_STEP < 32768
