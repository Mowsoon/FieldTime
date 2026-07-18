import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import apiClient from '../core/client';

export interface Technician {
  id: string;
  name: string;
  email: string;
  base_latitude: number;
  base_longitude: number;
}

export const useFieldState = (email: string, date: string) =>
  useQuery({
    queryKey: ['fieldState', email, date],
    queryFn: async () => {
      const { data, error } = await apiClient.GET('/api/v1/tech/field/state', {
        params: {
          query: { email, date },
        },
      });

      if (error) {
        throw new Error(error.message || 'Failed to fetch field state');
      }
      return data;
    },
    enabled: Boolean(email && date),
  });

export const useTimeAdjustment = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (payload: { email: string; date: string; event_type: string }) => {
      const { data, error } = await apiClient.POST('/api/v1/tech/field/time-adjustment', {
        body: payload,
      });

      if (error) {
        throw new Error(error.message || 'Failed to submit adjustment');
      }
      return data;
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({
        queryKey: ['fieldState', variables.email],
      });
    },
  });
};

export function useTechnicians(enabled = true) {
  const queryClient = useQueryClient();

  const {
    data: technicians = [],
    error,
    isLoading,
  } = useQuery<Technician[], Error>({
    queryKey: ['technicians'],
    queryFn: async () => {
      const response = await fetch('/api/v1/hr/technicians');
      if (!response.ok) throw new Error(`HTTP Error: ${String(response.status)}`);
      return response.json();
    },
    enabled,
  });

  const addMutation = useMutation({
    mutationFn: async (payload: Omit<Technician, 'id'>) => {
      const response = await fetch('/api/v1/hr/technicians', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (!response.ok) throw new Error(`HTTP Error: ${String(response.status)}`);
      return response.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['technicians'] });
    },
  });

  const updateMutation = useMutation({
    mutationFn: async ({ id, payload }: { id: string; payload: Omit<Technician, 'id'> }) => {
      const response = await fetch(`/api/v1/hr/technicians/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (!response.ok) throw new Error(`HTTP Error: ${String(response.status)}`);
      return response.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['technicians'] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: string) => {
      const response = await fetch(`/api/v1/hr/technicians/${id}`, {
        method: 'DELETE',
      });
      if (!response.ok) throw new Error(`HTTP Error: ${String(response.status)}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['technicians'] });
    },
  });

  return {
    technicians,
    isLoading,
    error: error ? error.message : null,
    addTechnician: async (payload: Omit<Technician, 'id'>) => {
      await addMutation.mutateAsync(payload);
    },
    updateTechnician: async (id: string, payload: Omit<Technician, 'id'>) => {
      await updateMutation.mutateAsync({ id, payload });
    },
    deleteTechnician: async (id: string) => {
      await deleteMutation.mutateAsync(id);
    },
  };
}
