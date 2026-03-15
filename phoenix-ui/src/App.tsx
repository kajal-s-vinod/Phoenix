import { Header } from "./components/layout/Header"
import { Sidebar } from "./components/layout/Sidebar"
import { RightPanel } from "./components/layout/RightPanel"
import { MetricsPanel } from "./components/dashboard/MetricsPanel"
import { PredictiveAlerts } from "./components/dashboard/PredictiveAlerts"
import { AnomalyTable } from "./components/dashboard/AnomalyTable"
import { LogIntelligence } from "./components/dashboard/LogIntelligence"
import { TraceWaterfall } from "./components/dashboard/TraceWaterfall"
import { DependencyGraph } from "./components/dashboard/DependencyGraph"
import { ChaosPanel } from "./components/dashboard/ChaosPanel"
import { LlmStatus } from "./components/dashboard/LlmStatus"
import { WarRoom } from "./components/dashboard/WarRoom"
import { ErrorBoundary } from "./components/ui/ErrorBoundary"
import { useSystemMonitor } from "./api/phoenix-api"

function DashboardContent() {
  const { data: monitorData } = useSystemMonitor()
  const isAnomaly = monitorData?.anomaly_detected || false
  
  return (
    <div className="min-h-screen bg-background text-foreground font-sans flex flex-col relative">
      <Header isAnomaly={isAnomaly} />
      
      {/* War Room banner sits below header, above content */}
      <ErrorBoundary name="War Room">
        <WarRoom />
      </ErrorBoundary>
      
      <div className="flex flex-1 relative">
        <Sidebar />
        
        <main className="flex-1 p-6 overflow-y-auto">
          <div className="max-w-[1600px] mx-auto space-y-6">
            <ErrorBoundary name="Predictive Alerts">
              <PredictiveAlerts />
            </ErrorBoundary>
            <ErrorBoundary name="Metrics Panel">
              <MetricsPanel />
            </ErrorBoundary>
            <ErrorBoundary name="Anomaly Table">
              <AnomalyTable />
            </ErrorBoundary>
            
            <ErrorBoundary name="LLM Status">
              <LlmStatus />
            </ErrorBoundary>
            <ErrorBoundary name="Dependency Graph">
              <DependencyGraph />
            </ErrorBoundary>
            
            <ErrorBoundary name="Log Intelligence">
              <LogIntelligence />
            </ErrorBoundary>
            <ErrorBoundary name="Trace Waterfall">
              <TraceWaterfall />
            </ErrorBoundary>
            
            <ErrorBoundary name="Chaos Panel">
              <ChaosPanel />
            </ErrorBoundary>
          </div>
        </main>
        
        <ErrorBoundary name="Right Panel">
          <RightPanel />
        </ErrorBoundary>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <ErrorBoundary name="Phoenix Dashboard">
      <DashboardContent />
    </ErrorBoundary>
  )
}
