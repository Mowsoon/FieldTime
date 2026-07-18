import io
from datetime import date, timedelta, time
from typing import List, Any, Dict

import openpyxl

from src.domain.models import TimesheetEntry, TimesheetStatus, PlanningSlot, UnavailabilitySlot
from src.domain.parsers.lucca_parser import LuccaScheduleParser
from src.domain.parsers.pme_parser import PmeScheduleParser
from src.domain.parsers.payload_parser import PayloadParser


class TimesheetExcelExporter:
    """Domain service responsible for building the Excel timesheet."""

    DEFAULT_AM_START = time(9, 0)
    DEFAULT_AM_END = time(12, 30)
    DEFAULT_PM_START = time(13, 30)
    DEFAULT_PM_END = time(17, 30)

    @classmethod
    def generate(
        cls,
        email: str,
        start_date: date,
        end_date: date,
        lucca_data: Dict[str, Any],
        pme_data: Dict[str, Any] | List[Any],
        timesheets: List[TimesheetEntry],
    ) -> bytes:
        registry: Dict[tuple[str, str], PlanningSlot] = {}
        LuccaScheduleParser.parse(lucca_data, registry)

        pme_unavailabilities = PmeScheduleParser.extract_unavailabilities(pme_data)

        validated_ts = [ts for ts in timesheets if ts.status == TimesheetStatus.VALIDATED]
        ts_by_date = cls._group_timesheets_by_date(validated_ts)
        pme_by_date = cls._group_unavailabilities_by_date(pme_unavailabilities)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Export Timesheet"
        ws.append(["Tech", "Day", "Event", "Start", "End", "Project", "PM"])

        current_date = start_date
        while current_date <= end_date:
            daily_rows = cls._build_daily_rows(
                email,
                current_date,
                registry,
                ts_by_date.get(current_date, []),
                pme_by_date.get(current_date, []),
            )
            for row in daily_rows:
                ws.append(row)

            current_date += timedelta(days=1)

        stream = io.BytesIO()
        wb.save(stream)
        return stream.getvalue()

    @classmethod
    def _group_unavailabilities_by_date(
        cls, unavailabilities: List[UnavailabilitySlot]
    ) -> Dict[date, List[UnavailabilitySlot]]:
        grouped: Dict[date, List[UnavailabilitySlot]] = {}
        for u in unavailabilities:
            grouped.setdefault(u.start_time.date(), []).append(u)
        return grouped

    @classmethod
    def _group_timesheets_by_date(
        cls, timesheets: List[TimesheetEntry]
    ) -> Dict[date, List[TimesheetEntry]]:
        grouped: Dict[date, List[TimesheetEntry]] = {}
        for ts in timesheets:
            grouped.setdefault(ts.start_time.date(), []).append(ts)
        return grouped

    @classmethod
    def _build_daily_rows(
        cls,
        email: str,
        current_date: date,
        registry: Dict[tuple[str, str], PlanningSlot],
        day_ts: List[TimesheetEntry],
        pme_unavailabilities: List[UnavailabilitySlot],
    ) -> List[List[str]]:
        date_str = current_date.isoformat()

        filtered_registry, pme_am, pme_pm = cls._apply_pme_overrides(
            date_str, registry, pme_unavailabilities
        )

        has_unavail_am = (date_str, "AM") in registry or pme_am
        has_unavail_pm = (date_str, "PM") in registry or pme_pm

        return (
            cls._build_lucca_rows(email, date_str, filtered_registry)
            + [cls._build_pme_unavailability_row(email, date_str, u) for u in pme_unavailabilities]
            + cls._extract_valid_timesheet_rows(
                email, date_str, day_ts, has_unavail_am, has_unavail_pm
            )
        )

    @classmethod
    def _apply_pme_overrides(
        cls,
        date_str: str,
        registry: Dict[tuple[str, str], PlanningSlot],
        unavailabilities: List[UnavailabilitySlot],
    ) -> tuple[Dict[tuple[str, str], PlanningSlot], bool, bool]:
        filtered_registry = dict(registry)
        overlaps_am = False
        overlaps_pm = False

        for u in unavailabilities:
            if u.start_time.time() < time(13, 0):
                overlaps_am = True
                cls._remove_overlapped_slot(date_str, "AM", u.label, filtered_registry)

            if u.end_time.time() > time(13, 0):
                overlaps_pm = True
                cls._remove_overlapped_slot(date_str, "PM", u.label, filtered_registry)

        return filtered_registry, overlaps_am, overlaps_pm

    @classmethod
    def _remove_overlapped_slot(
        cls,
        date_str: str,
        period: str,
        pme_label: str,
        registry: Dict[tuple[str, str], PlanningSlot],
    ) -> None:
        slot = registry.get((date_str, period))
        if slot and cls._is_semantic_overlap(slot.type, pme_label):
            registry.pop((date_str, period), None)

    @classmethod
    def _extract_valid_timesheet_rows(
        cls,
        email: str,
        date_str: str,
        day_ts: List[TimesheetEntry],
        has_unavail_am: bool,
        has_unavail_pm: bool,
    ) -> List[List[str]]:
        rows = [
            cls._build_timesheet_row(email, date_str, ts, has_unavail_am, has_unavail_pm)
            for ts in day_ts
        ]
        return [row for row in rows if row is not None]

    @classmethod
    def _build_pme_unavailability_row(
        cls, email: str, date_str: str, u: UnavailabilitySlot
    ) -> List[str]:
        start_str = u.start_time.strftime("%H:%M")
        end_str = u.end_time.strftime("%H:%M")
        remark = str(u.payload.get("remark", "")) if u.payload else ""

        return [email, date_str, u.label, start_str, end_str, remark, ""]

    @classmethod
    def _build_timesheet_row(
        cls, email: str, date_str: str, ts: TimesheetEntry, has_lucca_am: bool, has_lucca_pm: bool
    ) -> List[str] | None:
        is_am = ts.start_time.time() < time(13, 0)

        if (is_am and has_lucca_am) or (not is_am and has_lucca_pm):
            return None

        raw_action = getattr(ts, "action_type", "Unknown")
        event_type = raw_action.value if hasattr(raw_action, "value") else raw_action

        payload = getattr(ts, "payload", None) or {}
        raw_project_id = payload.get("project_id", "") if isinstance(payload, dict) else ""

        project_code, pm_name = PayloadParser.extract_project_and_pm(raw_project_id)

        start_str = ts.start_time.strftime("%H:%M")
        end_str = ts.end_time.strftime("%H:%M") if getattr(ts, "end_time", None) else ""

        return [email, date_str, event_type, start_str, end_str, project_code, pm_name]

    @classmethod
    def _build_lucca_rows(
        cls, email: str, date_str: str, registry: Dict[tuple[str, str], PlanningSlot]
    ) -> List[List[str]]:
        am_slot = registry.get((date_str, "AM"))
        pm_slot = registry.get((date_str, "PM"))

        if am_slot and pm_slot and am_slot.type == pm_slot.type:
            return [
                [
                    email,
                    date_str,
                    am_slot.type,
                    cls.DEFAULT_AM_START.strftime("%H:%M"),
                    cls.DEFAULT_PM_END.strftime("%H:%M"),
                    "",
                    "",
                ]
            ]

        rows: List[List[str]] = []
        if am_slot:
            rows.append(
                [
                    email,
                    date_str,
                    am_slot.type,
                    cls.DEFAULT_AM_START.strftime("%H:%M"),
                    cls.DEFAULT_AM_END.strftime("%H:%M"),
                    "",
                    "",
                ]
            )

        if pm_slot:
            rows.append(
                [
                    email,
                    date_str,
                    pm_slot.type,
                    cls.DEFAULT_PM_START.strftime("%H:%M"),
                    cls.DEFAULT_PM_END.strftime("%H:%M"),
                    "",
                    "",
                ]
            )

        return rows

    @staticmethod
    def _is_semantic_overlap(lucca_type: str, pme_label: str) -> bool:
        lucca_str = lucca_type.lower()
        pme_str = pme_label.lower()
        keywords = ["formation", "récup", "admin", "absence", "congé", "conge", "training"]
        return any(k in lucca_str and k in pme_str for k in keywords)
