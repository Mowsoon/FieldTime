import { useState } from 'react';
import { ManualIntervention } from '../types';
import { getTodayFormatted } from '../utils/date';

export default function useFieldForm() {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [formDate, setFormDate] = useState(getTodayFormatted());
  const [homeDepartureHour, setHomeDepartureHour] = useState('07:30');
  const [homeArrivalHour, setHomeArrivalHour] = useState('18:30');
  const [manualInterventions, setManualInterventions] = useState<ManualIntervention[]>([
    { id: crypto.randomUUID(), projectId: '', arrivalHour: '08:00', departureHour: '12:00' },
  ]);

  const openModal = () => {
    setFormError(null);
    setIsModalOpen(true);
  };

  const closeModal = () => setIsModalOpen(false);

  const addInterventionBlock = () => {
    setManualInterventions((prev) => [
      ...prev,
      { id: crypto.randomUUID(), projectId: '', arrivalHour: '13:00', departureHour: '17:00' },
    ]);
  };

  const updateIntervention = (index: number, field: keyof ManualIntervention, value: string) => {
    setManualInterventions((prev) => {
      const copy = [...prev];
      copy[index] = { ...copy[index], [field]: value };
      return copy;
    });
  };

  return {
    state: {
      isModalOpen,
      formError,
      formDate,
      homeDepartureHour,
      homeArrivalHour,
      manualInterventions,
    },
    actions: {
      setFormError,
      setFormDate,
      setHomeDepartureHour,
      setHomeArrivalHour,
      openModal,
      closeModal,
      addInterventionBlock,
      updateIntervention,
    },
  };
}
