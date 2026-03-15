import { useState } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useChaosTypes, useRunChaos } from "@/api/phoenix-api"
import { Bomb, PlusCircle, Activity, CheckCircle, AlertTriangle } from "lucide-react"

export function ChaosPanel() {
  const { data } = useChaosTypes()
  const runChaosMutation = useRunChaos()
  const [activeExperiment, setActiveExperiment] = useState<string | null>(null)
  const [lastResult, setLastResult] = useState<any>(null)
  
  const chaosTypes = data?.chaos_types || []

  const handleLaunch = (chaosId: string) => {
    setActiveExperiment(chaosId)
    setLastResult(null)
    runChaosMutation.mutate(chaosId, {
      onSuccess: (data) => {
        setLastResult({ type: 'success', data, id: chaosId })
        setActiveExperiment(null)
      },
      onError: (error) => {
        setLastResult({ type: 'error', message: error.message, id: chaosId })
        setActiveExperiment(null)
      }
    })
  }

  return (
    <Card className="mb-6 bg-[#121212]/80 border-white/5">
      <CardHeader className="border-b border-white/5 pb-4">
        <CardTitle className="text-base flex items-center justify-between">
          <div className="flex items-center gap-2 text-cyber-500">
            <Bomb className="h-4 w-4" />
            <span>Chaos Engine (Simulate Failures)</span>
          </div>
          {lastResult && (
            <div className={`text-xs font-mono px-3 py-1 rounded border flex items-center gap-1.5 ${
              lastResult.type === 'success' 
                ? 'bg-green-500/10 text-green-400 border-green-500/30' 
                : 'bg-red-500/10 text-red-400 border-red-500/30'
            }`}>
              {lastResult.type === 'success' ? (
                <>
                  <CheckCircle className="h-3 w-3" />
                  Chaos experiment completed — {lastResult.data?.experiment_id} ({lastResult.data?.elapsed_seconds?.toFixed(1)}s)
                </>
              ) : (
                <>
                  <AlertTriangle className="h-3 w-3" />
                  Failed: {lastResult.message}
                </>
              )}
            </div>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent className="p-4">
        <div className="grid md:grid-cols-2 lg:grid-cols-5 gap-4">
          {chaosTypes.map((ct: any) => {
            const isRunning = activeExperiment === ct.id
            return (
              <div key={ct.id} className={`border ${isRunning ? 'border-cyber-500/50 bg-cyber-950/20' : 'border-white/10 bg-black/40'} rounded-lg p-4 flex flex-col justify-between hover:border-cyber-500/50 transition-colors`}>
                <div>
                  <h3 className="font-semibold text-white mb-1">{ct.name}</h3>
                  <p className="text-xs text-slate-400 mb-4">{ct.description}</p>
                  <div className="flex gap-2 mb-4">
                    <span className={`text-[10px] px-2 py-0.5 rounded ${
                      ct.severity === 'CRITICAL' ? 'bg-red-500/10 text-red-400 border border-red-500/20' :
                      ct.severity === 'HIGH' ? 'bg-orange-500/10 text-orange-400 border border-orange-500/20' :
                      'bg-white/5 text-slate-300'
                    }`}>
                      {ct.severity}
                    </span>
                  </div>
                </div>
                <button 
                  onClick={() => handleLaunch(ct.id)}
                  disabled={isRunning || runChaosMutation.isPending}
                  className={`w-full ${isRunning ? 'bg-cyber-500/30' : 'bg-cyber-500/10 hover:bg-cyber-500/20'} text-cyber-500 border border-cyber-500/30 font-semibold text-xs py-2 rounded transition-colors flex items-center justify-center gap-2`}
                >
                  {isRunning ? (
                    <>
                      <Activity className="h-3 w-3 animate-spin" />
                      Running...
                    </>
                  ) : (
                    <>
                      <PlusCircle className="h-3 w-3" />
                      Launch Attack
                    </>
                  )}
                </button>
              </div>
            )
          })}
          {chaosTypes.length === 0 && (
            <p className="text-slate-500 text-sm italic col-span-5 text-center py-4">No chaos experiments available.</p>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
