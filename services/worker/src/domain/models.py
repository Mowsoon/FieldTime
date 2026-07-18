from uuid import UUID
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Literal, Dict, Any
import datetime
from enum import Enum


class RawEventType(str, Enum):
    DEPART_MAISON = "DEPART_MAISON"
    ARRIVEE_SITE = "ARRIVEE_SITE"
    DEPART_SITE = "DEPART_SITE"
    ARRIVEE_MAISON = "ARRIVEE_MAISON"


class TimesheetActionType(str, Enum):
    TRAJET_ALLER = "TRAJET_ALLER"
    INTERVENTION = "INTERVENTION"
    TRAJET_INTER = "TRAJET_INTER"
    TRAJET_RETOUR = "TRAJET_RETOUR"
    ARRIVEE_BASE = "ARRIVEE_BASE"
    ATTENTE_BASE = "ATTENTE_BASE"
    DEPART_BASE = "DEPART_BASE"


class TimesheetStatus(str, Enum):
    PENDING = "PENDING"
    VALIDATED = "VALIDATED"
    MODIFIED = "MODIFIED"
    DEFAULT_FORFAIT = "DEFAULT_FORFAIT"


class AppHealth(BaseModel):
    status: str = "healthy"


class TechnicianCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    base_latitude: float = Field(..., ge=-90.0, le=90.0)
    base_longitude: float = Field(..., ge=-180.0, le=180.0)


class Technician(TechnicianCreate):
    id: UUID


class PlanningSlot(BaseModel):
    model_config = {"frozen": True}

    date: datetime.date = Field(..., description="Date of the slot (YYYY-MM-DD)")
    period: Literal["AM", "PM", "DAY", "HNO"] = Field(..., description="Time period of the slot")
    type: str = Field(
        ..., description="Label of the activity (Congé, Project Name, Unavailability, etc.)"
    )


class TimeEntryCreate(BaseModel):
    email: str = Field(..., description="Technician email")
    event_type: str = Field(
        ..., description="'DEPART_MAISON', 'ARRIVEE_SITE', 'DEPART_SITE', 'ARRIVEE_MAISON'"
    )
    timestamp: datetime.datetime = Field(..., description="Exact time of the time entry")
    longitude: float = Field(..., description="Longitude of the time entry")
    latitude: float = Field(..., description="Latitude of the time entry")
    project_id: Optional[str] = Field(None, description="Project Number")


class FieldTimeEntryRequest(BaseModel):
    email: str = Field(..., description="Technician email")
    event_type: str = Field(..., description="Type of event triggered by the technician")
    date: datetime.date = Field(..., description="Date context of the event (YYYY-MM-DD)")
    project_id: Optional[str] = Field(None, description="Project Number if applicable")


class ManualInterventionItem(BaseModel):
    project_id: str = Field(..., description="Project Number")
    arrival_hour: datetime.datetime = Field(..., description="Exact time of arrival")
    departure_hour: datetime.datetime = Field(..., description="Exact time of departure")


class ManualTimeAdjustmentMessage(BaseModel):
    email: str = Field(..., description="Technician email")
    is_incremental: bool = Field(..., description="Incremental or full time adjustment")
    date: datetime.date = Field(..., description="Date of adjustment (YYYY-MM-DD)")
    home_departure_hour: Optional[datetime.datetime] = Field(
        None, description="Exact time of departure from home"
    )
    home_arrival_hour: Optional[datetime.datetime] = Field(
        None, description="Exact time of arrival at home"
    )
    interventions: List[ManualInterventionItem] = Field(default_factory=list)


class AdjustmentRejectedMessage(BaseModel):
    recipient: EmailStr = Field(..., description="Technician email receiving the rejection notice")
    date: datetime.date = Field(..., description="Date of the rejected adjustment (YYYY-MM-DD)")
    reason: str = Field(..., description="Business reason for the rejection")
    occurred_at: datetime.datetime = Field(..., description="When the rejection was recorded")


class InactivityReportMessage(BaseModel):
    recipient: EmailStr = Field(..., description="Manager email receiving the report")
    subject: str = Field(..., description="Email subject")
    inactive_technicians: List[EmailStr] = Field(
        ..., description="Emails of technicians without recent activity"
    )
    generated_at: datetime.datetime = Field(..., description="Report generation timestamp")


class RawEventDto(BaseModel):
    model_config = {"frozen": True}

    id: UUID
    tech_id: UUID
    event_type: str
    timestamp: datetime.datetime
    project_id: Optional[str] = None


class TimesheetDto(BaseModel):
    model_config = {"frozen": True}

    tech_id: UUID
    raw_event_id: UUID
    action_type: TimesheetActionType
    start_time: datetime.datetime
    end_time: datetime.datetime
    payload: Optional[Dict[str, Any]] = None


class TimesheetEntry(BaseModel):
    model_config = {"frozen": True}

    id: UUID
    tech_id: UUID
    raw_event_id: Optional[UUID] = None
    action_type: TimesheetActionType
    start_time: datetime.datetime
    end_time: Optional[datetime.datetime] = None
    status: TimesheetStatus
    payload: Optional[Dict[str, Any]] = None


class TimesheetEntryUpdate(BaseModel):
    model_config = {"frozen": True}

    id: UUID
    action_type: TimesheetActionType
    start_time: datetime.datetime
    end_time: Optional[datetime.datetime] = None
    status: TimesheetStatus
    payload: Optional[Dict[str, Any]] = None


class UnavailabilitySlot(BaseModel):
    model_config = {"frozen": True}

    label: str = Field(
        ..., description="Label of the unavailability (e.g., 'formation / training')"
    )
    start_time: datetime.datetime = Field(..., description="Exact start time of the unavailability")
    end_time: datetime.datetime = Field(..., description="Exact end time of the unavailability")
    payload: Optional[Dict[str, Any]] = Field(
        default=None, description="Optional payload containing remarks or extra data"
    )
