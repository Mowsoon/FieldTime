import { useMemo } from 'react';
import { TimesheetEntry } from '../types';
import { useRemoveTimesheetIntervention } from './useTimesheetEvent';
import {
  computeTimelineWithoutIntervention,
  RemovalComputation,
} from '../core/domain/timesheetIntervention';

const EMPTY_REMOVAL: RemovalComputation = {
  entries: [],
  touchedIds: [],
  error: null,
  isFullDeletion: false,
};

export default function useRemoveInterventionForm(
  entries: TimesheetEntry[],
  techId: string,
  targetEntry: TimesheetEntry | null,
  onSuccess: () => void,
  setErrorMsg: (msg: string | null) => void
) {
  const mutation = useRemoveTimesheetIntervention(techId);

  const preview: RemovalComputation = useMemo(() => {
    if (!targetEntry) return EMPTY_REMOVAL;
    return computeTimelineWithoutIntervention(entries, targetEntry.id);
  }, [entries, targetEntry]);

  const save = () => {
    if (!targetEntry) return;
    setErrorMsg(null);

    const targetDate = targetEntry.start_time.split('T')[0];

    mutation.mutate(
      { eventId: targetEntry.id, date: targetDate },
      {
        onSuccess,
        onError: (err: Error) => setErrorMsg(err.message),
      }
    );
  };

  return { preview, save, isPending: mutation.isPending };
}
