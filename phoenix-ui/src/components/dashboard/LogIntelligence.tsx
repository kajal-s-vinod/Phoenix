import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useLogs } from "@/api/phoenix-api"
import { Terminal, BrainCircuit } from "lucide-react"

export function LogIntelligence() {
  const { data } = useLogs()
  const logs = data?.logs || []
  
  // Aggregate mock errors based on the API logs
  const errorCount = logs.filter((l: any) => l.level === 'ERROR' || l.level === 'FATAL').length
  const clusterCounts = logs.reduce((acc: any, curr: any) => {
    if (curr.level === 'ERROR' || curr.level === 'WARN') {
      acc[curr.service] = (acc[curr.service] || 0) + 1
    }
    return acc
  }, {})

  return (
    <div className="grid md:grid-cols-3 gap-6 mb-6">
      <Card className="md:col-span-2 flex flex-col h-[400px]">
        <CardHeader className="border-b border-white/5 pb-4">
          <CardTitle className="text-base flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Terminal className="h-4 w-4 text-slate-400" />
              <span>Live Distributed Log Stream</span>
            </div>
            <span className="text-xs font-mono font-normal text-slate-500 bg-white/5 px-2 py-1 rounded">
              {logs.length} entries
            </span>
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0 flex-1 overflow-y-auto bg-black/50 font-mono text-xs">
          {logs.map((log: any, i: number) => {
            let color = 'text-slate-400'
            let bg = 'hover:bg-white/5'
            if (log.level === 'INFO') color = 'text-green-400'
            if (log.level === 'WARN') { color = 'text-orange-400'; bg = 'bg-orange-500/5 hover:bg-orange-500/10' }
            if (log.level === 'ERROR') { color = 'text-red-500 font-semibold'; bg = 'bg-red-500/10 hover:bg-red-500/20' }
            if (log.level === 'FATAL') { color = 'text-red-700 font-bold'; bg = 'bg-red-900/30 border-l-2 border-red-700' }

            return (
              <div key={i} className={`px-4 py-2 border-b border-white/5 transition-colors ${bg} flex gap-4`}>
                <span className="text-slate-600 shrink-0">{new Date(log.timestamp * 1000).toLocaleTimeString('en-US', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' })}</span>
                <span className={`shrink-0 w-12 ${color}`}>{log.level}</span>
                <span className="text-slate-300 shrink-0 w-32 truncate" title={log.service}>[{log.service}]</span>
                <span className={`text-slate-300 ${log.level === 'ERROR' ? 'text-red-200' : ''}`}>{log.message}</span>
              </div>
            )
          })}
        </CardContent>
      </Card>

      <Card className="flex flex-col h-[400px]">
        <CardHeader className="border-b border-white/5 pb-4">
          <CardTitle className="text-base flex items-center gap-2">
            <BrainCircuit className="h-4 w-4 text-phoenix-500" />
            <span>AI Error Clustering</span>
          </CardTitle>
        </CardHeader>
        <CardContent className="p-4 flex-1 overflow-y-auto">
          {errorCount > 0 ? (
            <div className="space-y-4">
              <div className="p-4 bg-red-950/20 border border-red-900/50 rounded-lg flex items-center justify-between">
                <span className="text-sm font-semibold text-red-500">Total Errors (5m)</span>
                <span className="text-2xl font-bold text-red-400">{errorCount}</span>
              </div>
              
              <div className="space-y-2">
                <h4 className="text-xs uppercase font-semibold tracking-wider text-slate-500">Impact by Service</h4>
                {Object.entries(clusterCounts).map(([svc, count]: any, i: number) => (
                  <div key={i} className="flex items-center justify-between p-2 rounded bg-white/5 border border-white/5">
                    <span className="text-sm text-slate-300 font-mono">{svc}</span>
                    <span className="text-sm font-semibold text-phoenix-400">{count}</span>
                  </div>
                ))}
              </div>
              
              <button className="w-full mt-4 bg-phoenix-500/10 hover:bg-phoenix-500/20 text-phoenix-500 border border-phoenix-500/30 rounded py-2 text-sm font-medium transition-colors flex items-center justify-center gap-2">
                <BrainCircuit className="h-4 w-4" />
                Analyze with LLM
              </button>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-slate-500 gap-2">
              <Terminal className="h-8 w-8 opacity-20" />
              <p className="text-sm">No errors detected</p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
