import json
import uuid
from dataclasses import dataclass
from typing import Any, List
from uuid import UUID

from src.domain.models import TimeEntryCreate, ManualTimeAdjustmentMessage, RawEventType


@dataclass(frozen=True)
class RawEventInsertArgs:
    id: UUID
    tech_id: UUID
    event_type: str
    payload: str
    longitude: float
    latitude: float


class EventMapper:
    """Mapper class responsible for converting domain models to database insert arguments."""

    @staticmethod
    def generate_id(tech_id: UUID, event_type: str, timestamp: str) -> UUID:
        unique_string = f"{tech_id}-{event_type}-{timestamp}"
        return uuid.uuid5(uuid.NAMESPACE_OID, unique_string)

    @classmethod
    def from_time_entry(cls, tech_id: UUID, entry: TimeEntryCreate) -> RawEventInsertArgs:
        evt_type = (
            entry.event_type.value if hasattr(entry.event_type, "value") else entry.event_type
        )
        ts_iso = entry.timestamp.isoformat()

        payload: dict[str, Any] = {"timestamp": ts_iso}
        if entry.project_id:
            payload["project_id"] = entry.project_id

        return RawEventInsertArgs(
            id=cls.generate_id(tech_id, evt_type, ts_iso),
            tech_id=tech_id,
            event_type=evt_type,
            payload=json.dumps(payload),
            longitude=entry.longitude,
            latitude=entry.latitude,
        )

    @classmethod
    def from_adjustment(
        cls, tech_id: UUID, form: ManualTimeAdjustmentMessage
    ) -> List[RawEventInsertArgs]:
        events: List[RawEventInsertArgs] = []

        if not form.is_incremental:
            t_depart = form.home_departure_hour.isoformat()
            events.append(cls._build_arg(tech_id, RawEventType.DEPART_MAISON.value, t_depart))

            events.extend(cls._build_interventions(tech_id, form.interventions))

            t_home = form.home_arrival_hour.isoformat()
            events.append(cls._build_arg(tech_id, RawEventType.ARRIVEE_MAISON.value, t_home))
        else:
            events.extend(cls._build_interventions(tech_id, form.interventions))

        return events

    @classmethod
    def _build_interventions(cls, tech_id: UUID, inters: list) -> List[RawEventInsertArgs]:
        events: List[RawEventInsertArgs] = []
        for inter in inters:
            t_arr = inter.arrival_hour.isoformat()
            t_dep = inter.departure_hour.isoformat()
            events.append(
                cls._build_arg(tech_id, RawEventType.ARRIVEE_SITE.value, t_arr, inter.project_id)
            )
            events.append(
                cls._build_arg(tech_id, RawEventType.DEPART_SITE.value, t_dep, inter.project_id)
            )
        return events

    @classmethod
    def _build_arg(
        cls, tech_id: UUID, evt_type: str, timestamp: str, project_id: str | None = None
    ) -> RawEventInsertArgs:
        payload: dict[str, Any] = {"timestamp": timestamp}
        if project_id:
            payload["project_id"] = project_id

        return RawEventInsertArgs(
            id=cls.generate_id(tech_id, evt_type, timestamp),
            tech_id=tech_id,
            event_type=evt_type,
            payload=json.dumps(payload),
            longitude=0.0,
            latitude=0.0,
        )
