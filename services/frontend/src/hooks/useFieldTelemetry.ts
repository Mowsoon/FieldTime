import { useState, useMemo, useCallback } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { API_ROUTES } from '../config/constants';
import { RawTelemetryEvent, ManualIntervention } from '../types';
import { aggregateTelemetry } from '../core/domain/telemetry';

interface TimeAdjustmentPayload {
  email: string;
  is_incremental: boolean;
  date: string;
  home_departure_hour: string | null;
  home_arrival_hour: string | null;
  interventions: {
    project_id: string;
    arrival_hour: string;
    departure_hour: string;
  }[];
}

export default function useFieldTelemetry(email: string | undefined, date: string) {
  const queryClient = useQueryClient();
  const [refreshTrigger, setRefreshTrigger] = useState<number>(0);
  const [apiError, setApiError] = useState<string | null>(null);

  const { data: telemetryEvents = [], isLoading: isLoadingTelemetry } = useQuery<
    RawTelemetryEvent[]
  >({
    queryKey: ['fieldState', email, date, refreshTrigger],
    queryFn: async () => {
      if (!email) return [];
      const res = await fetch(API_ROUTES.FIELD_STATE(email, date));
      const data = await res.json();
      if (data.status === 'success') {
        return data.events || [];
      }
      throw new Error('Failed to fetch telemetry');
    },
    enabled: Boolean(email && date),
  });

  const aggregatedTelemetry = useMemo(() => aggregateTelemetry(telemetryEvents), [telemetryEvents]);

  const timeEntryMutation = useMutation({
    mutationFn: async (payload: { event_type: string; project_id: string | null }) => {
      if (!email) throw new Error('Email is required');
      const response = await fetch(API_ROUTES.FIELD_TIME_ENTRY, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, date, ...payload }),
      });
      const data = await response.json();
      if (!response.ok) {
        if (response.status === 403) {
          throw new Error('Cette journée a été validée par les RH et ne peut plus être modifiée.');
        }
        throw new Error(`Action refusée : ${data.message}`);
      }
      return data;
    },
    onSuccess: () => {
      setApiError(null);
      setRefreshTrigger((prev) => prev + 1);
    },
    onError: (err: Error) => {
      setApiError(err.message || 'Erreur réseau lors de la transmission du pointage.');
    },
  });

  const sendPointageToBus = useCallback(
    (eventType: string, projectId: string | null) => {
      timeEntryMutation.mutate({ event_type: eventType, project_id: projectId });
    },
    [timeEntryMutation]
  );

  const timeAdjustmentMutation = useMutation({
    mutationFn: async (payload: TimeAdjustmentPayload) => {
      const response = await fetch(API_ROUTES.FIELD_TIME_ADJUSTMENT, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (!response.ok) {
        if (response.status === 403) {
          throw new Error('Cette journée a été validée par les RH et ne peut plus être modifiée.');
        }
        throw new Error(data.message || 'Erreur de validation');
      }
      return data;
    },
    onSuccess: () => {
      setRefreshTrigger((prev) => prev + 1);
      queryClient.invalidateQueries({ queryKey: ['planning'] });
    },
  });

  const handleManualAdjustment = useCallback(
    async (
      formDate: string,
      homeDepartureHour: string,
      homeArrivalHour: string,
      manualInterventions: ManualIntervention[]
    ) => {
      if (!email) throw new Error('Technician email is required');

      const targetDate = new Date(formDate);
      const limitDate = new Date();
      limitDate.setDate(limitDate.getDate() - 7);

      if (targetDate < limitDate) {
        throw new Error(
          "Le formulaire est refusé car la date renseignée date d'il y a plus de 7 jours."
        );
      }

      const targetTelemetry = telemetryEvents.length === 0;

      const buildIso = (ymd: string, timeStr: string) => {
        const [year, month, day] = ymd.split('-').map(Number);
        const [hours, minutes] = timeStr.split(':').map(Number);
        return new Date(year, month - 1, day, hours, minutes).toISOString();
      };

      const payload: TimeAdjustmentPayload = {
        email,
        is_incremental: !targetTelemetry,
        date: formDate,
        home_departure_hour:
          targetTelemetry && homeDepartureHour ? buildIso(formDate, homeDepartureHour) : null,
        home_arrival_hour:
          targetTelemetry && homeArrivalHour ? buildIso(formDate, homeArrivalHour) : null,
        interventions: manualInterventions.map((mi) => ({
          project_id: mi.projectId,
          arrival_hour: buildIso(formDate, mi.arrivalHour),
          departure_hour: buildIso(formDate, mi.departureHour),
        })),
      };

      await timeAdjustmentMutation.mutateAsync(payload);
    },
    [email, telemetryEvents.length, timeAdjustmentMutation]
  );

  return {
    telemetryEvents,
    aggregatedTelemetry,
    isLoadingTelemetry,
    apiError,
    setApiError,
    sendPointageToBus,
    handleManualAdjustment,
    isSubmittingAdjustment: timeAdjustmentMutation.isPending,
  };
}
