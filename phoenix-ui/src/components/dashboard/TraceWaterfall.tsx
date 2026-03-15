import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useTraces } from "@/api/phoenix-api"
import { Share2, Clock, AlertTriangle } from "lucide-react"

export function TraceWaterfall() {
  const { data } = useTraces()
  const traces = data?.traces || []
  const analysis = data?.analysis || {}

  return (
    <div className="grid md:grid-cols-4 gap-6 mb-6">
      <Card className="md:col-span-1">
        <CardHeader className="border-b border-white/5 pb-4">
          <CardTitle className="text-base flex items-center gap-2">
            <Share2 className="h-4 w-4 text-cyber-500" />
            <span>Trace Statistics</span>
          </CardTitle>
        </CardHeader>
        <CardContent className="p-4 space-y-4">
          <div className="space-y-1">
            <p className="text-xs text-slate-500 uppercase tracking-wider font-semibold">Total Traces</p>
            <p className="text-xl font-bold text-white">{analysis.total_analyzed || 0}</p>
          </div>
          <div className="space-y-1">
            <p className="text-xs text-slate-500 uppercase tracking-wider font-semibold">Avg Latency</p>
            <p className={`text-xl font-bold ${analysis.avg_latency_ms > 200 ? 'text-orange-400' : 'text-green-400'}`}>
              {analysis.avg_latency_ms?.toFixed(1) || 0} ms
            </p>
          </div>
          <div className="space-y-1">
            <p className="text-xs text-slate-500 uppercase tracking-wider font-semibold">P95 Latency</p>
            <p className={`text-xl font-bold ${analysis.p95_latency_ms > 300 ? 'text-red-400' : 'text-white'}`}>
              {analysis.p95_latency_ms?.toFixed(1) || 0} ms
            </p>
          </div>
          <div className="space-y-1">
            <p className="text-xs text-slate-500 uppercase tracking-wider font-semibold">P99 Latency</p>
            <p className={`text-xl font-bold ${analysis.p99_latency_ms > 500 ? 'text-red-500' : 'text-white'}`}>
              {analysis.p99_latency_ms?.toFixed(1) || 0} ms
            </p>
          </div>
          <div className="p-3 bg-red-950/20 border border-red-900/50 rounded-lg mt-4 flex items-center justify-between">
            <span className="text-xs font-semibold text-red-500">Error Rate</span>
            <span className="text-sm font-bold text-red-400">
              {((analysis.error_rate || 0) * 100).toFixed(1)}%
            </span>
          </div>
        </CardContent>
      </Card>

      <Card className="md:col-span-3 h-[400px] flex flex-col">
        <CardHeader className="border-b border-white/5 pb-4">
          <CardTitle className="text-base flex items-center gap-2">
            <Clock className="h-4 w-4 text-slate-400" />
            <span>Trace Waterfall (Recent)</span>
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0 flex-1 overflow-y-auto">
          <div className="min-w-[600px] p-4 font-mono text-xs">
            {traces.slice(0, 10).map((trace: any) => {
              const dur = trace.total_duration_ms ?? trace.duration_ms ?? 0
              const maxDur = Math.max(...traces.map((t: any) => t.total_duration_ms ?? t.duration_ms ?? 0))
              const width = maxDur > 0 ? Math.max(2, (dur / maxDur) * 100) : 2
              const isError = trace.status === "ERROR" || trace.has_error
              
              return (
                <div key={trace.trace_id} className="mb-4 last:mb-0">
                  <div className="flex items-center justify-between text-slate-400 mb-1 text-[10px]">
                    <span className="text-white font-semibold truncate hover:text-clip">{trace.endpoint}</span>
                    <span>{dur.toFixed(1)}ms</span>
                  </div>
                  <div className="w-full bg-white/5 rounded-sm h-4 flex items-center relative pr-4">
                    <div 
                      className={`h-full rounded-sm absolute left-0 top-0 transition-all duration-500 ${isError ? 'bg-red-500' : 'bg-cyber-500'}`}
                      style={{ width: `${width}%` }}
                    />
                    {isError && <AlertTriangle className="h-3 w-3 text-red-300 ml-1 absolute left-1 z-10 top-0.5" />}
                  </div>
                  <div className="pl-4 mt-1 space-y-0.5">
                    {(trace.spans || []).map((span: any, j: number) => {
                      const spanWidth = dur > 0 ? Math.max(1, (span.duration_ms / dur) * width) : 1
                      const isSpanError = span.status === "ERROR" || span.status === "error"
                      return (
                        <div key={j} className="flex items-center gap-2 text-[10px]">
                          <span className="w-24 text-slate-500 truncate">{span.service_name || span.service}</span>
                          <div className={`h-2 rounded-sm ${isSpanError ? 'bg-red-400' : 'bg-slate-500'}`} style={{ width: `${spanWidth}%` }} />
                          <span className="text-slate-600">{span.duration_ms.toFixed(1)}ms</span>
                        </div>
                      )
                    })}
                  </div>
                </div>
              )
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
