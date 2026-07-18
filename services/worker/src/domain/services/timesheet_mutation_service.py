import datetime
from typing import List, Tuple, Dict, Any, Optional

from uuid import UUID
from src.domain.models import (
    TimesheetEntry,
    TimesheetEntryUpdate,
    TimesheetActionType,
    TimesheetStatus,
)
from src.domain.rules.time_rules import TimeRules
from src.domain.exceptions import ValidatedEventMutationError


class TimesheetMutationService:
    """Domain service responsible for mutating timesheet entries based on interventions."""

    WAITING_SEQUENCE = (
        TimesheetActionType.ARRIVEE_BASE,
        TimesheetActionType.ATTENTE_BASE,
        TimesheetActionType.DEPART_BASE,
    )

    @classmethod
    def inject_intervention(
        cls,
        gap_entries: List[TimesheetEntry],
        inter_start: datetime.datetime,
        inter_end: datetime.datetime,
        project_id: str,
    ) -> List[TimesheetEntryUpdate]:

        cls._validate_gap(gap_entries, inter_start, inter_end)

        gap_start = gap_entries[0].start_time
        gap_end = gap_entries[-1].end_time

        target_blocks = [
            (TimesheetActionType.TRAJET_INTER, gap_start, inter_start, None),
            (
                TimesheetActionType.INTERVENTION,
                inter_start,
                inter_end,
                {"project_id": project_id, "is_hno": TimeRules.is_hno(inter_start, inter_end)},
            ),
            (TimesheetActionType.TRAJET_INTER, inter_end, gap_end, None),
        ]

        current_sequence = tuple(e.action_type for e in gap_entries)

        if current_sequence == cls.WAITING_SEQUENCE:
            return cls._map_to_updates(gap_entries, target_blocks)

        raise ValueError(f"Existing sequence {current_sequence} is not supported")

    @classmethod
    def remove_intervention(
        cls, daily_entries: List[TimesheetEntry], target_id: UUID
    ) -> Tuple[List[UUID], List[TimesheetEntryUpdate]]:
        entries = sorted(daily_entries, key=lambda e: e.start_time)
        target_idx = next((i for i, e in enumerate(entries) if e.id == target_id), None)

        if target_idx is None:
            raise ValueError("Target intervention not found in daily entries.")

        target = entries[target_idx]

        if target.action_type != TimesheetActionType.INTERVENTION:
            raise ValueError("Target entry is not an intervention.")

        if target.status == TimesheetStatus.VALIDATED:
            raise ValidatedEventMutationError("Cannot mutate a validated event.")

        if sum(1 for e in entries if e.action_type == TimesheetActionType.INTERVENTION) == 1:
            return [e.id for e in entries], []

        prev_e = entries[target_idx - 1]
        next_e = entries[target_idx + 1]

        if next_e.action_type == TimesheetActionType.TRAJET_RETOUR:
            return [target.id, prev_e.id], [
                TimesheetEntryUpdate(
                    id=next_e.id,
                    action_type=next_e.action_type,
                    start_time=entries[target_idx - 2].end_time,
                    end_time=next_e.end_time,
                    status=TimesheetStatus.MODIFIED,
                    payload=next_e.payload,
                )
            ]

        return [target.id, next_e.id], [
            TimesheetEntryUpdate(
                id=prev_e.id,
                action_type=prev_e.action_type,
                start_time=prev_e.start_time,
                end_time=entries[target_idx + 2].start_time,
                status=TimesheetStatus.MODIFIED,
                payload=prev_e.payload,
            )
        ]

    @staticmethod
    def _map_to_updates(
        existing_entries: List[TimesheetEntry],
        target_blocks: List[
            Tuple[
                TimesheetActionType, datetime.datetime, datetime.datetime, Optional[Dict[str, Any]]
            ]
        ],
    ) -> List[TimesheetEntryUpdate]:
        return [
            TimesheetEntryUpdate(
                id=existing.id,
                action_type=target_action,
                start_time=target_start,
                end_time=target_end,
                status=TimesheetStatus.MODIFIED,
                payload=target_payload,
            )
            for existing, (target_action, target_start, target_end, target_payload) in zip(
                existing_entries, target_blocks
            )
        ]

    @staticmethod
    def _validate_gap(
        gap_entries: List[TimesheetEntry],
        inter_start: datetime.datetime,
        inter_end: datetime.datetime,
    ) -> None:
        if not gap_entries:
            raise ValueError("No lines to inject intervention into.")
        if inter_start >= inter_end:
            raise ValueError("The duration of the intervention is invalid.")
        if inter_start < gap_entries[0].start_time or inter_end > gap_entries[-1].end_time:
            raise ValueError("The intervention is outside the gap.")
