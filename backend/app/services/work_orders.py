from app.schemas import WorkOrderStatus

_ALLOWED_TRANSITIONS: dict[WorkOrderStatus, frozenset[WorkOrderStatus]] = {
    "open": frozenset({"in_progress", "cancelled"}),
    "in_progress": frozenset({"completed", "cancelled"}),
    "completed": frozenset(),
    "cancelled": frozenset(),
}


def can_transition_status(current: WorkOrderStatus, target: WorkOrderStatus) -> bool:
    return target in _ALLOWED_TRANSITIONS[current]
