import { useSystemMonitor } from "@/api/phoenix-api"
import { AlertTriangle, Clock } from "lucide-react"
import { motion, AnimatePresence } from "framer-motion"

export function PredictiveAlerts() {
  const { data } = useSystemMonitor()
  const isAnomaly = data?.anomaly_detected || false
  
  // Simulate predictive alerts based on anomaly state
  const predictions = isAnomaly ? [
    { id: 1, message: "CPU exhaustion predicted in next 4 minutes (Confidence: 92%)", severity: "CRITICAL" },
    { id: 2, message: "Service 'web-server-1' likely to become unresponsive", severity: "HIGH" }
  ] : []

  return (
    <AnimatePresence>
      {predictions.length > 0 && (
        <motion.div 
          initial={{ opacity: 0, height: 0, marginBottom: 0 }}
          animate={{ opacity: 1, height: "auto", marginBottom: 24 }}
          exit={{ opacity: 0, height: 0, marginBottom: 0 }}
          className="flex flex-col gap-2"
        >
          {predictions.map(pred => (
            <div key={pred.id} className="flex items-center justify-between bg-cyber-500/10 border border-cyber-500/30 rounded-lg p-3">
              <div className="flex items-center gap-3">
                <div className="h-8 w-8 rounded-full bg-cyber-500/20 flex items-center justify-center">
                  <Clock className="h-4 w-4 text-cyber-500" />
                </div>
                <div>
                  <h4 className="text-cyber-500 font-semibold text-sm">PREDICTIVE ENGINE ALERT</h4>
                  <p className="text-slate-300 text-sm mt-0.5">{pred.message}</p>
                </div>
              </div>
              <div className="px-3 py-1 bg-cyber-500/20 text-cyber-500 text-xs font-mono font-bold rounded border border-cyber-500/30">
                {pred.severity}
              </div>
            </div>
          ))}
        </motion.div>
      )}
    </AnimatePresence>
  )
}
