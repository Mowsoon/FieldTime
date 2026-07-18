import asyncio
from datetime import date
from uuid import UUID
from typing import List, Dict, Any

from src.application.interfaces import HRRepository
from src.domain.services.timesheet_aggregator import TimesheetAggregator
from src.domain.services.planning_aggregator import PlanningAggregator
from src.domain.models import TimesheetEntryUpdate, TechnicianCreate
from src.infrastructure.clients.lucca_client import LuccaClient
from src.infrastructure.clients.pme_client import PMEClient
from src.domain.services.excel_exporter import TimesheetExcelExporter
from src.domain.services.timesheet_mutation_service import TimesheetMutationService


class HRService:
    """Application service responsible for managing technicians and their timesheets."""

    def __init__(self, repo: HRRepository, lucca_client: LuccaClient, pme_client: PMEClient):
        self._repo = repo
        self._lucca = lucca_client
        self._pme = pme_client

    async def list_technicians(self) -> List[Dict[str, Any]]:
        techs = await self._repo.get_all_technicians()
        return [t.model_dump(mode="json") for t in techs]

    async def add_technician(self, tech_dto: TechnicianCreate) -> Dict[str, Any]:
        tech = await self._repo.create_technician(tech_dto)
        return tech.model_dump(mode="json")

    async def edit_technician(self, tech_id: UUID, tech_dto: TechnicianCreate) -> Dict[str, Any]:
        tech = await self._repo.update_technician(tech_id, tech_dto)
        return tech.model_dump(mode="json")

    async def remove_technician(self, tech_id: UUID) -> None:
        await self._repo.delete_technician(tech_id)

    async def get_planning(
        self, email: str, start_date: date, end_date: date
    ) -> List[Dict[str, Any]]:
        technicians = await self._repo.get_all_technicians()
        tech = next((t for t in technicians if t.email == email), None)
        if tech is None:
            return []

        start_str = start_date.isoformat()
        end_str = end_date.isoformat()

        lucca_data, pme_data = await asyncio.gather(
            self._lucca.fetch_leaves(start_str, end_str, email),
            self._pme.fetch_events(start_str, end_str, email),
        )
        planning_slots = PlanningAggregator.merge_schedules(lucca_data, pme_data)

        days = (end_date - start_date).days + 1
        timesheets = await self._repo.get_timesheets_for_period(tech.id, start_date, days=days)
        planning = PlanningAggregator.aggregate_for_technician(
            tech, timesheets, start_date, end_date, planning_slots
        )
        return planning["slots"]

    async def get_daily_timesheet_event(
        self, technician_id: UUID, target_date: date
    ) -> List[Dict[str, Any]]:
        raw_entries = await self._repo.get_timesheets_for_period(technician_id, target_date, days=2)
        event_entries = TimesheetAggregator.extract_daily_event(raw_entries, target_date)
        return [e.model_dump(mode="json") for e in event_entries]

    async def update_timesheet_event(
        self, technician_id: UUID, updates: List[TimesheetEntryUpdate]
    ) -> None:
        await self._repo.update_timesheet_entries(technician_id, updates)

    async def validate_events(self, technician_id: UUID, event_ids: List[UUID]) -> None:
        if not event_ids:
            return
        await self._repo.validate_timesheet_events(technician_id, event_ids)

    async def export_excel_timesheet(self, email: str, start_date: date, end_date: date) -> bytes:
        technicians = await self._repo.get_all_technicians()
        tech = next((t for t in technicians if t.email == email), None)
        if tech is None:
            raise KeyError(f"Technician with email {email} not found")

        start_str = start_date.isoformat()
        end_str = end_date.isoformat()

        lucca_data, pme_data = await asyncio.gather(
            self._lucca.fetch_leaves(start_str, end_str, email),
            self._pme.fetch_events(start_str, end_str, email),
        )

        days = (end_date - start_date).days + 1
        timesheets = await self._repo.get_timesheets_for_period(tech.id, start_date, days=days)

        return TimesheetExcelExporter.generate(
            email, start_date, end_date, lucca_data, pme_data, timesheets
        )

    async def delete_intervention(
        self, technician_id: UUID, target_date: date, event_id: UUID
    ) -> None:
        daily_entries = await self._repo.get_timesheets_for_period(
            technician_id, target_date, days=1
        )

        if not daily_entries:
            raise KeyError(
                f"No timesheet entries found for technician {technician_id} on {target_date}."
            )

        ids_to_delete, updates = TimesheetMutationService.remove_intervention(
            daily_entries, event_id
        )

        await self._repo.apply_timesheet_mutations(technician_id, ids_to_delete, updates)
