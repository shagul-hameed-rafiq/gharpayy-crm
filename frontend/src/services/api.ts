import axios from 'axios';

const API_BASE = 'http://127.0.0.1:5000/api';

const api = axios.create({
    baseURL: API_BASE,
});

export const getDashboardSummary = () => api.get('/dashboard/summary');
export const getLeads = (params?: { stage?: string; assigned?: number }) => api.get('/leads', { params });
export const createLead = (data: any) => api.post('/leads', data);
export const getLeadDetail = (id: number) => api.get(`/leads/${id}`);
export const updateLead = (id: number, data: any) => api.put(`/leads/${id}`, data);
export const updateStage = (id: number, data: { stage: string; actor?: string; note?: string }) =>
    api.put(`/leads/${id}/stage`, data);
export const assignLead = (id: number, agentId: number) => api.post(`/leads/${id}/assign`, { agent_id: agentId });
export const createVisit = (data: any) => api.post('/visits', data);
export const getVisits = (date?: string) => api.get('/visits', { params: { date } });
export const getAgents = () => api.get('/agents');

export default api;
