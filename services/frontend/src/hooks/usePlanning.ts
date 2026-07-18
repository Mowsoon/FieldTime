import { useQuery, keepPreviousData } from '@tanstack/react-query';

export type PlanningPeriod = 'AM' | 'PM' | 'DAY' | 'HNO';

export interface PlanningSlot {
  date: string;
  period: PlanningPeriod;
  type: string;
}

interface UsePlanningParams {
  email: string;
  start: string;
  end: string;
}

export function usePlanning({ email, start, end }: UsePlanningParams) {
  const {
    data: slots = [],
    isFetching,
    error,
  } = useQuery<PlanningSlot[], Error>({
    queryKey: ['planning', email, start, end],
    queryFn: async () => {
      const response = await fetch(
        `/api/v1/hr/planning?email=${encodeURIComponent(email)}&start=${start}&end=${end}`
      );
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      return response.json();
    },
    enabled: Boolean(email && start && end),
    placeholderData: keepPreviousData,
    staleTime: 1000 * 60 * 2,
  });

  return {
    slots,
    loading: isFetching,
    error: error ? error.message : null,
  };
}
