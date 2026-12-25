import { create } from 'zustand';
import type { Query, QueryResponse } from '@/types';

interface QueryState {
  currentResponse: QueryResponse | null;
  recentQueries: Query[];
  isLoading: boolean;
  error: string | null;
  setResponse: (resp: QueryResponse) => void;
  setLoading: (v: boolean) => void;
  setError: (e: string | null) => void;
  addQuery: (q: Query) => void;
  clear: () => void;
}

export const useQueryStore = create<QueryState>((set) => ({
  currentResponse: null,
  recentQueries: [],
  isLoading: false,
  error: null,

  setResponse: (resp) => set({ currentResponse: resp }),
  setLoading: (v) => set({ isLoading: v }),
  setError: (e) => set({ error: e }),
  addQuery: (q) =>
    set((s) => ({
      recentQueries: [q, ...s.recentQueries].slice(0, 50),
    })),
  clear: () => set({ currentResponse: null, error: null, recentQueries: [] }),
}));
