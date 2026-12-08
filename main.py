"""
Lab 4: Semantic Kernel Service Wrapper with Function Chains
Main application entry point demonstrating individual function calls,
sequential function chaining, output persistence, and error-handling tests.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from service_wrapper import SemanticKernelServiceWrapper

BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "data" / "student_performance.csv"
OUTPUT_DIR = BASE_DIR / "outputs"


async def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    wrapper = SemanticKernelServiceWrapper()

    print("=== Registered Semantic Kernel Functions ===")
    print(wrapper.list_registered_functions())

    # 1. Individual function execution test
    print("\n=== 1. Individual Function Test: load_and_clean_records ===")
    cleaned_only = await wrapper.invoke_function(
        "load_and_clean_records",
        csv_path=str(DATA_FILE),
    )
    cleaned_summary = json.loads(cleaned_only)["cleaning_summary"]
    print("Cleaning summary:", cleaned_summary)

    # 2. Complete 4-step sequential function chain
    print("\n=== 2. Running Full 4-Step Semantic Kernel Function Chain ===")
    chain_outputs = await wrapper.run_performance_chain(
        csv_path=str(DATA_FILE),
        min_avg_marks=50.0,
        min_attendance=75.0,
    )

    # Persist intermediate and final results
    (OUTPUT_DIR / "01_cleaned_records.json").write_text(
        chain_outputs["step1_cleaned_json"], encoding="utf-8"
    )
    (OUTPUT_DIR / "02_scored_records.json").write_text(
        chain_outputs["step2_scored_json"], encoding="utf-8"
    )
    (OUTPUT_DIR / "03_risk_analysis.json").write_text(
        chain_outputs["step3_risk_json"], encoding="utf-8"
    )
    (OUTPUT_DIR / "04_performance_report.md").write_text(
        chain_outputs["step4_final_report"], encoding="utf-8"
    )

    scored_stats = json.loads(chain_outputs["step2_scored_json"])["class_stats"]
    risk_info = json.loads(chain_outputs["step3_risk_json"])["risk_analysis"]
    print("Intermediate Class Stats:", scored_stats)
    print("Intermediate Risk Count:", risk_info["at_risk_count"])
    print("\n--- Final Report Preview ---")
    print(chain_outputs["step4_final_report"])

    # 3. Alternate threshold experiment
    print("\n=== 3. Experiment: Stricter Thresholds (min_avg=60, min_att=80) ===")
    strict_outputs = await wrapper.run_performance_chain(
        csv_path=str(DATA_FILE),
        min_avg_marks=60.0,
        min_attendance=80.0,
    )
    strict_risk = json.loads(strict_outputs["step3_risk_json"])["risk_analysis"]
    print("At-risk count under stricter thresholds:", strict_risk["at_risk_count"])

    # 4. Input validation & error handling tests
    print("\n=== 4. Error Handling Tests ===")
    for label, fn_name, kwargs in [
        ("Missing CSV file", "load_and_clean_records", {"csv_path": "data/does_not_exist.csv"}),
        ("Malformed JSON input", "calculate_scores_and_grades", {"cleaned_payload_json": "not-json"}),
    ]:
        try:
            await wrapper.invoke_function(fn_name, **kwargs)
        except RuntimeError as err:
            print(f"[Handled] {label}: {err}")


if __name__ == "__main__":
    asyncio.run(main())
