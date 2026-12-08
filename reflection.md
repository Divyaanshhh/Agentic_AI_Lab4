# Learning Reflection — Lab 4 (Semantic Kernel Service Wrapper)

**Student Name:** Divyansh Malik  
**Registration Number:** 24215229

---

### 1. Why did you select this particular application?
I selected **Automated Student Performance Analysis** because academic datasets commonly contain missing marks, occasional data-entry errors (such as scores above 100), and multiple downstream reporting needs (grade calculation, class statistics, and identifying at-risk students). It is an ideal fit for a sequential multi-step workflow.

### 2. What is the role of Semantic Kernel in your application?
Microsoft Semantic Kernel acts as the **orchestration and plugin registry layer**. By initializing a `Kernel` instance and registering `StudentAnalyticsPlugin` with `@kernel_function` decorators, every data science step becomes a discoverable, self-describing, and uniformly invokable component via `kernel.invoke(...)` and `KernelArguments`.

### 3. What functions did you develop, and how are they connected?
I developed four reusable functions inside `StudentAnalyticsPlugin`:
1. `load_and_clean_records` → outputs cleaned student records + cleaning summary as JSON.
2. `calculate_scores_and_grades` → consumes cleaned JSON, adds `average_marks`, letter `grade`, and `class_stats`.
3. `detect_at_risk_students` → consumes scored JSON, flags students below `min_avg_marks` or `min_attendance`.
4. `generate_performance_report` → consumes risk-analyzed JSON and produces the final Markdown report.

### 4. How does the service wrapper manage function execution?
`SemanticKernelServiceWrapper` abstracts away `Kernel` setup, `KernelArguments` construction, exception wrapping, and threshold validation. It supports both standalone execution (`invoke_function`) for unit testing individual steps and end-to-end orchestration (`run_performance_chain`) for automated pipelines.

### 5. How does function chaining improve data processing and automation?
Function chaining breaks a monolithic script into small, single-responsibility functions with explicit input/output contracts. Each stage can be tested independently, swapped or extended (e.g., adding an LLM summary or FastAPI endpoint), and re-run with different parameters without duplicating data-cleaning code.

### 6. What challenges did you encounter, and how did you resolve them?
- **Passing structured tabular data between Semantic Kernel functions:** Native functions communicate cleanly via typed strings/JSON. I standardized a JSON envelope (`cleaning_summary`, `class_stats`, `risk_analysis`, `records`) so each downstream function receives both the updated records and upstream metadata.
- **Handling malformed inputs safely:** I added `_parse_json_dict` and explicit column/range checks inside the plugin, plus `RuntimeError` wrapping in `SemanticKernelServiceWrapper.invoke_function`.

### 7. How would you extend your application to solve a more complex data science problem?
- Expose `SemanticKernelServiceWrapper.run_performance_chain()` as a **FastAPI endpoint** (combining Lab 3 and Lab 4) so users can upload any CSV file over HTTP.
- Add an optional **LLM planner or Semantic Kernel chat completion step** (e.g., using Gemini or a local Ollama model) to generate personalized study recommendations for each at-risk student.
