from typing import Any
from datetime import datetime
from src.domain.models import PlanningSlot, UnavailabilitySlot
from src.domain.rules.time_rules import TimeRules


class PmeScheduleParser:
    """Domain parser strictly responsible for PME appointment data extraction."""

    ALLOWED_UNAVAILABILITIES = frozenset(
        {
            "interprojet/idle time",
            "récupération/recovery",
            "récupération hno / night recovery",
            "admin",
            "formation / training",
        }
    )

    ALLOWED_PROJECTS = frozenset(
        {
            "ho/daytime",
            "weekday hno/ooh",
            "weekend hno/ooh",
            "weekend ho/daytime",
        }
    )

    @classmethod
    def parse(
        cls, data: dict[str, Any] | list[Any], registry: dict[tuple[str, str], PlanningSlot]
    ) -> None:
        items = data.get("items", []) if isinstance(data, dict) else data

        for appt in items:
            if not isinstance(appt, dict) or not cls._is_valid(appt.get("status")):
                continue
            cls._handle_appointment(appt, registry)

    @classmethod
    def extract_unavailabilities(cls, data: dict[str, Any] | list[Any]) -> list[UnavailabilitySlot]:
        items = data.get("items", []) if isinstance(data, dict) else data
        unavailabilities: list[UnavailabilitySlot] = []

        for appt in items:
            if not isinstance(appt, dict) or not cls._is_valid(appt.get("status")):
                continue

            label_raw = str(appt.get("label", "")).strip()

            if any(allowed in label_raw.lower() for allowed in cls.ALLOWED_UNAVAILABILITIES):
                slot = cls._build_unavailability_slot(appt, label_raw)
                if slot:
                    unavailabilities.append(slot)

        return unavailabilities

    @classmethod
    def _handle_appointment(
        cls, appt: dict[str, Any], registry: dict[tuple[str, str], PlanningSlot]
    ) -> None:
        start_str = str(appt.get("start", ""))
        if "T" not in start_str:
            return

        date_str = start_str.split("T", 1)[0]
        period = cls._determine_period(appt)
        display_label = cls._resolve_label(appt)

        if display_label and not cls._has_conflict(date_str, period, registry):
            registry[(date_str, period)] = PlanningSlot(
                date=date_str, period=period, type=display_label
            )

    @staticmethod
    def _is_valid(status: Any) -> bool:
        if isinstance(status, dict):
            status_label = status.get("label", "").lower()
            return "validé" in status_label or "validated" in status_label
        if isinstance(status, str):
            status_label = status.lower()
            return (
                "validée" in status_label or "confirmed" in status_label or "validé" in status_label
            )
        return False

    @classmethod
    def _resolve_label(cls, appt: dict[str, Any]) -> str | None:
        label_raw = str(appt.get("label", "")).strip()
        label_lower = label_raw.lower()

        if any(allowed in label_lower for allowed in cls.ALLOWED_PROJECTS):
            return cls._format_project_label(appt)

        if any(allowed in label_lower for allowed in cls.ALLOWED_UNAVAILABILITIES):
            return label_raw

        if label_lower == "note":
            return str(appt.get("remark", "Note"))

        return None

    @staticmethod
    def _format_project_label(appt: dict[str, Any]) -> str:
        project_obj = appt.get("project") or {}
        project_label = project_obj.get("label", "")
        project_fields = project_obj.get("fields") or {}
        project_code = project_fields.get("PROJET", "")

        display_label = (
            f"{project_label} - {project_code}"
            if (project_label and project_code)
            else (project_label or "Projet Spécifique")
        )

        custom_fields = appt.get("fields") or {}
        resp = custom_fields.get("RESPDEPL")
        if resp:
            display_label += f"\n{resp}"

        return display_label

    @classmethod
    def _determine_period(cls, appt: dict[str, Any]) -> str:
        label = str(appt.get("label", "")).lower()
        if "hno" in label and "récupération" not in label:
            return "HNO"

        if cls._is_full_day(appt):
            return "DAY"

        try:
            start_dt = datetime.fromisoformat(str(appt.get("start", "")).replace("Z", "+00:00"))
        except ValueError:
            return "AM"

        if TimeRules.is_hno(start=start_dt):
            return "HNO"

        return "AM" if TimeRules.is_am(start_dt) else "PM"

    @staticmethod
    def _is_full_day(appt: dict[str, Any]) -> bool:
        duration = appt.get("duration", {})
        return (
            appt.get("allDay", False)
            or (duration.get("unit") == "Day" and duration.get("day", 0) >= 1)
            or (duration.get("time", {}).get("hour", 0) >= 7)
        )

    @staticmethod
    def _has_conflict(
        date_str: str, period: str, registry: dict[tuple[str, str], PlanningSlot]
    ) -> bool:
        if period == "DAY":
            return any(
                k in registry for k in [(date_str, "DAY"), (date_str, "AM"), (date_str, "PM")]
            )
        return (date_str, period) in registry or (date_str, "DAY") in registry

    @classmethod
    def _build_unavailability_slot(
        cls, appt: dict[str, Any], label: str
    ) -> UnavailabilitySlot | None:
        start_str = str(appt.get("start", ""))
        end_str = str(appt.get("end", ""))

        if not start_str or not end_str:
            return None

        try:
            start_dt = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
            end_dt = datetime.fromisoformat(end_str.replace("Z", "+00:00"))
        except ValueError:
            return None

        payload: dict[str, Any] = {}
        remark = appt.get("remark")
        if remark:
            payload["remark"] = str(remark)

        return UnavailabilitySlot(
            label=label,
            start_time=start_dt,
            end_time=end_dt,
            payload=payload if payload else None,
        )
