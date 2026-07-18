from datetime import date
from typing import List
from src.domain.models import TimesheetEntry, TimesheetActionType


class TimesheetAggregator:
    """Core domain service for orchestrating timesheet aggregations."""

    @staticmethod
    def extract_daily_event(
        entries: List[TimesheetEntry], target_date: date
    ) -> List[TimesheetEntry]:
        event_actions: List[TimesheetEntry] = []
        in_event = False

        sorted_entries = sorted(entries, key=lambda x: x.start_time)

        for entry in sorted_entries:
            if (
                entry.action_type == TimesheetActionType.TRAJET_ALLER
                and entry.start_time.date() == target_date
            ):
                in_event = True

            if in_event:
                event_actions.append(entry)
                if entry.action_type == TimesheetActionType.TRAJET_RETOUR:
                    break

        return event_actions
