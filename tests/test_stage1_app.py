"""Smoke tests for Stage 1 Streamlit application and navigation."""

import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def test_app_boots_and_renders_dashboard():
    """Verify app.py launches cleanly and displays the sample student on Dashboard."""
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=10)
    at.run()

    assert not at.exception
    rendered_text = "\n".join([m.value for m in at.markdown] + [c.value for c in at.sidebar.caption])
    assert "Jawad Ullah" in rendered_text
    assert "SP25-BSE-022" in rendered_text
    assert "Software Engineering" in rendered_text
    assert len(at.metric) >= 4
    assert len(at.dataframe) >= 1


def test_all_sidebar_navigation_routes_render_without_errors():
    """Switch through all 10 navigation options and verify no exceptions occur."""
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=10)
    at.run()
    assert not at.exception

    radio = at.sidebar.radio[0]
    options = list(radio.options)
    assert len(options) == 10

    for option in options:
        radio.set_value(option).run()
        assert not at.exception, f"Exception raised when visiting {option}: {at.exception}"
