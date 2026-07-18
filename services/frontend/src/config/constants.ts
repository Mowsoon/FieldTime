export const EMAIL_REGEX = /^[a-zA-Z0-9._%+-]+@example\.com$/;

export const DAY_NAMES = ['Dimanche', 'Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi'];
export const DAY_NAMES_SHORT = ['Dim', 'Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam'];

export const API_ROUTES = {
  DATABASE_PURGE: '/api/v1/shared/database-purge',
  TECH_AUTH: (email: string) => `/api/v1/tech/auth?email=${encodeURIComponent(email)}`,
  FIELD_STATE: (email: string, date: string) =>
    `/api/v1/tech/field/state?email=${email}&date=${date}`,
  FIELD_TIME_ENTRY: '/api/v1/tech/field/time-entry',
  FIELD_TIME_ADJUSTMENT: '/api/v1/tech/field/time-adjustment',
  TIMESHEET_EXPORT: (email: string, startDate: string, endDate: string) =>
    `/api/v1/hr/timesheet/export?email=${encodeURIComponent(email)}&start_date=${startDate}&end_date=${endDate}`,
} as const;
