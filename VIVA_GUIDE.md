# CampusMind — Viva & Course Evaluation Guide (CSC462)

This guide summarizes all implemented AI concepts, where each concept lives in the codebase, how it works inside CampusMind, a recommended 5-minute viva demonstration order, and sample viva questions with concise answers.

---

## 1. AI Concepts Implemented & Lab Manual Mapping

| Lab Manual Concept | AI Lab Centre Tab | Main Project Module(s) | Implementation Files |
| :--- | :--- | :--- | :--- |
| **Python Fundamentals** | Lab 1 | All modules | [pages/ai_lab_centre.py](pages/ai_lab_centre.py) |
| **Python Collections** (List, Tuple, Set, Dict) | Lab 2 | Courses, Timetable, Graph, Expert Engine | [pages/ai_lab_centre.py](pages/ai_lab_centre.py), [services/campus_graph.py](services/campus_graph.py) |
| **Breadth-First Search (BFS)** | Lab 3 | Campus Navigator | [algorithms/bfs.py](algorithms/bfs.py) |
| **Depth-First Search (DFS)** | Lab 4 | Campus Navigator | [algorithms/dfs.py](algorithms/dfs.py) |
| **Iterative Deepening Search (IDS)** | Lab 5 | Campus Navigator | [algorithms/ids.py](algorithms/ids.py) |
| **Uniform Cost Search (UCS)** | Lab 6 | Campus Navigator | [algorithms/ucs.py](algorithms/ucs.py) |
| **A* Search** | Lab 7 | Campus Navigator | [algorithms/astar.py](algorithms/astar.py) |
| **Hill Climbing** (Simple, Steepest-Ascent, Stochastic) | Lab 8 | Study Planner | [algorithms/hill_climbing.py](algorithms/hill_climbing.py) |
| **Genetic Algorithm** | Lab 9 | Study Planner | [algorithms/genetic_algorithm.py](algorithms/genetic_algorithm.py) |
| **Constraint Satisfaction Problem (CSP)** | Lab 10 | Study Planner | [algorithms/csp.py](algorithms/csp.py) |
| **Introduction to Prolog** | Lab 11 | University Knowledge Base | [prolog/university_kb.pl](prolog/university_kb.pl), [prolog/prolog_interface.py](prolog/prolog_interface.py) |
| **Complex Knowledge Base** | Lab 12 | University Knowledge Base | [prolog/university_kb.pl](prolog/university_kb.pl), [pages/knowledge_base.py](pages/knowledge_base.py) |
| **Rule-Based Expert System** (Forward & Backward Chaining) | Lab 13 | Expert System | [services/expert_engine.py](services/expert_engine.py), [pages/expert_system.py](pages/expert_system.py) |
| **Intelligent Agent & First-Order Logic** | Lab 14 | Notifications & Knowledge Base | [services/monitoring_agent.py](services/monitoring_agent.py), [prolog/university_kb.pl](prolog/university_kb.pl) |
| **Additional Feature: Real OCR & PDF Parsing** | — | Smart Document Reader | [services/ocr_service.py](services/ocr_service.py), [services/document_service.py](services/document_service.py) |

---

## 2. How Each Algorithm Works in CampusMind (Simple Explanation)

- **BFS:** Uses a FIFO queue (`deque`) to visit buildings layer by layer from `Gate 1 (Main Gate)` outward. Finds the route with the fewest edges.
- **DFS:** Uses a LIFO stack to follow one campus branch all the way before backtracking. Fast to code, not guaranteed optimal.
- **IDS:** Runs depth-limited DFS starting at depth `0`, then `1`, `2`, ... until the goal is reached. Gets BFS-like minimum-hop paths with DFS-like memory.
- **UCS:** Uses a priority queue (`heapq`) sorted by total schematic path cost $g(n)$ so cheaper routes win even if they take more hops.
- **A* Search:** Uses $f(n) = g(n) + h(n)$, adding an admissible Euclidean/Manhattan straight-line estimate $h(n)$ so it searches toward the destination faster than UCS while staying optimal.
- **CSP:** Schedules each required study session variable into `(Day, Time Slot)` domains using Backtracking, Minimum Remaining Values (MRV), and Forward Checking (removing conflicting slots from remaining variables early).
- **Hill Climbing:** Starts with an imperfect timetable and repeatedly moves one session to a better slot until no neighbor improves the score (local optimum).
- **Genetic Algorithm:** Encodes a full timetable as a chromosome list, scores a population of candidates, picks parents via tournament selection, swaps genes via single-point crossover, mutates random slots, and keeps the best solutions via elitism.
- **SWI-Prolog:** Stores university facts (`student`, `prerequisite`, `completed`, `enrolled`, `teaches`) and rules (`eligible_for`, recursive `depends_on`, FOL `academic_relationship`) and answers queries using real SWI-Prolog unification and backtracking.
- **Expert System:** Applies configurable `IF-THEN` rules in SQLite using Forward Chaining (facts → conclusions) and Backward Chaining (hypothesis → check supporting facts), explaining every rule that fired.
- **Intelligent Agent:** Observes SQLite academic tables, compares them to its stored snapshot (`agent_last_snapshot`), decides what changed (e.g., new assignment), and creates SQLite notifications.

