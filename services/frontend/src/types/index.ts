export interface Technician {
  id: string;
  name: string;
  email: string;
  base_latitude: number;
  base_longitude: number;
}

export interface DateOption {
  ymd: string;
  label: string;
}

export interface EventStyle {
  borderLeftColor: string;
  color: string;
}

export interface ManualIntervention {
  id?: string;
  projectId: string;
  arrivalHour: string;
  departureHour: string;
}

export interface RawTelemetryEvent {
  event_type: string;
  project_id: string | null;
  timestamp: string;
}

export interface StatusMessage {
  type: 'success' | 'error';
  text: string;
}

export interface TimesheetEntry {
  id: string;
  tech_id: string;
  raw_event_id: string | null;
  action_type:
    | 'TRAJET_ALLER'
    | 'INTERVENTION'
    | 'TRAJET_INTER'
    | 'TRAJET_RETOUR'
    | 'ARRIVEE_BASE'
    | 'ATTENTE_BASE'
    | 'DEPART_BASE';
  start_time: string;
  end_time: string | null;
  status: 'PENDING' | 'VALIDATED' | 'MODIFIED' | 'DEFAULT_FORFAIT';
  payload: Record<string, unknown> | null;
}

export interface TimesheetEntryUpdate {
  id: string;
  action_type:
    | 'TRAJET_ALLER'
    | 'INTERVENTION'
    | 'TRAJET_INTER'
    | 'TRAJET_RETOUR'
    | 'ARRIVEE_BASE'
    | 'ATTENTE_BASE'
    | 'DEPART_BASE';
  start_time: string;
  end_time: string | null;
  status: 'PENDING' | 'VALIDATED' | 'MODIFIED' | 'DEFAULT_FORFAIT';
  payload: Record<string, unknown> | null;
}
