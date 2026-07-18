from typing import Any, List, Set
from datetime import date, timedelta
from src.domain.models import PlanningSlot, Technician, TimesheetEntry
from src.domain.parsers.lucca_parser import LuccaScheduleParser
from src.domain.parsers.pme_parser import PmeScheduleParser


class PlanningAggregator:
    """Core domain service for orchestrating planning and schedule aggregations."""

    WAITING_LABELS = {"attente_mission", "awaiting assignment"}

    @classmethod
    def aggregate_for_technician(
        cls,
        technician: Technician,
        timesheets: List[TimesheetEntry],
        start_date: date,
        end_date: date,
        planning_slots: list[PlanningSlot] | None = None,
    ) -> dict[str, Any]:
        slot_map = cls._build_slot_map(planning_slots)

        slots = cls._generate_slots(start_date, end_date, slot_map)

        return {
            "technician": {
                "id": str(technician.id),
                "name": technician.name,
                "email": technician.email,
            },
            "slots": slots,
        }

    @staticmethod
    def merge_schedules(
        lucca_data: dict[str, Any] | list[Any], pme_data: dict[str, Any] | list[Any]
    ) -> list[PlanningSlot]:
        timeline_registry: dict[tuple[str, str], PlanningSlot] = {}

        LuccaScheduleParser.parse(lucca_data, timeline_registry)
        PmeScheduleParser.parse(pme_data, timeline_registry)

        return list(timeline_registry.values())

    @classmethod
    def extract_waiting_dates(cls, planning_slots: List[PlanningSlot]) -> Set[date]:
        return {
            slot.date
            for slot in planning_slots
            if any(label in slot.type.lower() for label in cls.WAITING_LABELS)
        }

    @staticmethod
    def _build_slot_map(planning_slots: list[PlanningSlot] | None) -> dict[tuple[str, str], str]:
        if not planning_slots:
            return {}
        return {
            (
                ps.date.isoformat() if hasattr(ps.date, "isoformat") else str(ps.date),
                ps.period,
            ): ps.type
            for ps in planning_slots
        }

    @classmethod
    def _generate_slots(
        cls,
        start_date: date,
        end_date: date,
        slot_map: dict[tuple[str, str], str],
    ) -> list[dict[str, Any]]:
        slots: list[dict[str, Any]] = []
        total_days = (end_date - start_date).days + 1

        for i in range(total_days):
            current_date = start_date + timedelta(days=i)
            date_str = current_date.isoformat()

            for period in ("AM", "PM", "HNO"):
                slot_type = cls._resolve_slot_type(date_str, period, slot_map)
                if slot_type:
                    slots.append({"date": date_str, "period": period, "type": slot_type})

        return slots

    @staticmethod
    def _resolve_slot_type(
        date_str: str, period: str, slot_map: dict[tuple[str, str], str]
    ) -> str | None:
        exact_match = slot_map.get((date_str, period))
        if exact_match:
            return exact_match

        if period in ("AM", "PM"):
            day_match = slot_map.get((date_str, "DAY"))
            if day_match:
                return day_match

        return None
