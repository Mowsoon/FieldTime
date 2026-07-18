import { useState, ChangeEvent } from 'react';
import { Technician } from '../types';
import { API_ROUTES } from '../config/constants';

function todayYmd(): string {
  return new Date().toISOString().slice(0, 10);
}

function sevenDaysAgoYmd(): string {
  const d = new Date();
  d.setDate(d.getDate() - 7);
  return d.toISOString().slice(0, 10);
}

interface UseTimesheetExportProps {
  technicians: Technician[];
}

export default function useTimesheetExport({ technicians }: UseTimesheetExportProps) {
  const [selectedEmail, setSelectedEmail] = useState<string>('');
  const [startDate, setStartDate] = useState<string>(sevenDaysAgoYmd());
  const [endDate, setEndDate] = useState<string>(todayYmd());
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const handleEmailChange = (e: ChangeEvent<HTMLSelectElement>) => {
    setSelectedEmail(e.target.value);
    setError(null);
  };

  const handleStartDateChange = (e: ChangeEvent<HTMLInputElement>) => {
    setStartDate(e.target.value);
    setError(null);
  };

  const handleEndDateChange = (e: ChangeEvent<HTMLInputElement>) => {
    setEndDate(e.target.value);
    setError(null);
  };

  const handleExport = async () => {
    if (!selectedEmail) {
      setError('Veuillez sélectionner un technicien.');
      return;
    }
    if (!startDate || !endDate) {
      setError('Veuillez renseigner les deux dates.');
      return;
    }
    if (startDate > endDate) {
      setError('La date de début doit être antérieure à la date de fin.');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const url = API_ROUTES.TIMESHEET_EXPORT(selectedEmail, startDate, endDate);
      const res = await fetch(url);

      if (res.status === 404) {
        setError('Technicien introuvable.');
        return;
      }
      if (!res.ok) {
        setError(`Erreur serveur (${res.status}).`);
        return;
      }

      const blob = await res.blob();
      const objectUrl = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = objectUrl;

      const tech = technicians.find((t) => t.email === selectedEmail);
      const safeName = tech ? tech.name.replace(/\s+/g, '_') : 'technicien';
      anchor.download = `timesheet_${safeName}_${startDate}_${endDate}.xlsx`;

      document.body.appendChild(anchor);
      anchor.click();
      document.body.removeChild(anchor);
      URL.revokeObjectURL(objectUrl);
    } catch {
      setError('Impossible de contacter le serveur.');
    } finally {
      setIsLoading(false);
    }
  };

  return {
    state: { selectedEmail, startDate, endDate, isLoading, error },
    handlers: { handleEmailChange, handleStartDateChange, handleEndDateChange, handleExport },
  };
}
