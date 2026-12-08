"""
Semantic Kernel Service Wrapper
Coordinates Kernel initialization, plugin registration, individual function
execution, and sequential function chaining with validation and error handling.
"""

from __future__ import annotations

from typing import Any, Dict

from semantic_kernel import Kernel
from semantic_kernel.functions import KernelArguments

from plugins.student_analytics_plugin import StudentAnalyticsPlugin


class SemanticKernelServiceWrapper:
    """Service wrapper managing Semantic Kernel plugins and sequential function chains."""

    PLUGIN_NAME = "student_analytics"

    def __init__(self) -> None:
        self.kernel = Kernel()
        self.kernel.add_plugin(StudentAnalyticsPlugin(), plugin_name=self.PLUGIN_NAME)

    def list_registered_functions(self) -> list[str]:
        """Return all function names registered under the student analytics plugin."""
        plugin = self.kernel.plugins.get(self.PLUGIN_NAME)
        if not plugin:
            return []
        return sorted(plugin.functions.keys())

    async def invoke_function(self, function_name: str, **kwargs: Any) -> str:
        """Invoke a single registered Semantic Kernel function with error handling."""
        if not function_name or not isinstance(function_name, str):
            raise ValueError("function_name must be a non-empty string.")

        try:
            args = KernelArguments(**kwargs)
            result = await self.kernel.invoke(
                plugin_name=self.PLUGIN_NAME,
                function_name=function_name,
                arguments=args,
            )
            return str(result)
        except Exception as exc:
            raise RuntimeError(
                f"Failed executing '{self.PLUGIN_NAME}.{function_name}': {exc}"
            ) from exc

    async def run_performance_chain(
        self,
        csv_path: str,
        min_avg_marks: float = 50.0,
        min_attendance: float = 75.0,
    ) -> Dict[str, str]:
        """
        Execute the sequential Semantic Kernel function chain:
          load_and_clean_records
            -> calculate_scores_and_grades
            -> detect_at_risk_students
            -> generate_performance_report
        """
        if not (0 <= min_avg_marks <= 100):
            raise ValueError("min_avg_marks must be between 0 and 100.")
        if not (0 <= min_attendance <= 100):
            raise ValueError("min_attendance must be between 0 and 100.")

        # Step 1: Load & clean student records
        cleaned_json = await self.invoke_function(
            "load_and_clean_records",
            csv_path=csv_path,
        )

        # Step 2: Calculate average marks & grades (receives Step 1 output)
        scored_json = await self.invoke_function(
            "calculate_scores_and_grades",
            cleaned_payload_json=cleaned_json,
        )

        # Step 3: Detect at-risk students (receives Step 2 output)
        risk_json = await self.invoke_function(
            "detect_at_risk_students",
            scored_payload_json=scored_json,
            min_avg_marks=min_avg_marks,
            min_attendance=min_attendance,
        )

        # Step 4: Generate final Markdown report (receives Step 3 output)
        final_report = await self.invoke_function(
            "generate_performance_report",
            analyzed_payload_json=risk_json,
        )

        return {
            "step1_cleaned_json": cleaned_json,
            "step2_scored_json": scored_json,
            "step3_risk_json": risk_json,
            "step4_final_report": final_report,
        }
