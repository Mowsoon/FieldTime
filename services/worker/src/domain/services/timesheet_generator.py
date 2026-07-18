import datetime
from typing import Dict, Tuple, List, Optional, Any, Set
from src.domain.models import TimesheetDto, RawEventDto, TimesheetActionType, RawEventType
from src.domain.rules.time_rules import TimeRules


class TimesheetGenerator:
    """Domain service responsible for generating timesheet entries from raw events."""

    TRANSITION_MAP: Dict[Tuple[str, str], TimesheetActionType] = {
        (RawEventType.DEPART_MAISON, RawEventType.ARRIVEE_SITE): TimesheetActionType.TRAJET_ALLER,
        (RawEventType.DEPART_SITE, RawEventType.ARRIVEE_SITE): TimesheetActionType.TRAJET_INTER,
        (RawEventType.ARRIVEE_SITE, RawEventType.DEPART_SITE): TimesheetActionType.INTERVENTION,
        (RawEventType.DEPART_SITE, RawEventType.ARRIVEE_MAISON): TimesheetActionType.TRAJET_RETOUR,
    }

    @classmethod
    def generate(
        cls, events: List[RawEventDto], base_waiting_dates: Optional[Set[datetime.date]] = None
    ) -> List[TimesheetDto]:
        events_sorted = sorted(events, key=lambda e: e.timestamp)
        timesheets: List[TimesheetDto] = []
        base_waiting_dates = base_waiting_dates or set()

        for prev, curr in zip(events_sorted, events_sorted[1:]):
            transition = (prev.event_type, curr.event_type)
            action_type = cls.TRANSITION_MAP.get(transition)

            if not action_type:
                continue

            if (
                action_type == TimesheetActionType.TRAJET_INTER
                and prev.timestamp.date() in base_waiting_dates
            ):
                timesheets.extend(cls._generate_waiting_events(prev, curr))
                continue

            payload: Optional[Dict[str, Any]] = None
            if action_type == TimesheetActionType.INTERVENTION:
                payload = {
                    "project_id": curr.project_id or prev.project_id,
                    "is_hno": TimeRules.is_hno(prev.timestamp, curr.timestamp),
                }

            timesheets.append(
                TimesheetDto(
                    tech_id=curr.tech_id,
                    raw_event_id=curr.id,
                    action_type=action_type,
                    start_time=prev.timestamp,
                    end_time=curr.timestamp,
                    payload=payload,
                )
            )
        return timesheets

    @classmethod
    def _generate_waiting_events(cls, prev: RawEventDto, curr: RawEventDto) -> List[TimesheetDto]:
        arrivee_base_end = prev.timestamp + datetime.timedelta(minutes=30)
        depart_base_start = curr.timestamp - datetime.timedelta(minutes=30)

        return [
            TimesheetDto(
                tech_id=curr.tech_id,
                raw_event_id=curr.id,
                action_type=TimesheetActionType.ARRIVEE_BASE,
                start_time=prev.timestamp,
                end_time=arrivee_base_end,
            ),
            TimesheetDto(
                tech_id=curr.tech_id,
                raw_event_id=curr.id,
                action_type=TimesheetActionType.ATTENTE_BASE,
                start_time=arrivee_base_end,
                end_time=depart_base_start,
            ),
            TimesheetDto(
                tech_id=curr.tech_id,
                raw_event_id=curr.id,
                action_type=TimesheetActionType.DEPART_BASE,
                start_time=depart_base_start,
                end_time=curr.timestamp,
            ),
        ]
