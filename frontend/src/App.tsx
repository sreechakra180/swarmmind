import { Routes, Route } from "react-router-dom";
import Layout from "@/components/Layout";
import Dashboard from "@/pages/Dashboard";
import SimulationView from "@/pages/SimulationView";
import AgentInteractionView from "@/pages/AgentInteractionView";
import ReportView from "@/pages/ReportView";
import AnalyticsDashboard from "@/pages/AnalyticsDashboard";

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/simulation" element={<SimulationView />} />
        <Route path="/agents" element={<AgentInteractionView />} />
        <Route path="/report" element={<ReportView />} />
        <Route path="/analytics" element={<AnalyticsDashboard />} />
      </Routes>
    </Layout>
  );
}
