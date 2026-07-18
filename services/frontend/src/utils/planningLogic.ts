import { PlanningSlot } from '../hooks/usePlanning';

export default function getUniqueTypesForPeriod(
  leaves: PlanningSlot[],
  allowedPeriods: string[]
): string[] {
  return Array.from(
    new Set(leaves.filter((l) => allowedPeriods.includes(l.period)).map((l) => l.type))
  );
}
