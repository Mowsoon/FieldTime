import { RawTelemetryEvent } from '../../types';

export interface AggregatedTelemetry {
  departed: boolean;
  arrivedHome: boolean;
  activeSiteKey: string | null;
  completedEvents: Record<string, boolean>;
  skippedEvents: Record<string, boolean>;
  isGlobalOubliCase: boolean;
}

export function aggregateTelemetry(events: RawTelemetryEvent[]): AggregatedTelemetry {
  const result: AggregatedTelemetry = {
    departed: false,
    arrivedHome: false,
    activeSiteKey: null,
    completedEvents: {},
    skippedEvents: {},
    isGlobalOubliCase: events.length === 0,
  };

  events.forEach((evt) => {
    if (evt.event_type === 'DEPART_MAISON') result.departed = true;
    else if (evt.event_type === 'ARRIVEE_MAISON') result.arrivedHome = true;
    else if (evt.event_type === 'ARRIVEE_SITE' && evt.project_id)
      result.activeSiteKey = evt.project_id;
    else if (evt.event_type === 'DEPART_SITE' && evt.project_id) {
      result.activeSiteKey = null;
      result.completedEvents[evt.project_id] = true;
    } else if (evt.event_type === 'PASSER' && evt.project_id) {
      result.skippedEvents[evt.project_id] = true;
    }
  });

  return result;
}
