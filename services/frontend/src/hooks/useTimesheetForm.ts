import { useState, useEffect } from 'react';
import { TimesheetEntry } from '../types';
import { useUpdateTimesheetEvent } from './useTimesheetEvent';
import { extractTimeFromISO, validateAndBuildPayload } from '../utils/timesheetLogic';

export default function useTimesheetForm(
  entries: TimesheetEntry[],
  techId: string,
  isEditing: boolean,
  onSuccess: () => void,
  setErrorMsg: (msg: string | null) => void
) {
  const [boundaries, setBoundaries] = useState<string[]>([]);
  const mutation = useUpdateTimesheetEvent(techId);

  useEffect(() => {
    if (entries.length > 0 && isEditing) {
      const initial = [extractTimeFromISO(entries[0].start_time)];
      entries.forEach((e) => {
        initial.push(extractTimeFromISO(e.end_time || e.start_time));
      });
      setBoundaries(initial);
    }
  }, [entries, isEditing]);

  const changeBoundary = (index: number, val: string) => {
    const next = [...boundaries];
    next[index] = val;
    setBoundaries(next);
  };

  const save = () => {
    setErrorMsg(null);
    const baseDateIso = entries[0].start_time;

    const { payload, error } = validateAndBuildPayload(entries, boundaries, baseDateIso);

    if (error || !payload) {
      setErrorMsg(error);
      return;
    }

    mutation.mutate(payload, {
      onSuccess,
      onError: (err: Error) => {
        setErrorMsg(err.message);
      },
    });
  };

  return { boundaries, changeBoundary, save, isPending: mutation.isPending };
}
