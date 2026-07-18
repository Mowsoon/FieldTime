import { TimesheetEntry, TimesheetEntryUpdate } from '../types';

export const extractTimeFromISO = (isoString: string): string => {
  if (!isoString) return '';
  const date = new Date(isoString);
  return date.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });
};

export const applyTimeToBaseDate = (baseIso: string, timeStr: string): string => {
  const date = new Date(baseIso);
  const [hours, minutes] = timeStr.split(':').map(Number);
  date.setHours(hours, minutes, 0, 0);
  return date.toISOString();
};

export function validateAndBuildPayload(
  entries: TimesheetEntry[],
  bounds: string[],
  baseDateIso: string
): { payload: TimesheetEntryUpdate[] | null; error: string | null } {
  const payload: TimesheetEntryUpdate[] = [];

  for (let i = 0; i < bounds.length - 1; i += 1) {
    if (!bounds[i] || !bounds[i + 1]) {
      return { payload: null, error: 'Veuillez remplir toutes les heures.' };
    }
    if (bounds[i] >= bounds[i + 1]) {
      return {
        payload: null,
        error: `Erreur chronologique : ${bounds[i]} ne peut pas être supérieur ou égal à ${bounds[i + 1]}.`,
      };
    }
  }

  for (let i = 0; i < entries.length; i += 1) {
    const startISO = applyTimeToBaseDate(baseDateIso, bounds[i]);
    const endISO = applyTimeToBaseDate(baseDateIso, bounds[i + 1]);

    const isChanged = startISO !== entries[i].start_time || endISO !== entries[i].end_time;

    payload.push({
      id: entries[i].id,
      action_type: entries[i].action_type,
      start_time: startISO,
      end_time: endISO,
      status: isChanged ? 'MODIFIED' : entries[i].status,
      payload: entries[i].payload,
    });
  }

  return { payload, error: null };
}
