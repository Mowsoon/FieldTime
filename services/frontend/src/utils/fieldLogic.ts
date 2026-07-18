import { PlanningSlot } from '../hooks/usePlanning';
import { EventStyle } from '../types';
import { DAY_NAMES } from '../config/constants';

export const getEventStyle = (type: string): EventStyle => {
  const typeLower = type.toLowerCase();
  if (typeLower.includes('hno')) return { borderLeftColor: 'var(--red)', color: 'var(--red)' };
  if (typeLower.includes('ho') || typeLower.includes('siège'))
    return { borderLeftColor: 'var(--green)', color: 'var(--green)' };
  if (typeLower.includes('formation'))
    return { borderLeftColor: 'var(--orange)', color: 'var(--orange)' };
  if (typeLower.includes('réunion') || typeLower.includes('médicale'))
    return { borderLeftColor: 'var(--muted)', color: 'var(--muted)' };
  return { borderLeftColor: 'var(--blue)', color: 'var(--blue)' };
};

export const computeFieldLockState = (
  selectedDate: string,
  todayYMD: string,
  dayEvents: PlanningSlot[],
  departed: boolean,
  arrivedHome: boolean
) => {
  const isToday = selectedDate === todayYMD;

  const dObj = new Date();
  dObj.setDate(dObj.getDate() - 1);
  const yesterdayYMD = `${dObj.getFullYear()}-${String(dObj.getMonth() + 1).padStart(2, '0')}-${String(dObj.getDate()).padStart(2, '0')}`;

  const isYesterday = selectedDate === yesterdayYMD;
  const hasHno = dayEvents.some((l) => l.period === 'HNO');
  const currentHour = new Date().getHours();

  let isLocked = !isToday;
  if (!isToday && isYesterday && hasHno && currentHour < 12) {
    isLocked = false;
  }

  const isCanceled = isLocked && departed && !arrivedHome;
  const finalDeparted = isCanceled ? false : departed;

  return { isLocked, isCanceled, finalDeparted };
};

export const generateDateOptions = () =>
  Array.from({ length: 8 }).map((_, i) => {
    const d = new Date();
    d.setDate(d.getDate() - i);
    const yyyy = d.getFullYear();
    const mm = String(d.getMonth() + 1).padStart(2, '0');
    const dd = String(d.getDate()).padStart(2, '0');
    return {
      ymd: `${yyyy}-${mm}-${dd}`,
      label: i === 0 ? "Aujourd'hui" : `${DAY_NAMES[d.getDay()]} ${dd}/${mm}`,
    };
  });
