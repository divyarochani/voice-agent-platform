import axios from 'axios';
import { API_BASE } from '@/utils/constants';

const api = axios.create({ baseURL: API_BASE, headers: { 'Content-Type': 'application/json' } });

api.interceptors.request.use(cfg => {
  const token = localStorage.getItem('va_token');
  if (token) cfg.headers.Authorization = `Bearer ${token}`;
  return cfg;
});

api.interceptors.response.use(
  res => res,
  err => {
    // Only redirect on 401 if we're NOT on the login page
    if (err.response?.status === 401 && !window.location.pathname.includes('/login')) {
      localStorage.removeItem('va_token');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

export default api;
