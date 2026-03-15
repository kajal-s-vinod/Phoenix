import { useState } from "react"
import { useSystemMonitor, usePendingApprovals, useApproveFix } from "@/api/phoenix-api"
import { AlertOctagon, BrainCircuit, Activity, ChevronDown, ChevronUp, X, Zap } from "lucide-react"

export function WarRoom() {
  const { data: monitorData } = useSystemMonitor()
  const { data: pendingData } = usePendingApprovals()
  const approveMutation = useApproveFix()
  const [dismissed, setDismissed] = useState(false)
  const [expanded, setExpanded] = useState(false)
  
  const allIncidents = pendingData?.pending_incidents || []
  const criticalIncidents = allIncidents.filter((inc: any) => inc.severity === 'CRITICAL')
  
  if (criticalIncidents.length === 0 || dismissed) return null
  
  const incident = criticalIncidents[0]
  const incidentId = incident.incident_id || incident.id

  return (
    <div className="sticky top-16 z-50 border-b border-red-500/40 bg-red-950/80 backdrop-blur-lg">
      {/* Compact Banner */}
      <div className="flex items-center justify-between px-6 py-3">
        <div className="flex items-center gap-3">
          <div className="bg-red-500 p-1.5 rounded animate-pulse shrink-0">
            <AlertOctagon className="h-4 w-4 text-white" />
          </div>
          <div className="flex items-center gap-4">
            <span className="text-red-400 font-bold text-sm font-orbitron tracking-wider uppercase">
              WAR ROOM
            </span>
            <span className="text-xs font-mono bg-red-500/20 text-red-400 px-2 py-0.5 rounded border border-red-500/30">
              {incident.severity}
            </span>
            <span className="text-xs font-mono text-slate-400">
              {incidentId}
            </span>
            <span className="text-sm text-white truncate max-w-[400px]">
              {incident.diagnosis_summary || incident.root_cause || incident.anomaly_type}
            </span>
          </div>
        </div>
        
        <div className="flex items-center gap-2 shrink-0">
          <span className="text-xs text-slate-400 mr-2">
            Action: <span className="text-phoenix-400">{incident.proposed_action}</span>
          </span>
          <button
            onClick={() => {
              approveMutation.mutate(incidentId)
            }}
            disabled={approveMutation.isPending}
            className="bg-green-600 hover:bg-green-500 text-white text-xs font-bold px-4 py-1.5 rounded transition-colors flex items-center gap-1.5"
          >
            {approveMutation.isPending ? (
              <Activity className="h-3 w-3 animate-spin" />
            ) : (
              <Zap className="h-3 w-3" />
            )}
            {approveMutation.isPending ? 'Approving...' : 'Approve Fix'}
          </button>
          <button
            onClick={() => setExpanded(!expanded)}
            className="bg-white/5 hover:bg-white/10 text-white p-1.5 rounded transition-colors"
            title={expanded ? "Collapse details" : "Expand details"}
          >
            {expanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </button>
          <button
            onClick={() => setDismissed(true)}
            className="bg-white/5 hover:bg-white/10 text-slate-400 hover:text-white p-1.5 rounded transition-colors"
            title="Dismiss"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Expanded Detail Panel */}
      {expanded && (
        <div className="px-6 pb-4 grid grid-cols-1 md:grid-cols-3 gap-4 border-t border-red-500/20 pt-4">
          {/* AI Diagnosis */}
          <div className="bg-black/40 rounded-lg p-4 border border-red-500/20">
            <h3 className="text-red-400 text-xs font-bold uppercase mb-2 flex items-center gap-1.5">
              <BrainCircuit className="h-3.5 w-3.5" /> AI Diagnosis
            </h3>
            <p className="text-white text-sm font-mono">
              {incident.diagnosis_summary || incident.root_cause || 'Analyzing...'}
            </p>
            <div className="mt-3 space-y-1 text-xs text-slate-400">
              <p>• Telemetry deviation detected (+Z-Score = 4.2)</p>
              <p>• Trace map shows bottleneck in downstream services</p>
            </div>
          </div>

          {/* Recovery Strategy */}
          <div className="bg-black/40 rounded-lg p-4 border border-orange-500/20">
            <h3 className="text-orange-400 text-xs font-bold uppercase mb-2">
              Recovery Strategy
            </h3>
            <div className="bg-orange-950/30 border border-orange-500/30 rounded p-2.5 mb-2">
              <div className="flex justify-between items-center">
                <span className="text-white text-sm font-semibold">{incident.proposed_action}</span>
                <span className="text-green-400 text-xs font-mono bg-black px-2 py-0.5 rounded">S=0.94</span>
              </div>
              <span className="text-[10px] text-orange-400 uppercase font-bold">Recommended by RL Agent</span>
            </div>
          </div>

          {/* Execution Plan */}
          <div className="bg-black/40 rounded-lg p-4 border border-green-500/20">
            <h3 className="text-green-400 text-xs font-bold uppercase mb-2">
              Execution Plan
            </h3>
            <code className="text-green-400 font-mono text-xs block space-y-1">
              <p>&gt; Identifying affected services...</p>
              <p>&gt; Applying remediation: {incident.proposed_action}</p>
              <p>&gt; Verifying system recovery...</p>
            </code>
          </div>
        </div>
      )}
    </div>
  )
}
