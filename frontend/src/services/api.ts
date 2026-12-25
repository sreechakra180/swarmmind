import type {
  QueryRequest,
  QueryResponse,
  Simulation,
  ScoreResult,
  ModelComparisonResult,
} from '@/types';

const BASE = '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json();
}

export const api = {
  submitQuery: (req: QueryRequest): Promise<QueryResponse> =>
    request<QueryResponse>('/query', {
      method: 'POST',
      body: JSON.stringify(req),
    }),

  getSimulation: (id: string): Promise<Simulation> =>
    request<Simulation>(`/simulate/${id}`),

  startSimulation: (
    topic: string,
    numAgents: number,
  ): Promise<{ simulation_id: string }> =>
    request<{ simulation_id: string }>('/simulate', {
      method: 'POST',
      body: JSON.stringify({ topic, num_agents: numAgents }),
    }),

  evaluateResponse: (
    query: string,
    response: string,
  ): Promise<ScoreResult> =>
    request<ScoreResult>('/evaluate', {
      method: 'POST',
      body: JSON.stringify({ query, response }),
    }),

  getAnalyticsMetrics: (): Promise<any> =>
    request<any>('/analytics'),

  getModelComparison: (): Promise<ModelComparisonResult[]> =>
    request<ModelComparisonResult[]>('/models/comparison'),
};
