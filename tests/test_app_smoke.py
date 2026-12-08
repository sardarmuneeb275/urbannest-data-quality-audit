"""
Opens the real Streamlit app headlessly and checks it renders without errors.
Needs streamlit installed (pip install -r requirements.txt); skips itself otherwise.
    python tests/test_app_smoke.py      or      pytest tests
"""
from pathlib import Path

try:
    from streamlit.testing.v1 import AppTest
except ImportError:                      # streamlit not installed
    AppTest = None

APP = Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py"


def test_app_renders_without_errors():
    if AppTest is None:
        print("SKIP: streamlit is not installed")
        return
    at = AppTest.from_file(str(APP), default_timeout=90)
    at.run()
    assert not at.exception, f"App raised: {at.exception}"
    assert len(at.tabs) == 4
    assert len(at.metric) >= 8          # 4 score cards + 4 duplicate cards


if __name__ == "__main__":
    test_app_renders_without_errors()
    print("test_app_smoke finished")
