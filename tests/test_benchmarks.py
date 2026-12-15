"""Comprobación de escenarios y archivo de experimentos."""
import csv

from benchmarks.run_benchmarks import run
from benchmarks.summarize import summarize


def test_benchmark_smoke(tmp_path):
    output = tmp_path / "results.csv"
    count = run(output, [20], [42], 1, "4-3-3", 0.0)
    with output.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert count == len(rows) == 12
    assert {row["status"] for row in rows} == {"timeout"}
    assert output.with_suffix(".metadata.txt").exists()
    assert "timeout" in summarize(output)
