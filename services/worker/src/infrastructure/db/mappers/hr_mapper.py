import json
from src.domain.models import Technician, TimesheetEntry


class HRMapper:
    """Mapper class responsible for converting database records to domain models."""

    @staticmethod
    def to_technician(record: dict) -> Technician:
        return Technician(**record)

    @staticmethod
    def to_timesheet_entry(record: dict) -> TimesheetEntry:
        if isinstance(record.get("payload"), str):
            record["payload"] = json.loads(record["payload"])
        return TimesheetEntry(**record)
