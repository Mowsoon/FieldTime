import { useState, useEffect, useMemo } from 'react';
import { TimesheetEntry, TimesheetEntryUpdate } from '../types';
import { useUpdateTimesheetEvent } from './useTimesheetEvent';
import { applyTimeToBaseDate } from '../utils/timesheetLogic';
import {
  computeTimelineWithIntervention,
  InterventionDraft,
} from '../core/domain/timesheetIntervention';

export interface InterventionFormState {
  projectId: string;
  startHour: string;
  endHour: string;
}

const EMPTY_FORM: InterventionFormState = { projectId: '', startHour: '', endHour: '' };

export default function useInterventionForm(
  entries: TimesheetEntry[],
  techId: string,
  isAdding: boolean,
  onSuccess: () => void,
  setErrorMsg: (msg: string | null) => void
) {
  const [form, setForm] = useState<InterventionFormState>(EMPTY_FORM);
  const [draftIds, setDraftIds] = useState<{ id: string; connectorId: string } | null>(null);
  const mutation = useUpdateTimesheetEvent(techId);

  useEffect(() => {
    if (isAdding) {
      setForm(EMPTY_FORM);
      setDraftIds({ id: crypto.randomUUID(), connectorId: crypto.randomUUID() });
    }
  }, [isAdding]);

  const updateField = (field: keyof InterventionFormState, value: string) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const preview = useMemo(() => {
    const baseDateIso = entries[0]?.start_time;
    if (!draftIds || !form.startHour || !form.endHour || !baseDateIso) {
      return { entries, touchedIds: [] as string[], error: null as string | null };
    }

    const draft: InterventionDraft = {
      id: draftIds.id,
      connectorId: draftIds.connectorId,
      projectId: form.projectId,
      start_time: applyTimeToBaseDate(baseDateIso, form.startHour),
      end_time: applyTimeToBaseDate(baseDateIso, form.endHour),
    };
    return computeTimelineWithIntervention(entries, draft, techId);
  }, [entries, form, draftIds, techId]);

  const save = () => {
    setErrorMsg(null);

    if (!form.projectId) {
      setErrorMsg('Le numéro de projet est requis.');
      return;
    }
    if (!form.startHour || !form.endHour) {
      setErrorMsg('Veuillez renseigner les heures de début et de fin.');
      return;
    }
    if (preview.error) {
      setErrorMsg(preview.error);
      return;
    }

    const touched = new Set(preview.touchedIds);
    const payload: TimesheetEntryUpdate[] = preview.entries
      .filter((e) => touched.has(e.id))
      .map((e) => ({
        id: e.id,
        action_type: e.action_type,
        start_time: e.start_time,
        end_time: e.end_time,
        status: e.status,
        payload: e.payload,
      }));

    mutation.mutate(payload, {
      onSuccess,
      onError: (err: Error) => setErrorMsg(err.message),
    });
  };

  return { form, updateField, preview, save, isPending: mutation.isPending };
}
