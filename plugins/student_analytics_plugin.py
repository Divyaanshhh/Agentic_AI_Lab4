"""
Semantic Kernel Plugin: Student Performance Analytics
Provides four reusable native functions decorated with `@kernel_function`
for sequential chaining:
  1. load_and_clean_records
  2. calculate_scores_and_grades
  3. detect_at_risk_students
  4. generate_performance_report
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import pandas as pd
from semantic_kernel.functions import kernel_function

SUBJECT_COLS = ["math", "python", "data_science"]


class StudentAnalyticsPlugin:
    """Reusable Semantic Kernel plugin for automated student performance workflows."""

    @kernel_function(
        name="load_and_clean_records",
        description="Load student CSV data, impute missing marks with subject medians, and clip invalid scores to [0, 100].",
    )
    def load_and_clean_records(
        self,
        csv_path: Annotated[str, "Path to the student performance CSV file."],
    ) -> Annotated[str, "JSON string containing cleaned student records and cleaning summary."]:
        path = Path(csv_path)
        if not path.exists():
            raise FileNotFoundError(f"Dataset not found at '{csv_path}'.")

        df = pd.read_csv(path)
        required_cols = {"student_id", "name", *SUBJECT_COLS, "attendance_pct"}
        missing_cols = required_cols - set(df.columns)
        if missing_cols:
            raise ValueError(f"Dataset is missing required columns: {sorted(missing_cols)}")

        if df.empty:
            raise ValueError("Dataset is empty.")

        missing_fixed = 0
        clipped_fixed = 0

        for col in SUBJECT_COLS:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            missing_count = int(df[col].isna().sum())
            if missing_count > 0:
                median_val = round(float(df[col].median()), 2)
                df[col] = df[col].fillna(median_val)
                missing_fixed += missing_count

            out_of_range = int(((df[col] < 0) | (df[col] > 100)).sum())
            if out_of_range > 0:
                df[col] = df[col].clip(lower=0, upper=100)
                clipped_fixed += out_of_range

        df["attendance_pct"] = pd.to_numeric(df["attendance_pct"], errors="coerce").fillna(0.0).clip(0, 100)

        payload = {
            "cleaning_summary": {
                "total_records": int(len(df)),
                "missing_values_imputed": missing_fixed,
                "out_of_range_scores_clipped": clipped_fixed,
            },
            "records": df.to_dict(orient="records"),
        }
        return json.dumps(payload, indent=2)

    @kernel_function(
        name="calculate_scores_and_grades",
        description="Compute average marks and assign letter grades (A/B/C/D/F) for each cleaned student record.",
    )
    def calculate_scores_and_grades(
        self,
        cleaned_payload_json: Annotated[str, "JSON output from load_and_clean_records."],
    ) -> Annotated[str, "JSON string with average marks, grades, and grade distribution."]:
        payload = _parse_json_dict(cleaned_payload_json, "cleaned_payload_json")
        records = payload.get("records")
        if not isinstance(records, list) or not records:
            raise ValueError("cleaned_payload_json must contain a non-empty 'records' list.")

        df = pd.DataFrame(records)
        df["average_marks"] = df[SUBJECT_COLS].mean(axis=1).round(2)
        df["grade"] = df["average_marks"].apply(_assign_grade)

        grade_counts = df["grade"].value_counts().to_dict()
        result = {
            "cleaning_summary": payload.get("cleaning_summary", {}),
            "class_stats": {
                "student_count": int(len(df)),
                "class_average": round(float(df["average_marks"].mean()), 2),
                "highest_average": round(float(df["average_marks"].max()), 2),
                "lowest_average": round(float(df["average_marks"].min()), 2),
                "grade_distribution": grade_counts,
            },
            "records": df.to_dict(orient="records"),
        }
        return json.dumps(result, indent=2)

    @kernel_function(
        name="detect_at_risk_students",
        description="Identify students below average marks or attendance thresholds.",
    )
    def detect_at_risk_students(
        self,
        scored_payload_json: Annotated[str, "JSON output from calculate_scores_and_grades."],
        min_avg_marks: Annotated[float, "Minimum passing average marks."] = 50.0,
        min_attendance: Annotated[float, "Minimum required attendance percentage."] = 75.0,
    ) -> Annotated[str, "JSON string containing scored records plus flagged at-risk students."]:
        payload = _parse_json_dict(scored_payload_json, "scored_payload_json")
        records = payload.get("records")
        if not isinstance(records, list) or not records:
            raise ValueError("scored_payload_json must contain a non-empty 'records' list.")

        df = pd.DataFrame(records)
        at_risk_mask = (df["average_marks"] < min_avg_marks) | (df["attendance_pct"] < min_attendance)
        at_risk_df = df[at_risk_mask].sort_values(by="average_marks", ascending=True)

        payload["risk_analysis"] = {
            "thresholds": {
                "min_avg_marks": min_avg_marks,
                "min_attendance": min_attendance,
            },
            "at_risk_count": int(len(at_risk_df)),
            "at_risk_students": at_risk_df[
                ["student_id", "name", "average_marks", "grade", "attendance_pct"]
            ].to_dict(orient="records"),
        }
        return json.dumps(payload, indent=2)

    @kernel_function(
        name="generate_performance_report",
        description="Format scored and risk-analyzed student data into a structured Markdown performance report.",
    )
    def generate_performance_report(
        self,
        analyzed_payload_json: Annotated[str, "JSON output from calculate_scores_and_grades or detect_at_risk_students."],
    ) -> Annotated[str, "Structured Markdown student performance report."]:
        payload = _parse_json_dict(analyzed_payload_json, "analyzed_payload_json")
        stats = payload.get("class_stats", {})
        cleaning = payload.get("cleaning_summary", {})
        risk = payload.get("risk_analysis", {})
        records = payload.get("records", [])

        top_students = sorted(records, key=lambda r: r.get("average_marks", 0), reverse=True)[:3]

        lines = [
            "# Automated Student Performance Report",
            "",
            "## 1. Data Cleaning Summary",
            f"- **Total Records Processed:** {cleaning.get('total_records', len(records))}",
            f"- **Missing Values Imputed:** {cleaning.get('missing_values_imputed', 0)}",
            f"- **Out-of-Range Scores Clipped:** {cleaning.get('out_of_range_scores_clipped', 0)}",
            "",
            "## 2. Class Performance Overview",
            f"- **Class Average:** {stats.get('class_average', 'N/A')}%",
            f"- **Highest Average:** {stats.get('highest_average', 'N/A')}%",
            f"- **Lowest Average:** {stats.get('lowest_average', 'N/A')}%",
            f"- **Grade Distribution:** {stats.get('grade_distribution', {})}",
            "",
            "## 3. Top 3 Performers",
        ]
        for idx, stu in enumerate(top_students, start=1):
            lines.append(
                f"{idx}. **{stu['name']}** (ID `{stu['student_id']}`) — "
                f"Avg: `{stu['average_marks']}%`, Grade: `{stu['grade']}`"
            )

        lines.extend(["", "## 4. At-Risk Students Requiring Support"])
        at_risk_list = risk.get("at_risk_students", [])
        if at_risk_list:
            for stu in at_risk_list:
                lines.append(
                    f"- **{stu['name']}** (ID `{stu['student_id']}`): "
                    f"Avg `{stu['average_marks']}%`, Attendance `{stu['attendance_pct']}%`, Grade `{stu['grade']}`"
                )
        else:
            lines.append("- None (all students meet passing and attendance thresholds).")

        return "\n".join(lines)


def _assign_grade(avg: float) -> str:
    if avg >= 85:
        return "A"
    if avg >= 70:
        return "B"
    if avg >= 55:
        return "C"
    if avg >= 40:
        return "D"
    return "F"


def _parse_json_dict(raw_json: str, field_name: str) -> dict:
    try:
        parsed = json.loads(raw_json)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError(f"{field_name} must be valid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError(f"{field_name} must decode to a JSON object.")
    return parsed
