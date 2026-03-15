import { Clock, Zap } from "lucide-react"

export function Header({ isAnomaly }: { isAnomaly: boolean }) {
  return (
    <header className="h-16 border-b border-white/5 bg-[#0a0a0a]/80 backdrop-blur-md flex items-center justify-between px-6 sticky top-0 z-50">
      <div className="flex items-center gap-4">
        <div className="relative flex h-8 w-8 items-center justify-center">
          <Zap className="h-6 w-6 text-phoenix-500 animate-pulse-slow" />
          {isAnomaly && (
            <div className="absolute inset-0 rounded-full animate-ping bg-phoenix-500/20" />
          )}
        </div>
        <div>
          <h1 className="font-orbitron text-xl font-bold tracking-widest bg-gradient-to-r from-phoenix-400 to-cyber-500 bg-clip-text text-transparent m-0">
            PHOENIX
          </h1>
          <p className="font-mono text-[0.65rem] text-slate-400 tracking-widest uppercase mt-0.5">
            Self-Healing Infrastructure AI
          </p>
        </div>
      </div>

      <div className="flex items-center gap-6">
        {/* Status Indicator */}
        <div className="flex items-center gap-2 rounded-full border border-white/10 bg-black/40 px-3 py-1.5 backdrop-blur">
          {isAnomaly ? (
            <>
              <span className="relative flex h-2.5 w-2.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-red-500"></span>
              </span>
              <span className="font-mono text-xs font-semibold text-red-500 tracking-wide">SYSTEM DEGRADED</span>
            </>
          ) : (
            <>
              <span className="relative flex h-2.5 w-2.5">
                <span className="animate-pulse absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-green-500"></span>
              </span>
              <span className="font-mono text-xs font-semibold text-green-500 tracking-wide">PHOENIX ONLINE</span>
            </>
          )}
        </div>

        <div className="h-4 w-[1px] bg-white/10" />

        <div className="flex items-center gap-2 font-mono text-xs text-slate-400">
          <Clock className="h-3.5 w-3.5" />
          <span>Real-time Sync</span>
        </div>
      </div>
    </header>
  )
}
