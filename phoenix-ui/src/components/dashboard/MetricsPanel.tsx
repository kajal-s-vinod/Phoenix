import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useSystemMonitor } from "@/api/phoenix-api"
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip } from "recharts"
import { Cpu, MemoryStick, Activity, AlertTriangle } from "lucide-react"

// Mock historical data generator for the sparklines
const generateHistory = (base: number, volatility: number) => {
  return Array.from({ length: 20 }).map((_, i) => ({
    time: i,
    value: Math.max(0, Math.min(100, base + (Math.random() - 0.5) * volatility)),
  }))
}

const mockHistory = {
  cpu: generateHistory(45, 20),
  memory: generateHistory(60, 5),
  latency: generateHistory(120, 50),
  errors: generateHistory(2, 5),
}

function MetricCard({ 
  title, value, unit, icon: Icon, color, history, isAnomaly
}: { 
  title: string, value: number, unit: string, icon: any, color: string, history: any[], isAnomaly?: boolean 
}) {
  return (
    <Card className={`relative overflow-hidden transition-all duration-300 ${isAnomaly ? 'border-red-500/50 shadow-[0_0_15px_rgba(255,42,42,0.2)]' : ''}`}>
      {isAnomaly && <div className="absolute top-0 left-0 w-full h-1 bg-red-500 animate-pulse" />}
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-sm font-medium text-slate-400">{title}</CardTitle>
        <Icon className={`h-4 w-4 ${isAnomaly ? 'text-red-500' : 'text-slate-500'}`} />
      </CardHeader>
      <CardContent>
        <div className="flex items-baseline gap-1">
          <div className={`text-2xl font-bold ${isAnomaly ? 'text-red-500' : 'text-white'}`}>
            {value.toFixed(1)}
          </div>
          <span className="text-xs text-slate-500 font-mono">{unit}</span>
        </div>
        
        <div className="h-[60px] w-full mt-4">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={history}>
              <defs>
                <linearGradient id={`fill-${title}`} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={isAnomaly ? '#ff2a2a' : color} stopOpacity={0.3}/>
                  <stop offset="95%" stopColor={isAnomaly ? '#ff2a2a' : color} stopOpacity={0}/>
                </linearGradient>
              </defs>
              <Area 
                type="monotone" 
                dataKey="value" 
                stroke={isAnomaly ? '#ff2a2a' : color} 
                fillOpacity={1} 
                fill={`url(#fill-${title})`} 
                strokeWidth={2}
                isAnimationActive={false}
              />
              <YAxis domain={['dataMin - 10', 'dataMax + 10']} hide />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  )
}

export function MetricsPanel() {
  const { data } = useSystemMonitor()
  
  // Safely extract metrics; fallback to defaults if API fails/loading
  const cpu = data?.metrics?.cpu_usage ?? data?.metrics?.cpu_percent ?? 0
  const mem = data?.metrics?.memory_usage ?? data?.metrics?.memory_percent ?? 0
  const latency = data?.metrics?.api_latency_ms ?? 0
  const netErrors = data?.metrics?.network_errors ?? 0
  const violations = data?.monitoring_report?.violations || data?.anomalies || []
  
  const hasCpuAnomaly = violations.some((a: any) => a.metric === 'cpu_usage' || a.metric === 'cpu_percent')
  const hasMemAnomaly = violations.some((a: any) => a.metric === 'memory_usage' || a.metric === 'memory_percent')
  const hasLatencyAnomaly = violations.some((a: any) => a.metric === 'api_latency_ms')

  // Live update the sparkline
  const liveCpuHistory = [...mockHistory.cpu.slice(1), { time: 20, value: cpu }]
  const liveMemHistory = [...mockHistory.memory.slice(1), { time: 20, value: mem }]

  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4 mb-6">
      <MetricCard 
        title="CPU Usage" 
        value={cpu} 
        unit="%" 
        icon={Cpu} 
        color="#3b82f6" // blue
        history={liveCpuHistory}
        isAnomaly={hasCpuAnomaly}
      />
      <MetricCard 
        title="Memory Usage" 
        value={mem} 
        unit="%" 
        icon={MemoryStick} 
        color="#10b981" // green
        history={liveMemHistory}
        isAnomaly={hasMemAnomaly}
      />
      <MetricCard 
        title="API Latency" 
        value={latency} 
        unit="ms" 
        icon={Activity} 
        color="#8b5cf6" // violet
        history={mockHistory.latency}
        isAnomaly={hasLatencyAnomaly}
      />
      <MetricCard 
        title="Network Errors" 
        value={netErrors} 
        unit="err/s" 
        icon={AlertTriangle} 
        color="#f59e0b" // amber
        history={mockHistory.errors}
      />
    </div>
  )
}
