import React from 'react';
import { PlanningSlot } from '../../hooks/usePlanning';
import getUniqueTypesForPeriod from '../../utils/planningLogic';

function PeriodBlock({ title, types, color }: { title: string; types: string[]; color: string }) {
  return (
    <div
      style={{
        background: 'var(--surface2)',
        borderLeft: `3px solid ${color}`,
        borderRadius: '4px',
        padding: '8px 10px',
      }}
    >
      <div
        style={{ fontSize: '11px', color: 'var(--muted)', fontWeight: 700, marginBottom: '4px' }}
      >
        {title}
      </div>
      {types.map((type) => (
        <div key={type} style={{ color: 'var(--text)', fontSize: '13px', whiteSpace: 'pre-line' }}>
          {type}
        </div>
      ))}
    </div>
  );
}

interface PlanningDayCardProps {
  dateObj: Date;
  dateString: string;
  todayYMD: string;
  dayNames: string[];
  dayLeaves: PlanningSlot[];
}

export default function PlanningDayCard({
  dateObj,
  dateString,
  todayYMD,
  dayNames,
  dayLeaves,
}: PlanningDayCardProps) {
  const isToday = dateString === todayYMD;
  const hasLeaves = dayLeaves.length > 0;

  if (!hasLeaves) {
    return (
      <div className="dc" style={isToday ? { borderColor: 'var(--orange)' } : {}}>
        <div className="dch">
          <span style={isToday ? { color: 'var(--orange)' } : {}}>
            {dayNames[dateObj.getDay()]} {dateObj.getDate()}
          </span>
          <span style={{ fontSize: '12px', color: 'var(--muted)' }}>0 evt.</span>
        </div>
        <div style={{ padding: '10px 14px', fontSize: '13px', color: 'var(--muted)' }}>
          Aucune intervention
        </div>
      </div>
    );
  }

  const uniqueAmTypes = getUniqueTypesForPeriod(dayLeaves, ['AM', 'DAY']);
  const uniquePmTypes = getUniqueTypesForPeriod(dayLeaves, ['PM', 'DAY']);
  const uniqueHnoTypes = getUniqueTypesForPeriod(dayLeaves, ['HNO']);

  return (
    <div className="dc" style={isToday ? { borderColor: 'var(--orange)' } : {}}>
      <div className="dch">
        <span style={isToday ? { color: 'var(--orange)' } : {}}>
          {dayNames[dateObj.getDay()]} {dateObj.getDate()}
        </span>
        <span style={{ fontSize: '12px', color: 'var(--muted)' }}>{dayLeaves.length} evt.</span>
      </div>
      <div style={{ padding: '10px 14px', fontSize: '13px' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {uniqueAmTypes.length > 0 && (
            <PeriodBlock
              title="MATIN (08:00 - 12:00)"
              types={uniqueAmTypes}
              color="var(--orange)"
            />
          )}
          {uniquePmTypes.length > 0 && (
            <PeriodBlock
              title="APRÈS-MIDI (14:00 - 18:00)"
              types={uniquePmTypes}
              color="var(--orange)"
            />
          )}
          {uniqueHnoTypes.length > 0 && (
            <PeriodBlock
              title="NUIT / HNO (22:00 - 06:00)"
              types={uniqueHnoTypes}
              color="var(--red)"
            />
          )}
        </div>
      </div>
    </div>
  );
}