---

## 3. Recommended Live Demonstration Sequence (5–7 Minutes)

1. **Dashboard & Courses (1 min):** Show `Jawad Ullah (SP25-BSE-022)` KPIs, attendance chart flagging `CSC342` at `70%`, and edit/inspect a course in **My Courses**.
2. **Smart Document Reader / OCR (1 min):** Load `sample_assignment_notice.png` (and optionally `sample_scanned_notice.pdf`), point out real Tesseract OCR extraction + regex parsing (`Data Structures`, `Assignment 2`, `20 December 2026`), and show the unconfirmed-by-default deadline review.
3. **Campus Navigator (1.5 min):** Show COMSATS University Islamabad on the Google Map, toggle Satellite/Road view, then compare BFS, DFS, IDS, UCS, and A* from `Gate 1 (Main Gate)` to `Junaid Zaidi Library` on the separate AI graph.
4. **Study Planner (1 min):** Show CSP timetable + Forward Checking trace, Hill Climbing score chart, and Genetic Algorithm fitness curve.
5. **University Knowledge Base & Expert System (1.5 min):** Check `jawad` vs `ayesha` eligibility for `machine_learning` in SWI-Prolog; switch to **Expert System** to demonstrate Forward & Backward Chaining on low attendance (`< 75%`).
6. **Intelligent Agent & AI Lab Centre (1 min):** In **AI Lab Centre → Lab 14**, add a sample assignment and run the Monitoring Agent cycle to show a new alert appearing in **Notifications**.

---

## 4. Sample Viva Questions and Answers

**Q1: Why is BFS different from UCS and A\* in Campus Navigator?**  
**A:** BFS treats every edge equally and minimizes the number of hops (edges), whereas UCS and A\* minimize the total weighted cost $g(n)$. A\* also uses an admissible heuristic $h(n)$ to guide search toward the destination.

**Q2: Why did you keep the AI search graph separate from Google Maps?**  
**A:** Google Maps displays the real COMSATS University Islamabad campus visually without scraping or copying Google's map database, while our manual BFS, DFS, IDS, UCS, and A\* algorithms run transparently on an explicit Python adjacency graph.

**Q3: Does Hill Climbing always find the best possible study timetable?**  
**A:** No. Hill Climbing only checks immediate single-move neighbors, so it can get stuck in a **local optimum**. That is why CampusMind also implements CSP (guaranteed valid satisfaction when feasible) and Genetic Algorithm (population-based global search).

**Q4: How does Forward Checking improve CSP backtracking?**  
**A:** Right after assigning a slot to one session, Forward Checking removes conflicting slots from unassigned sessions' domains. If any variable's domain becomes empty, the solver backtracks immediately instead of wasting steps down a dead-end branch.

**Q5: How do you prove you are using real Prolog and not Python `if-else` statements?**  
**A:** All facts and rules live in [prolog/university_kb.pl](prolog/university_kb.pl), and [prolog/prolog_interface.py](prolog/prolog_interface.py) executes queries directly inside the installed SWI-Prolog engine via `pyswip`.

**Q6: What is the difference between Forward Chaining and Backward Chaining in your Expert System?**  
**A:** Forward Chaining is data-driven: it starts with facts (like `attendance_pct = 70`) and fires matching rules to derive conclusions (`attendance_warning`). Backward Chaining is goal-driven: it starts with a question (`high_academic_risk`) and checks whether supporting subgoals and facts prove it.

**Q7: How does your OCR handle a scanned PDF versus a normal PDF?**  
**A:** PyMuPDF checks each page for selectable text first. If a page has selectable text, it extracts it directly; if a page is a scanned image with no text layer, PyMuPDF renders it to a PNG and passes it to Tesseract OCR (`pytesseract`).

**Q8: What makes your Monitoring Agent an Intelligent Agent?**  
**A:** It operates in a percept-action cycle: it **observes** the SQLite database environment, **analyzes** changes compared to its internal state snapshot, **decides** which events require attention, and **acts** by creating categorized notifications without duplicating prior alerts.
