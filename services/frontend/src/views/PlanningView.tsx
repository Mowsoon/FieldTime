import React, { useState } from 'react';
import { Technician } from '../hooks/useTechnicians';
import { usePlanning } from '../hooks/usePlanning';
import { getWeekDays, getWeekNumber, formatFrenchDate, getTodayFormatted } from '../utils/date';
import { DAY_NAMES_SHORT } from '../config/constants';
import PlanningDayCard from '../components/PlanningView/PlanningDayCard';

interface PlanningViewProps {
  technicians: Technician[];
  isActive: boolean;
  /** Email du tech connecté : si non vide, la vue est verrouillée sur ce tech (pas de sélecteur) */
  lockedTechEmail: string;
}

export default function PlanningView({
  technicians,
  isActive,
  lockedTechEmail,
}: PlanningViewProps) {
  const [weekOffset, setWeekOffset] = useState<number>(0);
  const [selectedTech, setSelectedTech] = useState<string>('all');

  const days = getWeekDays(weekOffset);
  const weekNumber = getWeekNumber(days[0]);
  const startStr = formatFrenchDate(days[0]);
  const endStr = formatFrenchDate(days[6]);
  const todayYMD = getTodayFormatted();

  const selectedTechData = technicians.find((t) => t.id === selectedTech);
  const email = lockedTechEmail || selectedTechData?.email || '';
  const startYMD = `${days[0].getFullYear()}-${String(days[0].getMonth() + 1).padStart(2, '0')}-${String(days[0].getDate()).padStart(2, '0')}`;
  const endYMD = `${days[6].getFullYear()}-${String(days[6].getMonth() + 1).padStart(2, '0')}-${String(days[6].getDate()).padStart(2, '0')}`;

  const { slots = [], loading } = usePlanning({
    email,
    start: startYMD,
    end: endYMD,
  });

  return (
    <div className={`view ${isActive ? 'on' : ''}`}>
      <div className="wnav">
        <div>
          <div className="lbl" style={{ marginBottom: '4px' }}>
            Semaine
          </div>
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
            <button
              type="button"
              className="btn bts sm"
              onClick={() => setWeekOffset((prev) => prev - 1)}
            >
              &#9664;
            </button>
            <span style={{ fontFamily: 'var(--fd)', fontSize: '14px', fontWeight: 700 }}>
              S{String(weekNumber)} — {startStr} {'>'} {endStr}
            </span>
            <button
              type="button"
              className="btn bts sm"
              onClick={() => setWeekOffset((prev) => prev + 1)}
            >
              &#9654;
            </button>
          </div>
        </div>
      </div>

      {!lockedTechEmail && (
        <div className="sw">
          <select value={selectedTech} onChange={(e) => setSelectedTech(e.target.value)}>
            <option value="all">-- Tous --</option>
            {technicians.map((tech) => (
              <option key={tech.id} value={tech.id}>
                {tech.name}
              </option>
            ))}
          </select>
        </div>
      )}

      <div>
        {loading && email !== '' && (
          <div style={{ fontSize: '12px', color: 'var(--muted)', marginBottom: '10px' }}>
            Synchronisation en cours...
          </div>
        )}

        {days.map((dateObj) => {
          const month = String(dateObj.getMonth() + 1).padStart(2, '0');
          const dayNum = String(dateObj.getDate()).padStart(2, '0');
          const dateString = `${String(dateObj.getFullYear())}-${month}-${dayNum}`;
          const dayLeaves = slots.filter((l) => l.date.startsWith(dateString));

          return (
            <PlanningDayCard
              key={dateString}
              dateObj={dateObj}
              dateString={dateString}
              todayYMD={todayYMD}
              dayNames={DAY_NAMES_SHORT}
              dayLeaves={dayLeaves}
            />
          );
        })}
      </div>
    </div>
  );
}
