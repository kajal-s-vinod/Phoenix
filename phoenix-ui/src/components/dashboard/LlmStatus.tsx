import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useLlmStatus } from "@/api/phoenix-api"
import { Shield, Sparkles, Server } from "lucide-react"

export function LlmStatus() {
  const { data } = useLlmStatus()
  const providers = data?.providers || []
  
  const totalRpm = providers.reduce((acc: number, p: any) => acc + (p.max_rpm || 30), 0)
  const activeCount = providers.filter((p: any) => p.available).length

  return (
    <Card className="mb-6 bg-[#121212]/80 border-white/5">
      <CardHeader className="border-b border-white/5 pb-4">
        <CardTitle className="text-base flex items-center justify-between">
          <div className="flex items-center gap-2 text-phoenix-400">
            <Sparkles className="h-4 w-4" />
            <span>AI Provider Fleet</span>
          </div>
          <div className="text-xs font-mono font-medium bg-phoenix-500/20 text-phoenix-400 px-2 py-1 rounded border border-phoenix-500/30">
            {activeCount}/{providers.length} ACTIVE · {totalRpm} REQ/MIN
          </div>
        </CardTitle>
      </CardHeader>
      <CardContent className="p-4 grid md:grid-cols-3 lg:grid-cols-4 gap-4">
        {providers.map((p: any) => {
          const credit = p.credits_remaining ?? p.active_keys ?? 0
          const maxCredit = p.max_rpm ?? p.total_keys ?? 30
          const isAvailable = p.available ?? (credit > 0)
          const barSegments = 5
          const filledBars = Math.round((credit / maxCredit) * barSegments)
          
          return (
          <div key={p.name} className={`flex flex-col bg-white/5 border ${isAvailable ? 'border-white/5' : 'border-red-500/20'} rounded-lg p-4 relative overflow-hidden`}>
            <div className="absolute top-0 right-0 w-16 h-16 bg-gradient-to-bl from-phoenix-500/20 to-transparent rounded-bl-full opacity-50" />
            <div className="flex items-center gap-3 mb-2">
              <Server className={`h-5 w-5 ${isAvailable ? 'text-slate-400' : 'text-red-500'}`} />
              <h3 className="font-semibold text-white tracking-wide">{p.name}</h3>
            </div>
            <div className="flex flex-col gap-1 mt-2">
              <div className="flex justify-between text-xs text-slate-400">
                <span>Status</span>
                <span className={`font-mono ${isAvailable ? 'text-green-400' : p.in_cooldown ? 'text-orange-400' : 'text-red-500'}`}>
                  {isAvailable ? 'Online' : p.in_cooldown ? 'Cooldown' : 'Offline'}
                </span>
              </div>
              <div className="flex justify-between text-xs text-slate-400">
                <span>Credits</span>
                <span className="font-mono text-white">{credit} / {maxCredit}</span>
              </div>
              <div className="flex justify-between text-xs text-slate-400">
                <span>Model</span>
                <span className="text-phoenix-400 truncate max-w-[120px]" title={p.model}>{p.model}</span>
              </div>
            </div>
            <div className="mt-4 flex gap-1">
              {Array.from({ length: barSegments }).map((_, i) => (
                <div key={i} className={`h-1.5 flex-1 rounded-sm ${i < filledBars ? (isAvailable ? 'bg-phoenix-500' : 'bg-orange-500') : 'bg-slate-800'}`} />
              ))}
            </div>
          </div>
        )})}
      </CardContent>
    </Card>
  )
}
