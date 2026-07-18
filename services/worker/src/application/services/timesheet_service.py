from src.application.interfaces import IPlanningClient, IRawEventRepository, ITimesheetRepository
from src.domain.services.planning_aggregator import PlanningAggregator
from src.domain.services.timesheet_generator import TimesheetGenerator
from src.domain.models import TimesheetDto
import datetime
from uuid import UUID
from typing import List


class TimesheetApplicationService:
    """Application service responsible for generating timesheets for a given date."""

    def __init__(
        self,
        planning_client: IPlanningClient,
        raw_event_repo: IRawEventRepository,
        timesheet_repo: ITimesheetRepository,
    ):
        self.planning_client = planning_client
        self.raw_event_repo = raw_event_repo
        self.timesheet_repo = timesheet_repo

    def generate_timesheets_for_date(
        self, tech_email: str, tech_id: UUID, target_date: datetime.date
    ) -> List[TimesheetDto]:
        raw_events = self.raw_event_repo.get_by_tech_and_date(tech_id, target_date)
        planning_slots = self.planning_client.fetch_slots(tech_email, target_date)

        waiting_dates = PlanningAggregator.extract_waiting_dates(planning_slots)

        timesheets = TimesheetGenerator.generate(
            events=raw_events, base_waiting_dates=waiting_dates
        )

        return timesheets
