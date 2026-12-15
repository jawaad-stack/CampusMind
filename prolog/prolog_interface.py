"""Python interface to actual SWI-Prolog using PySwip."""

import os
from pathlib import Path
import shutil


KB_PATH = Path(__file__).resolve().parent / "university_kb.pl"

_PROLOG_ENGINE = None
_LOADED_KB_PATH = None


def ensure_swipl_environment():
    """Ensure SWI-Prolog binary folder is accessible to PySwip on Windows."""
    swipl_exe = shutil.which("swipl")
    if swipl_exe:
        swipl_bin = str(Path(swipl_exe).parent)
        swipl_home = str(Path(swipl_exe).parent.parent)
    else:
        swipl_bin = r"C:\Program Files\swipl\bin"
        swipl_home = r"C:\Program Files\swipl"

    if os.path.exists(swipl_bin) and swipl_bin not in os.environ.get("PATH", ""):
        os.environ["PATH"] = swipl_bin + os.pathsep + os.environ.get("PATH", "")
    if os.path.exists(swipl_home):
        os.environ.setdefault("SWI_HOME_DIR", swipl_home)

    if not shutil.which("swipl") and not os.path.exists(os.path.join(swipl_bin, "swipl.exe")):
        raise FileNotFoundError(
            "SWI-Prolog (swipl.exe) was not found. Please install SWI-Prolog and add its bin folder to PATH."
        )


def get_prolog_engine(kb_path=None):
    """Initialize (once) and return the embedded SWI-Prolog instance with university_kb.pl consulted."""
    global _PROLOG_ENGINE, _LOADED_KB_PATH
    ensure_swipl_environment()

    target_kb = Path(kb_path) if kb_path else KB_PATH
    if not target_kb.exists():
        raise FileNotFoundError(f"Prolog knowledge base file not found: {target_kb}")

    if _PROLOG_ENGINE is None:
        from pyswip import Prolog

        _PROLOG_ENGINE = Prolog()

    posix_kb = str(target_kb.resolve()).replace("\\", "/")
    if _LOADED_KB_PATH != posix_kb:
        _PROLOG_ENGINE.consult(posix_kb)
        _LOADED_KB_PATH = posix_kb

    return _PROLOG_ENGINE


def _normalize_prolog_value(val):
    """Convert PySwip term objects into clean Python strings/numbers."""
    if isinstance(val, bytes):
        return val.decode("utf-8", errors="replace")
    if isinstance(val, (int, float, str)):
        return val
    return str(val)


def run_prolog_query(query_string, kb_path=None):
    """
    Execute an actual SWI-Prolog query string (without trailing period).

    Returns a dict:
      - query: cleaned query string
      - success: bool (True if query succeeded / at least 1 solution)
      - results: list of binding dicts (empty list for ground True/False queries)
      - count: number of solutions
      - is_ground: True if query contained no variables (returns boolean True/False)
    """
    clean_query = query_string.strip().rstrip(".")
    if not clean_query:
        raise ValueError("Prolog query cannot be empty.")

    prolog = get_prolog_engine(kb_path=kb_path)
    raw_solutions = list(prolog.query(clean_query))

    normalized = []
    for sol in raw_solutions:
        if isinstance(sol, dict):
            normalized.append({k: _normalize_prolog_value(v) for k, v in sol.items()})

    is_ground = len(raw_solutions) > 0 and all(sol == {} for sol in raw_solutions)
    return {
        "query": f"{clean_query}.",
        "success": len(raw_solutions) > 0,
        "results": normalized if not is_ground else [],
        "count": len(raw_solutions),
        "is_ground": is_ground,
    }


def check_course_eligibility(student_atom, course_atom, kb_path=None):
    """Query SWI-Prolog for course eligibility and any missing prerequisites."""
    elig_res = run_prolog_query(f"eligible_for({student_atom}, {course_atom})", kb_path=kb_path)
    missing_res = run_prolog_query(
        f"missing_prerequisite({student_atom}, {course_atom}, Prereq)", kb_path=kb_path
    )
    completed_res = run_prolog_query(f"completed({student_atom}, {course_atom})", kb_path=kb_path)
    return {
        "eligible": elig_res["success"],
        "already_completed": completed_res["success"],
        "missing_prerequisites": [row["Prereq"] for row in missing_res["results"]],
    }
