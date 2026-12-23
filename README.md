# CampusMind — AI-Powered University Assistant

**Course:** Artificial Intelligence (CSC462)  
**Campus Context:** COMSATS University Islamabad (CUI), Islamabad Campus (Park Road, Tarlai Kalan)  
**Repository:** [https://github.com/jawaad-stack/CampusMind](https://github.com/jawaad-stack/CampusMind)  
**Viva Preparation:** See [VIVA_GUIDE.md](VIVA_GUIDE.md) for the AI-concept-to-module mapping, sample Q&A, and live demo script.

---

## 1. Project Introduction

**CampusMind** is a local, beginner-friendly Python and Streamlit university assistant built for the **CSC462 Artificial Intelligence** course. It brings together real academic productivity tools (course tracking, SQLite storage, Tesseract OCR document scanning, and COMSATS Islamabad campus visualization) alongside manual, inspectable implementations of core Artificial Intelligence algorithms.

The entire application runs locally on Windows 11 with **no paid API keys** and **no external LLM dependencies**.

---

## 2. Project Objectives

- Centralize student courses, assignments, marks, attendance, study schedules, and notifications in one platform.
- Demonstrate practical, manual Python implementations of all major CSC462 AI Lab concepts (Search, Optimization, CSP, SWI-Prolog, Expert Systems, First-Order Logic, and Intelligent Agents).
- Apply real Optical Character Recognition (**Tesseract OCR + PyMuPDF**) to extract and parse academic notices from images and PDFs.
- Keep the code modular, simple, and easy for a university student to explain during presentations and viva examinations.

---

## 3. Features

1. **Academic Dashboard (`Dashboard`):** Displays student profile (`Jawad Ullah`, `SP25-BSE-022`), enrolled course count, upcoming assignments, average attendance chart with policy threshold line, today's study schedule, recent marks, unread notifications, and a preview of the latest official CUI news.
2. **Course Management (`My Courses`):** Full SQLite CRUD (Add, View Details, Edit, Delete courses), assignment completion toggles, marks entry, and attendance tracking across 5 starter courses.
3. **CUI News & Updates Hub (`CUI News & Updates`):**
   - Collects real public announcements from `https://comsats.edu.pk/` and `https://sis.comsats.edu.pk/` with strict SSL verification (`verify=True`) and SHA-256 deduplication.
   - Performs **baseline synchronization** on initial import so historical announcements (e.g., older events) are stored in the news database **without** flooding the notification system, alerting only on genuinely newly discovered post-baseline items.
   - Classifies items into 11 standardized university categories (`Examinations`, `Academic notices`, `Events`, `Workshops`, `Scholarships`, `Internships`, `Admissions`, `Registration`, `Holidays`, `Administrative notices`, `General news`) with department tags, keeping publication dates and discovery timestamps separate without inventing missing dates.
   - Provides search, category/source/date/department/origin filters, bookmarks, mark-as-read controls, and accurate per-source monitoring status.
   - Runs an independent background monitoring thread while CampusMind is open (`services/news_monitor.py`) plus a standalone CLI mode (`python -m services.news_monitor --once`) for Windows Task Scheduler when closed; previously collected items, bookmarks, and read states persist in SQLite.
   - Supports optional official Meta Graph API (`META_GRAPH_ACCESS_TOKEN`) for `https://www.facebook.com/cuiofficial` without unauthorized scraping, and clearly distinguishes real collected items (`Official Source`) from demonstration items (`Demonstration Sample`).
4. **Smart Document Reader (`Smart Document Reader`):** Real OCR on JPG/JPEG/PNG images and scanned PDFs via Tesseract OCR, direct text extraction on text PDFs via PyMuPDF, regex academic parsing, editable pre-save review (deadlines unconfirmed by default), and SQLite document storage.
5. **Campus Navigator (`Campus Navigator`):**
   - Displays the real **COMSATS University Islamabad (Park Road, Tarlai Kalan)** campus using a free, no-API-key Google Maps iframe embed (with Satellite / Road Map toggle, optional `GOOGLE_MAPS_API_KEY`, and Offline fallback mode).
   - Separately executes manual **BFS, DFS, IDS, UCS, and A*** on a schematic graph of verified CUI Islamabad locations, with Plotly route highlighting and side-by-side performance comparison.
6. **Intelligent Study Planner (`Study Planner`):** Generates and optimizes weekly study timetables using manual **CSP (Backtracking + Forward Checking)**, **Hill Climbing (Simple, Steepest-Ascent, Stochastic)**, and **Genetic Algorithm**, and saves schedules to SQLite.
7. **University Knowledge Base (`University Knowledge Base`):** Executes real **SWI-Prolog** queries (`prolog/university_kb.pl` via `pyswip`) covering facts, rules, recursion (`depends_on/2`), eligibility, conjunction/disjunction, and First-Order Logic.
8. **Academic Expert System (`Expert System`):** Rule-based advisory engine demonstrating **Forward Chaining**, **Backward Chaining**, **Knowledge Acquisition** (add/edit executable rules in SQLite), **Explanation Module**, and configurable university policy thresholds.
9. **AI Lab Centre (`AI Lab Centre`):** Dedicated 14-topic evaluation hub for testing Python Fundamentals, Python Collections, all 5 Search algorithms, Hill Climbing, Genetic Algorithm, CSP, Prolog, Complex KB, Expert System, and Intelligent Agent & FOL independently.
10. **Notifications & Monitoring Agent (`Notifications`):** Filterable SQLite alerts, read/unread management, and the `Observe -> Analyze -> Decide -> Act` Intelligent Academic Monitoring Agent.
11. **Settings (`Settings`):** Persistent student profile editor, configurable thresholds (`min_attendance_percentage`, `low_marks_threshold`, `deadline_warning_days`), optional SMTP environment-variable check, and one-click sample-data reset.

---

## 4. Technology Stack

| Layer | Technologies Used |
| :--- | :--- |
| **Language & Web UI** | Python 3.13, Streamlit, Plotly, Pandas |
| **Database** | SQLite (`sqlite3`, file: `campusmind.db`) |
| **OCR & PDF Processing** | Tesseract OCR (`pytesseract`), Pillow, PyMuPDF (`pymupdf`) |
| **AI Algorithms** | Manual Python implementations (`algorithms/` & `services/`) |
| **Logic Programming** | SWI-Prolog + `pyswip` |
| **Mapping Display** | Google Maps Embed iframe (no API key required; offline fallback included) |
| **Testing** | `pytest` + `streamlit.testing.v1.AppTest` |

---

## 5. Project Structure

```text
CampusMind/
├── app.py                        # Main Streamlit app & 10-page sidebar router
├── requirements.txt              # Python package dependencies
├── README.md                     # Project documentation
├── VIVA_GUIDE.md                 # AI concepts mapping, viva Q&A & demo order
├── .gitignore                    # Excludes .venv, *.db, __pycache__, .env
├── .streamlit/config.toml          # Theme & headless server settings
├── algorithms/                   # Manual AI algorithm implementations
│   ├── bfs.py                    # Breadth-First Search (queue)
│   ├── dfs.py                    # Depth-First Search (stack)
│   ├── ids.py                    # Iterative Deepening Search
│   ├── ucs.py                    # Uniform Cost Search (priority queue)
│   ├── astar.py                  # A* Search (f(n) = g(n) + h(n))
│   ├── csp.py                    # Backtracking CSP + MRV + Forward Checking
│   ├── hill_climbing.py          # Simple, Steepest-Ascent & Stochastic HC
│   └── genetic_algorithm.py      # Chromosome encoding, selection, crossover, mutation
├── database/                     # SQLite schema & starter university data
│   ├── db.py                     # Connection & SQL query helpers
│   ├── init_db.py                # 14-table schema creation
│   └── sample_data.py            # Fictional student & course seed data
├── pages/                        # Streamlit user interface pages
│   ├── dashboard.py
│   ├── courses.py
│   ├── cui_news_hub.py
│   ├── document_reader.py
│   ├── campus_navigator.py
│   ├── study_planner.py
│   ├── knowledge_base.py
│   ├── expert_system.py
│   ├── ai_lab_centre.py
│   ├── notifications.py
│   └── settings.py
├── prolog/                       # SWI-Prolog knowledge base & Python bridge
│   ├── university_kb.pl
│   └── prolog_interface.py
├── services/                     # Business logic, OCR, graph, expert & agent services
│   ├── campus_graph.py
│   ├── course_service.py
│   ├── cui_news_service.py
│   ├── document_service.py
│   ├── expert_engine.py
│   ├── monitoring_agent.py
│   ├── news_monitor.py
│   ├── notification_service.py
│   ├── ocr_service.py
│   ├── timetable_service.py
│   └── ui_helpers.py
├── assets/sample_documents/      # Sample PNG & PDF notices for OCR testing
└── tests/                        # Automated pytest suite (50+ test cases)
    ├── test_stage1_db.py
    ├── test_stage1_app.py
    ├── test_stage2_core.py
    ├── test_ocr.py
    ├── test_search.py
    ├── test_csp.py
    ├── test_optimization.py
    ├── test_prolog_and_expert.py
    ├── test_stage7_agent_and_lab.py
    ├── test_stage8_acceptance.py
    ├── test_cui_news_stage1.py
    ├── test_cui_news_stage2.py
    ├── test_cui_news_stage3.py
    └── test_cui_news_refinement.py
```

---

## 6. Installation Instructions

```powershell
# 1. Clone the repository
git clone https://github.com/jawaad-stack/CampusMind.git
cd CampusMind

# 2. Create a Python virtual environment
python -m venv .venv

# 3. Install required Python libraries inside .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## 7. Required Software

Before running CampusMind on Windows 11, install:

1. **Python 3.10+** (verified on Python 3.13.15) with `pip`
2. **Git**
3. **Tesseract OCR** (64-bit Windows installer)
4. **SWI-Prolog** (64-bit Windows installer — must match 64-bit Python for `pyswip`)

---

## 8. How to Run the Application

```powershell
# Run the full automated test suite
.\.venv\Scripts\python.exe -m pytest -v

# Launch the CampusMind web application
.\.venv\Scripts\streamlit.exe run app.py
```

Then open **`http://localhost:8501`** in your browser.  
*(Tip: Calling `.\.venv\Scripts\python.exe` and `.\.venv\Scripts\streamlit.exe` directly avoids Windows PowerShell `Activate.ps1` execution-policy errors.)*

---

## 9. How to Install and Configure Tesseract OCR (Windows 11)

1. Install via PowerShell (`winget`) or the UB Mannheim Windows installer:
   ```powershell
   winget install --id UB-Mannheim.TesseractOCR -e
   ```
2. Ensure `C:\Program Files\Tesseract-OCR` is added to your Windows **Path** environment variable (`Edit the system environment variables` → `Environment Variables` → `Path`).
3. Verify in a fresh PowerShell window:
   ```powershell
   tesseract --version
   ```
*(CampusMind also checks `C:\Program Files\Tesseract-OCR\tesseract.exe` automatically as a fallback.)*

---

## 10. How to Install and Configure SWI-Prolog (Windows 11)

1. Install 64-bit SWI-Prolog via PowerShell (`winget`) or `swi-prolog.org`:
   ```powershell
   winget install --id SWI-Prolog.SWI-Prolog -e
   ```
2. Ensure `C:\Program Files\swipl\bin` is added to your Windows **Path** environment variable.
3. Verify in a fresh PowerShell window:
   ```powershell
   swipl --version
   ```
*(CampusMind automatically configures `SWI_HOME_DIR` and `PATH` in `prolog/prolog_interface.py` before initializing `pyswip`.)*

---

## 11. Explanation of Each AI Algorithm

- **BFS (`algorithms/bfs.py`):** Uses a FIFO queue (`deque`) to explore campus nodes level by level. Guarantees the path with the **fewest edges** (hops), ignoring edge weights.
- **DFS (`algorithms/dfs.py`):** Uses a LIFO stack to explore one branch deeply before backtracking. Does not guarantee shortest path.
- **IDS (`algorithms/ids.py`):** Runs depth-limited DFS starting at depth limit `0`, incrementing until the destination is found. Combines BFS hop-optimality with DFS low memory usage.
- **UCS (`algorithms/ucs.py`):** Uses a priority queue (`heapq`) ordered by cumulative cost $g(n)$. Guarantees the **minimum-cost route** on weighted graphs.
- **A* Search (`algorithms/astar.py`):** Uses $f(n) = g(n) + h(n)$ where $g(n)$ is actual path cost and $h(n)$ is an admissible Euclidean or Manhattan heuristic on schematic coordinates.
- **CSP (`algorithms/csp.py`):** Treats study sessions as variables and `(Day, Time Slot)` pairs as domains; uses Backtracking with MRV ordering and **Forward Checking** to prune conflicting values from remaining domains.
- **Hill Climbing (`algorithms/hill_climbing.py`):** Evaluates neighboring timetables and moves uphill (Simple = first better neighbor, Steepest-Ascent = best neighbor, Stochastic = random better neighbor). Can stop in a **local optimum**.
- **Genetic Algorithm (`algorithms/genetic_algorithm.py`):** Encodes timetables as chromosomes, evaluates fitness, and evolves solutions across generations using tournament selection, single-point crossover, mutation, and elitism.
- **SWI-Prolog (`prolog/university_kb.pl`):** Represents university facts and rules using unification, backtracking, conjunction (`,`), disjunction (`;`), recursion (`depends_on/2`), and First-Order Logic inference.
- **Academic Expert System (`services/expert_engine.py`):** Applies IF-THEN rules via **Forward Chaining** (data-driven) and **Backward Chaining** (goal-driven), with Knowledge Acquisition and Explanation modules.
- **Intelligent Agent (`services/monitoring_agent.py`):** Executes an `Observe -> Analyze -> Decide -> Act` loop over SQLite academic records to detect new assignments, attendance drops, low marks, and confirmed notices.

---

## 12. Database Explanation

SQLite (`campusmind.db`) is auto-created by `database/init_db.py` on first launch with 12 tables:

1. `students` — Student profile (`Jawad Ullah`, `SP25-BSE-022`, Software Engineering, Sem 4).
2. `courses` — Enrolled course metadata (`CSC462`, `CSC211`, `CSC301`, `SEN310`, `CSC342`).
3. `enrollments` — Student-to-course enrollment links.
4. `assignments` — Course assignments, due dates, priority, and status.
5. `marks` — Quizzes, assignments, and exam scores.
6. `attendance` — Total, attended, and missed lecture counts.
7. `documents` — Uploaded/scanned notice files and raw OCR text.
8. `extracted_document_info` — Regex-parsed fields and deadline confirmation status.
9. `study_sessions` — Sample and AI-generated weekly study timetable rows.
10. `notifications` — Categorized alerts with read/unread flags and timestamps.
11. `knowledge_base_records` — Configurable Expert System IF-THEN rules.
12. `app_settings` — Policy thresholds (`min_attendance_percentage`, `low_marks_threshold`, `deadline_warning_days`), monitoring intervals, and agent snapshot state.
13. `cui_news_sources` — Official CUI News & Updates sources (`comsats.edu.pk`, `sis.comsats.edu.pk`, `facebook.com/cuiofficial`) and sync status.
14. `cui_news_items` — Deduplicated official announcements and clearly marked offline demo previews (`is_real_source`).

---

## 13. Sample Demonstration Scenarios

- **Scenario A (OCR):** Open **Smart Document Reader**, load `sample_assignment_notice.png` (or `sample_scanned_notice.pdf`), run real Tesseract OCR, review parsed fields, and save to SQLite.
- **Scenario B (Campus Navigation):** Open **Campus Navigator**, select `Gate 1 (Main Gate)` → `Junaid Zaidi Library`, and compare all 5 search algorithms alongside the Google Maps view of CUI Islamabad.
- **Scenario C (CSP Study Planning):** Open **Study Planner → Tab 1 (CSP)** to generate a conflict-free timetable and inspect the Forward Checking trace.
- **Scenario D (Hill Climbing):** Open **Study Planner → Tab 2 (Hill Climbing)** to view initial vs. improved timetable scores and progression chart.
- **Scenario E (Genetic Algorithm):** Open **Study Planner → Tab 3 (Genetic Algorithm)** to see fitness evolve across generations and inspect crossover/mutation.
- **Scenario F (Prolog):** Open **University Knowledge Base → Eligibility & Prerequisites** and compare `jawad` vs `ayesha` for `machine_learning`.
- **Scenario G (Expert System):** Open **Expert System**, test `Computer Networks` (`70%` attendance) or enter a custom attendance `< 75%` to inspect Forward/Backward Chaining explanations.
- **Scenario H (Intelligent Agent):** Add a new assignment in **My Courses** (or **AI Lab Centre → Lab 14**), run the monitoring agent, and verify a `"New assignment"` notification is created in **Notifications**.

---

## 14. Known Limitations

- **Campus Navigator Distances:** Official public CUI Islamabad websites do not publish an internal building-to-building walking distance table; therefore, Google Maps displays the real campus interactively, while the separate AI search graph uses verified building names with clearly labeled **approximate schematic connections** (not exact meters).
- **Offline Maps:** The Google Maps iframe requires internet access; toggling **Offline Mode** keeps all 5 AI search algorithms working locally.
- **No Live University Portal Scraping:** Student marks/attendance/course records use local fictional sample data in SQLite; the CUI News Hub only collects **publicly visible** pages from `comsats.edu.pk` and `sis.comsats.edu.pk` (no authenticated portal scraping).
- **Facebook Page Integration (`cuiofficial`):** Reading public posts from a third-party Facebook Page via the official Meta Graph API requires Meta App Review, Business Verification, and Page Public Content Access (PPCA). Without an authorized `META_GRAPH_ACCESS_TOKEN`, Facebook remains safely inactive (no scraping or restriction bypass).
- **Background Monitoring When Closed:** The in-app daemon thread runs while `streamlit run app.py` is open; for monitoring while closed, schedule `.\.venv\Scripts\python.exe -m services.news_monitor --once` in Windows Task Scheduler.
- **Optional Email Alerts:** SMTP email sending is optional and requires external environment variables (`CAMPUSMIND_SMTP_HOST`, `CAMPUSMIND_SMTP_USER`, `CAMPUSMIND_SMTP_PASSWORD`).
