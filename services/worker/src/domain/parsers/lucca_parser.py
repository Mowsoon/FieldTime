from typing import Any
from src.domain.models import PlanningSlot


class LuccaScheduleParser:
    """Domain parser strictly responsible for Lucca leave data extraction."""

    @staticmethod
    def parse(
        data: dict[str, Any] | list[Any], registry: dict[tuple[str, str], PlanningSlot]
    ) -> None:
        items = data.get("data", {}).get("items", []) if isinstance(data, dict) else data

        valid_leaves = (
            leave
            for item in items
            if isinstance(item, dict)
            for leave in item.get("leaves", [])
            if isinstance(leave, dict) and leave.get("isActive", True)
        )

        for leave in valid_leaves:
            account_name = str((leave.get("leaveAccount") or {}).get("name", "Congé"))

            if account_name.lower() == "télétravail":
                continue

            date_str = str(leave.get("date", "")).split("T")[0]
            if not date_str:
                continue

            is_am = leave.get("isAM", leave.get("isAm", True))
            period = "AM" if is_am else "PM"

            registry[(date_str, period)] = PlanningSlot(
                date=date_str, period=period, type=account_name
            )
