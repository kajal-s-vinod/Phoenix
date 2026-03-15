import { LayoutDashboard, Network, Activity, FileText, Share2, Bomb, AlertOctagon, BrainCircuit, Shield, Settings } from "lucide-react"

const menuItems = [
  { icon: LayoutDashboard, label: "Dashboard", active: true },
  { icon: Network, label: "Infrastructure Map" },
  { icon: Activity, label: "Metrics" },
  { icon: FileText, label: "Logs" },
  { icon: Share2, label: "Distributed Traces" },
  { icon: Bomb, label: "Chaos Engineering" },
  { icon: AlertOctagon, label: "Incidents" },
  { icon: BrainCircuit, label: "AI Analysis" },
  { icon: Shield, label: "LLM Providers" },
  { icon: Settings, label: "Settings" },
]

export function Sidebar() {
  return (
    <aside className="w-64 border-r border-white/5 bg-[#0a0a0a]/90 backdrop-blur-md flex flex-col h-[calc(100vh-4rem)] sticky top-16">
      <div className="flex-1 py-6 px-3 space-y-1">
        {menuItems.map((item) => {
          const Icon = item.icon
          return (
            <button
              key={item.label}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200 ${
                item.active 
                  ? "bg-gradient-to-r from-phoenix-500/20 to-transparent text-phoenix-500 border-l-2 border-phoenix-500" 
                  : "text-slate-400 hover:text-white hover:bg-white/5 border-l-2 border-transparent"
              }`}
            >
              <Icon className={`h-4 w-4 ${item.active ? "text-phoenix-500" : "text-slate-400"}`} />
              {item.label}
            </button>
          )
        })}
      </div>
      
      <div className="p-4 border-t border-white/5">
        <div className="rounded-lg bg-black/40 border border-white/5 p-3 flex flex-col items-center justify-center gap-2">
          <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden">
            <div className="h-full bg-gradient-to-r from-phoenix-600 to-phoenix-400 w-3/4 animate-pulse rounded-full" />
          </div>
          <span className="text-[10px] text-slate-500 font-mono tracking-wider">AI SYSTEM CAPACITY</span>
        </div>
      </div>
    </aside>
  )
}
