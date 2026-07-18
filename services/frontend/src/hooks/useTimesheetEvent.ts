import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { TimesheetEntry, TimesheetEntryUpdate } from '../types';

export default function useTimesheetEvent(techId: string | undefined, targetDate: string) {
  return useQuery<TimesheetEntry[]>({
    queryKey: ['timesheetEvent', techId, targetDate],
    queryFn: async () => {
      if (!techId) return [];

      const response = await fetch(`/api/v1/hr/technicians/${techId}/timesheet?date=${targetDate}`);
      if (!response.ok) {
        throw new Error('Failed to fetch timesheet event data');
      }
      return response.json();
    },
    enabled: Boolean(techId && targetDate),
  });
}

export function useUpdateTimesheetEvent(techId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (payload: TimesheetEntryUpdate[]) => {
      if (!techId) throw new Error('Technician ID is required');

      const response = await fetch(`/api/v1/hr/technicians/${techId}/timesheet/event`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.error || 'Erreur lors de la modification');
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['timesheetEvent'] });
    },
  });
}

export function useRemoveTimesheetIntervention(techId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ eventId, date }: { eventId: string; date: string }) => {
      if (!techId) throw new Error('Technician ID is required');

      const response = await fetch(
        `/api/v1/hr/technicians/${techId}/timesheet/event/${eventId}?date=${date}`,
        {
          method: 'DELETE',
        }
      );

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.error || 'Erreur lors de la suppression');
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['timesheetEvent'] });
    },
  });
}

export function useValidateTimesheetEvents(techId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (eventIds: string[]) => {
      if (!techId) throw new Error('Technician ID is required');

      const response = await fetch(`/api/v1/hr/technicians/${techId}/timesheet/validate`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ event_ids: eventIds }),
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.error || 'Erreur lors de la validation');
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['timesheetEvent'] });
    },
  });
}
