"""Build a Markdown report (factual part) from the captured analyzer output.

The CI workflow pipes the console output of every check into ``report/N_*.txt``
files. This script joins those files into a single ``report/static_analysis_report.md``
document and, when running inside GitHub Actions, also publishes the same content
to the job summary.
"""

from __future__ import annotations

import datetime
import os
import pathlib
import sys

REPORT_DIR = pathlib.Path("report")
OUTPUT_FILE = REPORT_DIR / "static_analysis_report.md"

STEPS = [
    ("1. black (форматирование)", "1_black.txt"),
    ("2. flake8 (стиль и базовые ошибки)", "2_flake8.txt"),
    ("3. flake8-cognitive-complexity (когнитивная сложность)", "3_cognitive_complexity.txt"),
    ("4. pyrefly (статическая типизация)", "4_pyrefly.txt"),
    ("5. vulture (мёртвый код)", "5_vulture.txt"),
    ("6. bandit (сканер уязвимостей)", "6_bandit.txt"),
    ("7. pytest (unit-тесты)", "7_pytest.txt"),
]


def _read_output(filename: str) -> str:
    path = REPORT_DIR / filename
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    return "(no output captured)"


def build_report() -> str:
    lines: list[str] = []
    lines.append("# Отчёт о запуске анализаторов (фактическая часть)")
    lines.append("")
    lines.append(f"Сформировано автоматически: {datetime.datetime.now(datetime.timezone.utc).isoformat()}")
    lines.append("")
    if os.getenv("GITHUB_SHA"):
        lines.append(f"- Commit: `{os.getenv('GITHUB_SHA')}`")
    if os.getenv("GITHUB_REF"):
        lines.append(f"- Ref: `{os.getenv('GITHUB_REF')}`")
    if os.getenv("GITHUB_REPOSITORY"):
        lines.append(f"- Repository: `{os.getenv('GITHUB_REPOSITORY')}`")
    lines.append("")
    lines.append("Ниже приведён полный консольный вывод каждой проверки в порядке запуска.")
    lines.append("")

    for title, filename in STEPS:
        output = _read_output(filename)
        lines.append(f"## {title}")
        lines.append("")
        if output:
            lines.append("```text")
            lines.append(output)
            lines.append("```")
        else:
            lines.append("_вывод пуст (проверка пройдена без замечаний)_")
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    content = build_report()
    OUTPUT_FILE.write_text(content + "\n", encoding="utf-8")

    summary_file = os.getenv("GITHUB_STEP_SUMMARY")
    if summary_file:
        with open(summary_file, "a", encoding="utf-8") as handle:
            handle.write(content + "\n")

    print(f"Report written to {OUTPUT_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
