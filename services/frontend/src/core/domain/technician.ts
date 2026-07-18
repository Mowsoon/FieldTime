import { EMAIL_REGEX } from '../../config/constants';

export default class TechnicianValidator {
  static isValidEmail(email: string): boolean {
    return EMAIL_REGEX.test(email.trim());
  }

  static isValidCoordinate(lat: number, lng: number): boolean {
    if (Number.isNaN(lat) || Number.isNaN(lng)) return false;
    if (lat < -90.0 || lat > 90.0) return false;
    if (lng < -180.0 || lng > 180.0) return false;
    return true;
  }
}
