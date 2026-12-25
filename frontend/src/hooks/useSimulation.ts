import { useCallback } from 'react';
import { api } from '@/services/api';
import { useSimulationStore } from '@/stores/simulationStore';
import type { Simulation } from '@/types';

export function useSimulation() {
  const {
    currentSimulation,
    isRunning,
    setSimulation,
    setRunning,
  } = useSimulationStore();

  const startSimulation = useCallback(
    async (topic: string, numAgents: number = 5): Promise<Simulation | null> => {
      setRunning(true);
      try {
        const result = await api.startSimulation(topic, numAgents);
        
        return new Promise((resolve) => {
          const poll = async () => {
            try {
              const sim = await api.getSimulation(result.simulation_id);
              setSimulation(sim);
              
              if (sim.status === 'completed' || sim.status === 'error') {
                setRunning(false);
                resolve(sim);
              } else {
                // Keep polling for researching, debating, running states
                setTimeout(poll, 1000);
              }
            } catch (err) {
              console.error('Polling failed:', err);
              setRunning(false);
              resolve(null);
            }
          };
          poll();
        });
      } catch (err) {
        console.error('Simulation failed:', err);
        setRunning(false);
        return null;
      }
    },
    [setSimulation, setRunning],
  );

  return {
    startSimulation,
    simulation: currentSimulation,
    isRunning,
  };
}
