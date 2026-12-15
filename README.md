# CampusMind — AI-Powered University Assistant

**Course:** Artificial Intelligence (CSC462)  
**Repository:** [https://github.com/jawaadullah/CampusMind](https://github.com/jawaadullah/CampusMind)

CampusMind is a local, beginner-friendly Python and Streamlit university assistant built step by step to demonstrate practical Artificial Intelligence concepts alongside real academic utilities (SQLite management, Tesseract OCR, and COMSATS University Islamabad campus navigation).

---

## Implemented Features (Stages 1 – 7)

### Stage 1: Project Foundation & Database
- Modular Streamlit application with a dark-navy / light-grey academic theme.
- SQLite database (`campusmind.db`, auto-initialized on first launch) with 12 tables and realistic fictional sample data for **Jawad Ullah (`SP25-BSE-022`, Software Engineering, Semester 4)**.

### Stage 2: Core University Modules
- **Dashboard:** Student profile overview, KPI cards, Plotly attendance overview chart with configurable threshold line, today's study schedule, upcoming deadlines, recent marks, and unread alerts.
- **My Courses:** Full SQLite CRUD (add, view details, edit, delete courses), assignment tracking, marks entry, and attendance metrics across 5 starter courses.
- **Notifications:** Filterable academic alerts, mark read/unread, mark all as read, delete alerts, and create sample notifications.
- **Settings:** Configurable student profile, academic policy thresholds (attendance %, low marks %, deadline window), optional SMTP environment-variable check, and sample-data reset.

### Stage 3: Smart Document Reader (OCR)
- Upload **JPG, JPEG, PNG, or PDF** documents (plus built-in sample notices in `assets/sample_documents/`).
- Extracts selectable text directly from normal PDFs via **PyMuPDF**, and renders image-only/scanned PDFs & images to extract real text via **Tesseract OCR (`pytesseract` + `Pillow`)**.
- Regex-based academic parsing (course name, notice type, title, detected dates, scores/percentages) with editable fields and unconfirmed-by-default deadline review before saving to SQLite.

### Stage 4: Campus Navigator (COMSATS University Islamabad)
- **Interactive Real Campus Map:** Displays **COMSATS University Islamabad (Park Road, Tarlai Kalan, Islamabad)** via a free, no-API-key Google Maps iframe embed (with Satellite / Road Map toggle, optional `GOOGLE_MAPS_API_KEY` support, and Offline fallback mode).
- **Separate AI Search Graph:** Independent schematic graph of verified CUI Islamabad locations connected by clearly marked approximate schematic edges, implementing five search algorithms manually in Python:
  - **Breadth-First Search (`BFS`)** — queue-based, fewest hops
  - **Depth-First Search (`DFS`)** — stack-based branch exploration
  - **Iterative Deepening Search (`IDS`)** — depth-limited iterations breakdown
  - **Uniform Cost Search (`UCS`)** — priority-queue lowest cumulative cost
  - **A* Search (`A*`)** — $f(n) = g(n) + h(n)$ with Euclidean/Manhattan heuristics and `g/h/f` trace
- Side-by-side Plotly route highlighting and 5-algorithm comparison table & charts.

### Stage 5: Intelligent Study Planner
- Configurable subject requirements (hours/sessions, priorities, difficulty, exam deadline cutoffs) and unavailable time slots.
- **Constraint Satisfaction Problem (`algorithms/csp.py`):** Manual backtracking solver with MRV ordering, Unary/Binary/Global constraints, and Forward Checking propagation.
- **Hill Climbing (`algorithms/hill_climbing.py`):** Manual Simple, Steepest-Ascent, and Stochastic Hill Climbing with score progression chart and local-optimum reporting.
- **Genetic Algorithm (`algorithms/genetic_algorithm.py`):** Manual chromosome encoding, initial population, tournament selection, single-point crossover, mutation, and elitism across generations.
- Side-by-side comparison of CSP, Hill Climbing, and GA, plus saving the selected weekly timetable directly into SQLite (`study_sessions`).

### Stage 6: University Knowledge Base (SWI-Prolog) & Academic Expert System
- **SWI-Prolog Knowledge Base (`prolog/university_kb.pl`, `prolog/prolog_interface.py`):** Real SWI-Prolog execution via `pyswip` demonstrating facts, rules, variables, unification, backtracking, recursion (`depends_on/2`), conjunction (AND), disjunction (OR), and First-Order Logic inference.
- **Academic Expert System (`services/expert_engine.py`, `pages/expert_system.py`):** Rule-based advisory engine with **Forward Chaining**, **Backward Chaining**, **Knowledge Acquisition** (add/edit executable rules in SQLite), **Explanation Module**, and configurable university thresholds.

### Stage 7: Intelligent Academic Monitoring Agent & AI Lab Centre
- **Intelligent Monitoring Agent (`services/monitoring_agent.py`):** Implements an `Observe -> Analyze -> Decide -> Act` monitoring cycle over SQLite assignments, attendance, marks, and confirmed OCR documents, generating categorized alerts without duplicating already-observed events.
- **AI Lab Centre (`pages/ai_lab_centre.py`):** Standalone interactive demonstration hub covering all 14 CSC462 AI Lab topics (Python Fundamentals, Python Collections, BFS, DFS, IDS, UCS, A*, Hill Climbing, Genetic Algorithm, CSP, Intro to Prolog, Complex Knowledge Base, Expert System, and Intelligent Agent & First-Order Logic).

---

## Upcoming Modules (Planned Stage 8)
- **Stage 8:** Final Quality Check, Full Viva Guide, and Clean-Install Verification

---

## Required Software (Windows 11)
1. **Python 3.10+** (verified with Python 3.13.15) & `pip`
2. **Git**
3. **Tesseract OCR** (add `C:\Program Files\Tesseract-OCR` to Windows `PATH`)
4. **SWI-Prolog** (64-bit, add `C:\Program Files\swipl\bin` to Windows `PATH`)

---

## Installation & Running Locally

```powershell
# 1. Clone the repository
git clone https://github.com/jawaadullah/CampusMind.git
cd CampusMind

# 2. Create a virtual environment and install Python packages
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3. Run automated tests
.\.venv\Scripts\python.exe -m pytest -v

# 4. Launch the Streamlit application
.\.venv\Scripts\streamlit.exe run app.py
```

Open `http://localhost:8501` in your browser. *(Using `.\.venv\Scripts\python.exe` and `.\.venv\Scripts\streamlit.exe` works even if Windows PowerShell script execution policy blocks `Activate.ps1`.)*

---

## Current Project Structure

```text
CampusMind/
├── app.py                        # Main Streamlit app & sidebar navigation
├── requirements.txt              # Python dependencies
├── README.md                     # Project documentation
├── .gitignore                    # Ignores .venv, *.db, __pycache__, .env
├── .streamlit/config.toml          # UI theme configuration
├── algorithms/                   # Manual AI algorithm implementations
│   ├── bfs.py
│   ├── dfs.py
│   ├── ids.py
│   ├── ucs.py
│   ├── astar.py
│   ├── csp.py
│   ├── hill_climbing.py
│   └── genetic_algorithm.py
├── database/                     # SQLite setup and sample university data
│   ├── db.py
│   ├── init_db.py
│   └── sample_data.py
├── pages/                        # Streamlit UI pages
│   ├── dashboard.py
│   ├── courses.py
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
├── services/                     # Business logic, OCR, graph & DB services
│   ├── campus_graph.py
│   ├── course_service.py
│   ├── document_service.py
│   ├── expert_engine.py
│   ├── monitoring_agent.py
│   ├── notification_service.py
│   ├── ocr_service.py
│   ├── timetable_service.py
│   └── ui_helpers.py
├── assets/sample_documents/      # Sample PNG & PDF notices for OCR demo
└── tests/                        # Automated pytest suite
    ├── test_stage1_db.py
    ├── test_stage1_app.py
    ├── test_stage2_core.py
    ├── test_ocr.py
    ├── test_search.py
    ├── test_csp.py
    ├── test_optimization.py
    ├── test_prolog_and_expert.py
    └── test_stage7_agent_and_lab.py
```
