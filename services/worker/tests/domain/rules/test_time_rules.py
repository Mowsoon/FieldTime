import pytest
from datetime import datetime
from src.domain.rules.time_rules import TimeRules


@pytest.mark.parametrize(
    "start_str,end_str,expected",
    [
        ("2023-01-04T09:00:00", "2023-01-04T17:00:00", False),
        ("2023-01-07T09:00:00", "2023-01-07T17:00:00", True),
        ("2023-01-04T07:00:00", "2023-01-04T10:00:00", True),
        ("2023-01-04T15:00:00", "2023-01-04T19:00:00", True),
        ("2023-01-04T09:00:00", None, False),
        ("2023-01-07T09:00:00", None, True),
        ("2023-01-04T07:00:00", None, True),
        ("2023-01-04T19:00:00", None, True),
    ],
)
def test_is_hno(start_str, end_str, expected):
    start = datetime.fromisoformat(start_str)
    end = datetime.fromisoformat(end_str) if end_str else None
    assert TimeRules.is_hno(start, end) is expected


def test_is_am():
    from src.domain.rules.time_rules import TimeRules
    from datetime import datetime

    assert TimeRules.is_am(datetime(2023, 1, 1, 8, 0)) is True
    assert TimeRules.is_am(datetime(2023, 1, 1, 12, 59)) is True
    assert TimeRules.is_am(datetime(2023, 1, 1, 13, 0)) is False
    assert TimeRules.is_am(datetime(2023, 1, 1, 18, 0)) is False
