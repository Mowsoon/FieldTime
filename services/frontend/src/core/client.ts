import createClient from 'openapi-fetch';
import type { paths } from './schema';

const BASE_URL = import.meta.env.VITE_API_URL ?? '';

const apiClient = createClient<paths>({
  baseUrl: BASE_URL,
});

apiClient.use({
  onRequest: async ({ request }) => request,
});

export default apiClient;
