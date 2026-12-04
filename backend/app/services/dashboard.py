def calculate_monthly_summary(
    revenue_cents: int,
    expenses_cents: int,
    parts_cost_cents: int,
    receivables_cents: int,
    completed_orders: int,
) -> dict[str, int]:
    return {
        "revenue_cents": revenue_cents,
        "expenses_cents": expenses_cents,
        "parts_cost_cents": parts_cost_cents,
        "profit_cents": revenue_cents - expenses_cents - parts_cost_cents,
        "receivables_cents": receivables_cents,
        "completed_orders": completed_orders,
    }
