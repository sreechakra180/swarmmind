import { useCallback } from 'react';
import { api } from '@/services/api';
import { useQueryStore } from '@/stores/queryStore';
import type { QueryRequest } from '@/types';

export function useQuery() {
  const {
    recentQueries,
    isLoading,
    setResponse,
    setLoading,
    setError,
    addQuery,
  } = useQueryStore();

  const submitQuery = useCallback(
    async (request: QueryRequest) => {
      setLoading(true);
      setError(null);
      try {
        const response = await api.submitQuery(request);
        setResponse(response);
        addQuery({
          query: response.query,
          mode: response.mode as import('@/types').QueryMode,
          timestamp: new Date().toISOString(),
          score: { overall: response.score.overall },
        });
        return response;
      } catch (err) {
        const msg = err instanceof Error ? err.message : 'Unknown error';
        setError(msg);
        throw err;
      } finally {
        setLoading(false);
      }
    },
    [setResponse, setLoading, setError, addQuery],
  );

  return { recentQueries, isLoading, submitQuery };
}
