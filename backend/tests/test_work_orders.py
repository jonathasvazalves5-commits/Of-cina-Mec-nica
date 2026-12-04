import pytest

from app.services.work_orders import can_transition_status


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("open", "in_progress"),
        ("open", "cancelled"),
        ("in_progress", "completed"),
        ("in_progress", "cancelled"),
    ],
)
def test_allowed_work_order_transitions(current: str, target: str) -> None:
    assert can_transition_status(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("open", "completed"),
        ("completed", "open"),
        ("cancelled", "in_progress"),
    ],
)
def test_terminal_or_skipped_transitions_are_rejected(current: str, target: str) -> None:
    assert not can_transition_status(current, target)
