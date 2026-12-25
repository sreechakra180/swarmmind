// ── Query ─────────────────────────────────────────────────────────────────

export type QueryMode = 'rag' | 'swarm' | 'hybrid' | 'direct' | 'auto';

export interface Query {
  query: string;
  mode: QueryMode;
  timestamp?: string;
  score?: { overall: number };
}

export interface QueryRequest {
  query: string;
  mode?: QueryMode;
  max_agents?: number;
}

export interface QueryResponse {
  query: string;
  response: string;
  mode: string;
  score: ScoreResult;
  sources: Source[];
  metadata?: Record<string, unknown>;
}

export interface ScoreResult {
  overall: number;
  confidence: number;
  metrics: ScoreMetrics;
  training_decision: string;
}

export interface ScoreMetrics {
  accuracy: number;
  coherence: number;
  completeness: number;
  novelty: number;
  source_use: number;
}

// ── Sources ───────────────────────────────────────────────────────────────

export interface Source {
  title?: string;
  url?: string;
  text?: string;
  relevance_score?: number;
  source?: string;
}

// ── Agents & Simulation ──────────────────────────────────────────────────

export interface Personality {
  name?: string;
  openness: number;
  conscientiousness: number;
  extraversion: number;
  agreeableness: number;
  neuroticism: number;
  biases?: Record<string, number | string>;
}

export interface AgentMemory {
  content: string;
  strength?: number;
  timestamp?: string;
  type?: string;
}

export interface SimulationAgent {
  agent_id: string;
  personality?: Personality;
  expertise_domains?: string[];
  emotional_state: string;
  influence_score?: number;
  current_opinion?: string;
  bias?: Record<string, number>;
  memory?: AgentMemory[];
  emotion_history?: { valence?: number; arousal?: number }[];
}

export type Agent = SimulationAgent;

export interface AgentInteraction {
  source_agent_id: string;
  target_agent_id?: string;
  interaction_type: string;
  content: string;
  round?: number;
  timestamp?: string;
  sentiment?: number;
}

export type Interaction = AgentInteraction;

export interface ConsensusSnapshot {
  consensus_strength: number;
  agreement_ratio: number;
  opinion_diversity: number;
  active_debates: number;
  minority_opinions?: string[];
  round?: number;
  distribution?: Record<string, number>;
}

export interface Simulation {
  simulation_id: string;
  status: string;
  topic: string;
  agents: SimulationAgent[];
  interactions: AgentInteraction[];
  consensus_snapshots: ConsensusSnapshot[];
  knowledge_base?: {
    core_topic?: string;
    domains?: string[];
    key_facts?: string[];
    relevant_case_studies?: string[];
    statistical_evidence?: string[];
    conflicting_evidence?: string[];
    uncertainties?: string[];
    expert_opinions?: string[];
  };
  final_consensus?: {
    decision?: string;
    confidence?: number;
    top_reasons?: string[];
  };
  round?: number;
  maxRounds?: number;
}

export type SimulationResult = Simulation;

// ── Graph ────────────────────────────────────────────────────────────────

export interface GraphNode {
  id: string;
  name: string;
  val?: number;
  color?: string;
  agent?: SimulationAgent;
  expertise?: string;
  influence?: number;
  emotionalState?: string;
  x?: number;
  y?: number;
}

export interface GraphLink {
  source: string;
  target: string;
  value?: number;
  color?: string;
  strength?: number;
}

export interface GraphData {
  nodes: GraphNode[];
  links: GraphLink[];
}

// ── Model Comparison ─────────────────────────────────────────────────────

export interface ModelComparisonResult {
  model_name: string;
  overall_score: number;
  metrics: {
    accuracy: number;
    coherence: number;
    completeness: number;
    novelty: number;
    source_use: number;
  };
  latency_ms: number;
  is_promoted: boolean;
}

// ── Metrics ──────────────────────────────────────────────────────────────

export interface MetricPoint {
  label: string;
  value: number;
  secondary?: number;
}

export interface SystemMetrics {
  totalQueries: number;
  avgScore: number;
  activeSimulations: number;
  qualityTrend: MetricPoint[];
  trainingImprovement: MetricPoint[];
}

// ── WebSocket ────────────────────────────────────────────────────────────

export interface WSMessage {
  type: string;
  payload: unknown;
  timestamp?: string;
}

// ── Training ─────────────────────────────────────────────────────────────

export interface TrainingRun {
  id: string;
  status: string;
  samples: number;
  improvement?: number;
}

// ── Agent Messages ───────────────────────────────────────────────────────

export interface AgentMessage {
  agent_role: string;
  content: string;
  round?: number;
  sentiment?: number;
}
