import { TimesheetEntry } from '../../types';

export interface InterventionDraft {
  id: string;
  connectorId: string;
  projectId: string;
  start_time: string;
  end_time: string;
}

export interface TimelineComputation {
  entries: TimesheetEntry[];
  touchedIds: string[];
  error: string | null;
}

export interface RemovalComputation extends TimelineComputation {
  isFullDeletion: boolean;
}

const BASE_PERIOD_TYPES = new Set<string>(['ARRIVEE_BASE', 'ATTENTE_BASE', 'DEPART_BASE']);

const byStartTime = (a: TimesheetEntry, b: TimesheetEntry) =>
  a.start_time < b.start_time ? -1 : 1;

const overlaps = (startA: string, endA: string, startB: string, endB: string): boolean =>
  startA < endB && startB < endA;

const buildTrajetInter = (
  id: string,
  techId: string,
  start_time: string,
  end_time: string
): TimesheetEntry => ({
  id,
  tech_id: techId,
  raw_event_id: null,
  action_type: 'TRAJET_INTER',
  start_time,
  end_time,
  status: 'MODIFIED',
  payload: null,
});

export function computeTimelineWithIntervention(
  baseEntries: TimesheetEntry[],
  draft: InterventionDraft,
  techId: string
): TimelineComputation {
  const unchanged: TimelineComputation = { entries: baseEntries, touchedIds: [], error: null };

  if (draft.start_time >= draft.end_time) {
    return { ...unchanged, error: "L'heure de fin doit être postérieure à l'heure de début." };
  }

  const sorted = [...baseEntries].sort(byStartTime);
  const interventions = sorted.filter((e) => e.action_type === 'INTERVENTION');

  const overlapping = interventions.find((iv) =>
    overlaps(draft.start_time, draft.end_time, iv.start_time, iv.end_time ?? iv.start_time)
  );
  if (overlapping) {
    return {
      ...unchanged,
      error: `Chevauchement détecté avec une intervention existante (${overlapping.start_time} - ${overlapping.end_time}).`,
    };
  }

  const trajetAller = sorted.find((e) => e.action_type === 'TRAJET_ALLER');
  const trajetRetour = sorted.find((e) => e.action_type === 'TRAJET_RETOUR');

  if (trajetAller && draft.start_time < trajetAller.start_time) {
    return {
      ...unchanged,
      error: "L'intervention ne peut pas démarrer avant le début de journée.",
    };
  }
  if (trajetRetour?.end_time && draft.end_time > trajetRetour.end_time) {
    return {
      ...unchanged,
      error: "L'intervention ne peut pas se terminer après la fin de journée.",
    };
  }

  const next = interventions.find((iv) => iv.start_time > draft.start_time) ?? null;
  const prev = [...interventions].reverse().find((iv) => iv.start_time < draft.start_time) ?? null;

  const newIntervention: TimesheetEntry = {
    id: draft.id,
    tech_id: techId,
    raw_event_id: null,
    action_type: 'INTERVENTION',
    start_time: draft.start_time,
    end_time: draft.end_time,
    status: 'MODIFIED',
    payload: { project_id: draft.projectId },
  };

  const replacements = new Map<string, TimesheetEntry>();
  const additions: TimesheetEntry[] = [newIntervention];
  const touchedIds = [newIntervention.id];

  if (trajetAller && !prev) {
    replacements.set(trajetAller.id, {
      ...trajetAller,
      end_time: draft.start_time,
      status: 'MODIFIED',
    });
    touchedIds.push(trajetAller.id);
  }
  if (trajetRetour && !next) {
    replacements.set(trajetRetour.id, {
      ...trajetRetour,
      start_time: draft.end_time,
      status: 'MODIFIED',
    });
    touchedIds.push(trajetRetour.id);
  }

  // The trajet that used to bridge prev->next is reused for prev->new (only its end
  // shrinks); the new->next leg never existed before, so it is always a fresh entity.
  if (prev && next) {
    const bridge = sorted.find(
      (e) =>
        e.action_type === 'TRAJET_INTER' &&
        e.start_time === prev.end_time &&
        e.end_time === next.start_time
    );
    if (bridge) {
      replacements.set(bridge.id, { ...bridge, end_time: draft.start_time, status: 'MODIFIED' });
      touchedIds.push(bridge.id);
    }
    const connector = buildTrajetInter(draft.connectorId, techId, draft.end_time, next.start_time);
    additions.push(connector);
    touchedIds.push(connector.id);
  } else if (prev && !next) {
    const connector = buildTrajetInter(
      draft.connectorId,
      techId,
      prev.end_time ?? prev.start_time,
      draft.start_time
    );
    additions.push(connector);
    touchedIds.push(connector.id);
  } else if (!prev && next) {
    const connector = buildTrajetInter(draft.connectorId, techId, draft.end_time, next.start_time);
    additions.push(connector);
    touchedIds.push(connector.id);
  }

  const replacedBasePeriodIds = new Set(
    sorted
      .filter((e) => BASE_PERIOD_TYPES.has(e.action_type))
      .filter((e) =>
        overlaps(draft.start_time, draft.end_time, e.start_time, e.end_time ?? e.start_time)
      )
      .map((e) => e.id)
  );

  const entries = sorted
    .filter((e) => !replacedBasePeriodIds.has(e.id))
    .map((e) => replacements.get(e.id) ?? e)
    .concat(additions)
    .sort(byStartTime);

  return { entries, touchedIds, error: null };
}

