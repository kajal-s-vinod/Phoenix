import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useSystemMonitor } from "@/api/phoenix-api"

export function AnomalyTable() {
  const { data } = useSystemMonitor()
  const anomalies = data?.monitoring_report?.violations || data?.anomalies || []

  if (anomalies.length === 0) return null

  return (
    <Card className="mb-6 border-red-900/50 bg-red-950/10">
      <CardHeader className="border-b border-red-900/30 bg-red-950/30 pb-4">
        <CardTitle className="text-red-400 flex items-center gap-2">
          <span>⚠️ Active Anomalies Detected</span>
        </CardTitle>
      </CardHeader>
      <CardContent className="p-0">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="text-xs text-red-300 uppercase bg-red-950/40 border-b border-red-900/50 font-mono">
              <tr>
                <th className="px-6 py-3 font-medium">Metric</th>
                <th className="px-6 py-3 font-medium">Current Value</th>
                <th className="px-6 py-3 font-medium">Threshold</th>
                <th className="px-6 py-3 font-medium">Deviation</th>
                <th className="px-6 py-3 font-medium">Severity</th>
              </tr>
            </thead>
            <tbody>
              {anomalies.map((anomaly: any, i: number) => {
                const isCritical = anomaly.severity === "CRITICAL"
                return (
                  <tr key={i} className="border-b border-white/5 last:border-0 hover:bg-white/5 transition-colors">
                    <td className="px-6 py-4 font-mono text-slate-300">{anomaly.metric}</td>
                    <td className="px-6 py-4 font-medium text-white">{anomaly.value.toFixed(2)}</td>
                    <td className="px-6 py-4 text-slate-400">{anomaly.threshold.toFixed(2)}</td>
                    <td className="px-6 py-4 text-red-400">+{(anomaly.excess_pct ?? ((anomaly.value - anomaly.threshold) / anomaly.threshold * 100)).toFixed(1)}%</td>
                    <td className="px-6 py-4">
                      <span className={`px-2.5 py-1 rounded text-xs font-mono font-bold ${
                        isCritical ? 'bg-red-500/20 text-red-500 border border-red-500/30' : 'bg-orange-500/20 text-orange-500 border border-orange-500/30'
                      }`}>
                        {anomaly.severity}
                      </span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  )
}
