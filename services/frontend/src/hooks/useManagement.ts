import { useState, FormEvent } from 'react';
import { Technician, StatusMessage } from '../types';
import { EMAIL_REGEX, API_ROUTES } from '../config/constants';
import TechnicianValidator from '../core/domain/technician';

function todayYmd(): string {
  return new Date().toISOString().slice(0, 10);
}

function sevenDaysAgoYmd(): string {
  const d = new Date();
  d.setDate(d.getDate() - 7);
  return d.toISOString().slice(0, 10);
}

interface UseManagementProps {
  onAdd: (data: Omit<Technician, 'id'>) => Promise<void>;
  onUpdate: (id: string, data: Omit<Technician, 'id'>) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
}

export default function useManagement({ onAdd, onUpdate, onDelete }: UseManagementProps) {
  const [name, setName] = useState<string>('');
  const [email, setEmail] = useState<string>('');
  const [baseLat, setBaseLat] = useState<string>('');
  const [baseLong, setBaseLong] = useState<string>('');
  const [editingTechId, setEditingTechId] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<StatusMessage | null>(null);

  const [isPurgeConfirmVisible, setIsPurgeConfirmVisible] = useState<boolean>(false);
  const [isPurgeProcessing, setIsPurgeProcessing] = useState<boolean>(false);
  const [purgeAllTechs, setPurgeAllTechs] = useState<boolean>(true);
  const [purgeTechIds, setPurgeTechIds] = useState<string[]>([]);
  const [purgeStartDate, setPurgeStartDate] = useState<string>(sevenDaysAgoYmd());
  const [purgeEndDate, setPurgeEndDate] = useState<string>(todayYmd());
  const [purgeError, setPurgeError] = useState<string | null>(null);

  const resetForm = () => {
    setEditingTechId(null);
    setName('');
    setEmail('');
    setBaseLat('');
    setBaseLong('');
  };

  const handleEditClick = (tech: Technician) => {
    setStatusMessage(null);
    setEditingTechId(tech.id);
    setName(tech.name);
    setEmail(tech.email);
    setBaseLat(String(tech.base_latitude));
    setBaseLong(String(tech.base_longitude));
  };

  const handleFormSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setStatusMessage(null);

    const latitude = Number(baseLat);
    const longitude = Number(baseLong);

    if (!name.trim() || !email.trim()) {
      setStatusMessage({ type: 'error', text: 'Veuillez remplir correctement tous les champs.' });
      return;
    }
    if (!EMAIL_REGEX.test(email.trim())) {
      setStatusMessage({ type: 'error', text: "L'email doit appartenir au domaine @example.com." });
      return;
    }
    if (!TechnicianValidator.isValidCoordinate(latitude, longitude)) {
      setStatusMessage({ type: 'error', text: 'Coordonnées géographiques invalides.' });
      return;
    }

    const payload = {
      name: name.trim(),
      email: email.trim(),
      base_latitude: latitude,
      base_longitude: longitude,
    };

    try {
      if (editingTechId) {
        await onUpdate(editingTechId, payload);
        setStatusMessage({ type: 'success', text: 'Technicien modifié avec succès.' });
      } else {
        await onAdd(payload);
        setStatusMessage({ type: 'success', text: 'Technicien ajouté avec succès.' });
      }
      resetForm();
    } catch (err) {
      setStatusMessage({ type: 'error', text: "Impossible d'enregistrer l'opération." });
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await onDelete(id);
      if (editingTechId === id) resetForm();
    } catch (err) {
      setStatusMessage({ type: 'error', text: 'Échec de la suppression.' });
    }
  };

  const togglePurgeTech = (id: string) => {
    setPurgeError(null);
    setPurgeTechIds((prev) =>
      prev.includes(id) ? prev.filter((techId) => techId !== id) : [...prev, id]
    );
  };

  const togglePurgeAllTechs = () => {
    setPurgeError(null);
    setPurgeAllTechs((prev) => !prev);
  };

  const requestPurgeConfirmation = () => {
    setPurgeError(null);
    if (!purgeAllTechs && purgeTechIds.length === 0) {
      setPurgeError('Veuillez sélectionner au moins un technicien ou cocher "Tous".');
      return;
    }
    if (!purgeStartDate || !purgeEndDate) {
      setPurgeError('Veuillez renseigner les deux dates.');
      return;
    }
    if (purgeStartDate > purgeEndDate) {
      setPurgeError('La date de début doit être antérieure à la date de fin.');
      return;
    }
    setIsPurgeConfirmVisible(true);
  };

  const executeTimesheetPurge = async () => {
    setIsPurgeProcessing(true);
    try {
      const res = await fetch(API_ROUTES.DATABASE_PURGE, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          tech_ids: purgeAllTechs ? null : purgeTechIds,
          start_date: purgeStartDate,
          end_date: purgeEndDate,
        }),
      });
      if (!res.ok) throw new Error('Timesheet purge execution failed');
      const data = await res.json();
      setStatusMessage({
        type: 'success',
        text: `Purge effectuée : ${data.deleted_count ?? 0} entrée(s) timesheet supprimée(s).`,
      });
      setPurgeTechIds([]);
      setPurgeAllTechs(true);
    } catch (err) {
      setStatusMessage({ type: 'error', text: 'Échec de la purge des timesheets.' });
    } finally {
      setIsPurgeProcessing(false);
      setIsPurgeConfirmVisible(false);
    }
  };

  return {
    state: {
      name,
      email,
      baseLat,
      baseLong,
      editingTechId,
      statusMessage,
      isPurgeConfirmVisible,
      isPurgeProcessing,
      purgeAllTechs,
      purgeTechIds,
      purgeStartDate,
      purgeEndDate,
      purgeError,
    },
    actions: {
      setName,
      setEmail,
      setBaseLat,
      setBaseLong,
      setIsPurgeConfirmVisible,
      setPurgeStartDate,
      setPurgeEndDate,
    },
    handlers: {
      resetForm,
      handleEditClick,
      handleFormSubmit,
      handleDelete,
      togglePurgeTech,
      togglePurgeAllTechs,
      requestPurgeConfirmation,
      executeTimesheetPurge,
    },
  };
}