export function computeTimelineWithoutIntervention(
  entries: TimesheetEntry[],
  interventionId: string
): RemovalComputation {
  const sorted = [...entries].sort(byStartTime);
  const interventions = sorted.filter((e) => e.action_type === 'INTERVENTION');
  const target = interventions.find((e) => e.id === interventionId);

  if (!target) {
    return {
      entries: sorted,
      touchedIds: [],
      error: 'Intervention introuvable.',
      isFullDeletion: false,
    };
  }

  if (interventions.length === 1) {
    return { entries: [], touchedIds: [], error: null, isFullDeletion: true };
  }

  const targetIndex = interventions.findIndex((e) => e.id === interventionId);
  const prev = targetIndex > 0 ? interventions[targetIndex - 1] : null;
  const next = targetIndex < interventions.length - 1 ? interventions[targetIndex + 1] : null;

  const removedIds = new Set<string>([interventionId]);
  const replacements = new Map<string, TimesheetEntry>();
  const touchedIds: string[] = [];

  const trajetAller = sorted.find((e) => e.action_type === 'TRAJET_ALLER');
  const trajetRetour = sorted.find((e) => e.action_type === 'TRAJET_RETOUR');

  if (!prev && next) {
    const connector = sorted.find(
      (e) =>
        e.action_type === 'TRAJET_INTER' &&
        e.start_time === target.end_time &&
        e.end_time === next.start_time
    );
    if (connector) removedIds.add(connector.id);
    if (trajetAller) {
      replacements.set(trajetAller.id, {
        ...trajetAller,
        end_time: next.start_time,
        status: 'MODIFIED',
      });
      touchedIds.push(trajetAller.id);
    }
  } else if (prev && !next) {
    const connector = sorted.find(
      (e) =>
        e.action_type === 'TRAJET_INTER' &&
        e.start_time === (prev.end_time ?? prev.start_time) &&
        e.end_time === target.start_time
    );
    if (connector) removedIds.add(connector.id);
    if (trajetRetour) {
      replacements.set(trajetRetour.id, {
        ...trajetRetour,
        start_time: prev.end_time ?? prev.start_time,
        status: 'MODIFIED',
      });
      touchedIds.push(trajetRetour.id);
    }
  } else if (prev && next) {
    const connBefore = sorted.find(
      (e) =>
        e.action_type === 'TRAJET_INTER' &&
        e.start_time === (prev.end_time ?? prev.start_time) &&
        e.end_time === target.start_time
    );
    const connAfter = sorted.find(
      (e) =>
        e.action_type === 'TRAJET_INTER' &&
        e.start_time === target.end_time &&
        e.end_time === next.start_time
    );
    if (connAfter) removedIds.add(connAfter.id);
    if (connBefore) {
      replacements.set(connBefore.id, {
        ...connBefore,
        end_time: next.start_time,
        status: 'MODIFIED',
      });
      touchedIds.push(connBefore.id);
    }
  }

  const result = sorted
    .filter((e) => !removedIds.has(e.id))
    .map((e) => replacements.get(e.id) ?? e);

  return { entries: result, touchedIds, error: null, isFullDeletion: false };
}
