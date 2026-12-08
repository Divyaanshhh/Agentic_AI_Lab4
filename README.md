# Lab 4: Building a Semantic Kernel Service Wrapper with Function Chains

**Student Name:** Divyansh Malik  
**Registration Number:** 24215229  
**Course:** B.Sc. Data Science – Third Year  
**Repository:** `Agentic_AI_Lab4`

---

## 1. Problem Statement & Objectives
Data science workflows often consist of repetitive multi-step pipelines—loading raw CSV files, imputing missing values, computing metrics, flagging anomalies or at-risk records, and formatting stakeholder reports. Running each step manually is error-prone and hard to reuse.

This project implements a **Microsoft Semantic Kernel Service Wrapper** in Python that registers reusable native data science functions as a Semantic Kernel plugin and orchestrates them in a sequential **function chain** for **Automated Student Performance Analysis**.

### Learning Objectives
- Initialize and configure a **Microsoft Semantic Kernel** (`Kernel`) instance in Python.
- Develop reusable native functions decorated with `@kernel_function` and register them as a Semantic Kernel plugin.
- Design a **service wrapper** (`SemanticKernelServiceWrapper`) to coordinate individual function calls and sequential function chains.
- Pass structured JSON outputs from one function as inputs to the next function.
- Validate inputs, handle errors cleanly, and document intermediate and final results.

---

## 2. Repository Structure
```text
Agentic_AI_Lab4/
├── .gitignore
├── main.py
├── README.md
├── reflection.md
├── requirements.txt
├── service_wrapper.py
├── data/
│   └── student_performance.csv
├── outputs/
│   ├── 01_cleaned_records.json
│   ├── 02_scored_records.json
│   ├── 03_risk_analysis.json
│   └── 04_performance_report.md
├── plugins/
│   ├── __init__.py
│   └── student_analytics_plugin.py
└── screenshots/
    ├── 01_workflow_execution.png
    └── 02_report_and_outputs.png
```

---

## 3. Dataset Description
**File:** `data/student_performance.csv` (20 student academic records)

| Column | Type | Description |
| :--- | :--- | :--- |
| `student_id` | `int` | Student roll/ID (`2401`–`2420`) |
| `name` | `str` | Student full name |
| `math` | `float` | Mathematics marks (contains 1 missing value & 1 out-of-range `108` to test cleaning) |
| `python` | `float` | Python programming marks (contains 1 missing value to test median imputation) |
| `data_science` | `float` | Data Science marks (`0`–`100`) |
| `attendance_pct` | `float` | Attendance percentage (`0`–`100`) |

---

## 4. Individual Functions (`plugins/student_analytics_plugin.py`)
Registered under plugin name **`student_analytics`**:

1. **`load_and_clean_records(csv_path)`**  
   Validates file existence and required columns, imputes missing subject marks with column medians, and clips out-of-range marks to `[0, 100]`.
2. **`calculate_scores_and_grades(cleaned_payload_json)`**  
   Computes each student's `average_marks`, assigns letter grades (`A`, `B`, `C`, `D`, `F`), and summarizes class-wide statistics.
3. **`detect_at_risk_students(scored_payload_json, min_avg_marks=50.0, min_attendance=75.0)`**  
   Flags students whose average marks or attendance fall below configurable thresholds.
4. **`generate_performance_report(analyzed_payload_json)`**  
   Transforms the analyzed JSON payload into a structured Markdown performance report.

---

## 5. Function Chain Architecture

```mermaid
flowchart LR
    A["data/student_performance.csv"] --> B["1. load_and_clean_records"]
    B -->|"cleaned JSON"| C["2. calculate_scores_and_grades"]
    C -->|"scored JSON"| D["3. detect_at_risk_students"]
    D -->|"risk-analyzed JSON"| E["4. generate_performance_report"]
    E --> F["outputs/04_performance_report.md"]
```

---

## 6. Service Wrapper (`service_wrapper.py`)
`SemanticKernelServiceWrapper` encapsulates:
- **`Kernel` setup & plugin registration:** Initializes `Kernel()` and mounts `StudentAnalyticsPlugin` as `"student_analytics"`.
- **`list_registered_functions()`:** Inspects registered plugin functions.
- **`invoke_function(function_name, **kwargs)`:** Executes a single `@kernel_function` via `kernel.invoke(...)` and `KernelArguments` with structured error handling.
- **`run_performance_chain(csv_path, min_avg_marks, min_attendance)`:** Validates thresholds and executes all 4 functions sequentially, returning all intermediate JSON payloads and the final Markdown report.

---

## 7. Installation & Execution
1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Run the workflow:**
   ```bash
   python3 main.py
   ```
3. **Inspect outputs:**
   - Intermediate JSON files and final Markdown report are written to `outputs/`.

---

## 8. Sample Inputs, Outputs & Learning Outcomes
- **Input:** `data/student_performance.csv` with `min_avg_marks=50.0`, `min_attendance=75.0`.
- **Intermediate Cleaning:** Imputed `2` missing subject marks and clipped `1` out-of-range score (`108` → `100`).
- **Error Handling Tests:** Verified clean `RuntimeError` wrapping for missing CSV paths and malformed JSON inputs.
- **Learning Outcomes:** Learned how Semantic Kernel plugins, `@kernel_function` metadata, `KernelArguments`, and a service wrapper decouple business logic into composable, testable data science pipelines without requiring paid LLM APIs.
