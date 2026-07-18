import React from 'react';
import { TimesheetEntry } from '../../types';
import { extractTimeFromISO } from '../../utils/timesheetLogic';

const BASE_PERIOD_TYPES = new Set<string>(['ARRIVEE_BASE', 'ATTENTE_BASE', 'DEPART_BASE']);

interface ReadOnlyRowProps {
  entry: TimesheetEntry;
}

function getBorderColor(isValidated: boolean, isBasePeriod: boolean): string {
  if (isValidated) {
    return 'var(--green)';
  }
  if (isBasePeriod) {
    return 'var(--muted)';
  }
  return 'var(--blue)';
}

function getBadgeClass(isValidated: boolean, isBasePeriod: boolean): string {
  if (isValidated) {
    return 'bk';
  }
  if (isBasePeriod) {
    return 'bd';
  }
  return 'bn';
}

export default function ReadOnlyRow({ entry }: ReadOnlyRowProps) {
  const startStr = extractTimeFromISO(entry.start_time);
  const endStr = entry.end_time ? extractTimeFromISO(entry.end_time) : '...';
  const isValidated = entry.status === 'VALIDATED';
  const isBasePeriod = BASE_PERIOD_TYPES.has(entry.action_type);

  const borderColor = getBorderColor(isValidated, isBasePeriod);
  const labelColor = isBasePeriod ? 'var(--muted)' : 'var(--text)';
  const badgeClass = getBadgeClass(isValidated, isBasePeriod);

  return (
    <div className="tc-card" style={{ borderLeftColor: borderColor }}>
      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
        <div style={{ flex: 1 }}>
          <div className="tc-type" style={{ color: labelColor }}>
            {entry.action_type.replace(/_/g, ' ')}
          </div>
          <div className="csub" style={{ marginTop: '4px' }}>
            {startStr} - {endStr}
          </div>
          <div className={`badge ${badgeClass}`} style={{ marginTop: '4px' }}>
            {entry.status}
          </div>
        </div>
      </div>
    </div>
  );
}
