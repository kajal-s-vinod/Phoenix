import { usePendingApprovals, useApproveFix } from "@/api/phoenix-api"
import { ShieldAlert, CheckCircle, Zap, Activity } from "lucide-react"

export function RightPanel() {
  const { data: pendingData } = usePendingApprovals()
  const approveMutation = useApproveFix()
  
  const incidents = pendingData?.pending_incidents || []
  const hasIncident = incidents.length > 0

  return (
    <aside className="w-[350px] border-l border-white/5 bg-[#121212]/50 backdrop-blur-sm h-[calc(100vh-4rem)] sticky top-16 px-4 py-6 overflow-y-auto">
      <div className="flex items-center gap-2 mb-6">
        <ShieldAlert className="h-5 w-5 text-slate-400" />
        <h2 className="text-sm font-semibold tracking-wide text-slate-300">INCIDENT CONTROL</h2>
      </div>

      {hasIncident ? (
        <div className="space-y-4">
          {incidents.map((incident: any) => {
            const incidentId = incident.incident_id || incident.id
            return (
            <div key={incidentId} className="rounded-lg border border-red-500/30 bg-red-950/20 p-4 relative overflow-hidden group">
              <div className="absolute top-0 left-0 w-1 h-full bg-red-500" />
              <div className="flex items-center gap-2 mb-2">
                <span className="px-2 py-0.5 rounded bg-red-500/20 text-red-500 text-[10px] font-mono font-bold border border-red-500/30">
                  {incident.severity}
                </span>
                <span className="text-xs text-slate-400 font-mono">{incidentId.split('-').slice(0, 2).join('-')}</span>
              </div>
              
              <h3 className="text-sm font-medium text-white mb-1">{incident.diagnosis_summary || incident.root_cause || incident.anomaly_type}</h3>
              <p className="text-xs text-slate-400 mb-4">{incident.proposed_action}</p>

              <div className="flex gap-2">
                <button 
                  onClick={() => approveMutation.mutate(incidentId)}
                  disabled={approveMutation.isPending}
                  className="flex-1 bg-phoenix-600 hover:bg-phoenix-500 text-white text-xs font-semibold py-2 rounded transition-colors flex items-center justify-center gap-1"
                >
                  {approveMutation.isPending ? (
                    <Activity className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <Zap className="h-3.5 w-3.5" />
                  )}
                  Approve Fix
                </button>
                <button className="px-3 bg-white/5 hover:bg-white/10 text-white text-xs font-medium py-2 rounded transition-colors">
                  Reject
                </button>
              </div>
            </div>
          )})}
        </div>
      ) : (
        <div className="rounded-lg border border-white/5 bg-black/20 p-8 flex flex-col items-center justify-center text-center">
          <CheckCircle className="h-8 w-8 text-green-500/50 mb-3" />
          <h3 className="text-sm font-medium text-slate-300">All Systems Nominal</h3>
          <p className="text-xs text-slate-500 mt-1">No pending actions required.</p>
        </div>
      )}

      {/* Healing Monitor Section */}
      <div className="mt-8">
        <h3 className="text-xs font-semibold tracking-wide text-slate-500 uppercase mb-4">Active Healing</h3>
        <div className="space-y-3">
          {approveMutation.isPending ? (
            <div className="bg-phoenix-900/10 border border-phoenix-500/20 rounded p-3">
              <div className="flex justify-between items-center mb-2">
                <span className="text-xs text-phoenix-400 font-mono">Executing Fix...</span>
                <span className="text-xs text-phoenix-500 animate-pulse">Running</span>
              </div>
              <div className="h-1 w-full bg-black rounded-full overflow-hidden">
                <div className="h-full bg-phoenix-500 w-full animate-[pulse_1s_ease-in-out_infinite]" />
              </div>
            </div>
          ) : (
            <div className="text-xs text-slate-600 italic">No active healing operations.</div>
          )}
        </div>
      </div>
    </aside>
  )
}
