import { create } from 'zustand';
import type {
  Simulation,
  SimulationAgent,
  AgentInteraction,
  ConsensusSnapshot,
} from '@/types';

interface SimulationState {
  currentSimulation: Simulation | null;
  isRunning: boolean;
  activeSimulations: number;
  setSimulation: (sim: Simulation) => void;
  setRunning: (running: boolean) => void;
  updateAgents: (agents: SimulationAgent[]) => void;
  addInteraction: (ix: AgentInteraction) => void;
  updateConsensus: (snap: ConsensusSnapshot) => void;
  clear: () => void;
}

export const useSimulationStore = create<SimulationState>((set) => ({
  currentSimulation: null,
  isRunning: false,
  activeSimulations: 0,

  setSimulation: (sim) => set({ currentSimulation: sim }),
  setRunning: (running) => set({ isRunning: running }),
  updateAgents: (agents) =>
    set((s) => ({
      currentSimulation: s.currentSimulation
        ? { ...s.currentSimulation, agents }
        : null,
    })),
  addInteraction: (ix) =>
    set((s) => ({
      currentSimulation: s.currentSimulation
        ? {
            ...s.currentSimulation,
            interactions: [...s.currentSimulation.interactions, ix],
          }
        : null,
    })),
  updateConsensus: (snap) =>
    set((s) => ({
      currentSimulation: s.currentSimulation
        ? {
            ...s.currentSimulation,
            consensus_snapshots: [
              ...s.currentSimulation.consensus_snapshots,
              snap,
            ],
          }
        : null,
    })),
  clear: () =>
    set({ currentSimulation: null, isRunning: false, activeSimulations: 0 }),
}));
