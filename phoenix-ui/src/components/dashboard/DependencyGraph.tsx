import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useDependencyGraph } from "@/api/phoenix-api"
import ReactFlow, { Background, Controls } from 'reactflow'
import type { Node, Edge } from 'reactflow'
import 'reactflow/dist/style.css'
import { Network, ServerCrash } from "lucide-react"

export function DependencyGraph() {
  const { data } = useDependencyGraph()
  
  if (!data) return (
    <Card className="h-[500px] mb-6 flex items-center justify-center">
      <p className="text-slate-500 animate-pulse">Loading Infrastructure Topology...</p>
    </Card>
  )

  // Convert PHOENIX graph to ReactFlow format
  const rfNodes: Node[] = data.nodes.map((n: any, i: number) => {
    // Simple layout grid calculation
    const row = Math.floor(i / 3)
    const col = i % 3
    
    let bgColor = "#1e293b" // slate-800
    let borderColor = "#334155" // slate-700
    
    if (n.health === "DEGRADED") {
      bgColor = "#7c2d12" // orange-900
      borderColor = "#f97316" // orange-500
    }
    if (n.health === "CRITICAL") {
      bgColor = "#450a0a" // red-950
      borderColor = "#ef4444" // red-500
    }

    return {
      id: n.id,
      position: { x: col * 250 + 50, y: row * 150 + 50 },
      data: { 
        label: (
          <div className="flex flex-col items-center justify-center p-2 text-center text-white min-w-[120px]">
            <span className="font-bold text-sm tracking-wide mb-1">{n.name}</span>
            <span className={`text-[10px] px-2 py-0.5 rounded-full font-mono ${
              n.health === "HEALTHY" ? "bg-green-500/20 text-green-400" :
              n.health === "DEGRADED" ? "bg-orange-500/20 text-orange-400" :
              "bg-red-500/20 text-red-500 border border-red-500 animate-pulse"
            }`}>
              {n.health}
            </span>
          </div>
        )
      },
      style: {
        background: bgColor,
        border: `2px solid ${borderColor}`,
        borderRadius: "8px",
        padding: "0",
        color: "white",
        boxShadow: n.health === "CRITICAL" ? "0 0 15px rgba(239, 68, 68, 0.5)" : "none"
      }
    }
  })

  const rfEdges: Edge[] = data.edges.map((e: any, i: number) => ({
    id: `e-${i}`,
    source: e.source,
    target: e.target,
    animated: true,
    style: { stroke: '#64748b', strokeWidth: 2 }
  }))

  const criticalNodes = data.nodes.filter((n: any) => n.health === "CRITICAL")

  return (
    <Card className="h-[600px] mb-6 flex flex-col overflow-hidden">
      <CardHeader className="border-b border-white/5 pb-4 absolute z-10 bg-[#121212]/80 backdrop-blur top-0 w-full left-0 rounded-t-xl">
        <CardTitle className="text-base flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Network className="h-4 w-4 text-slate-400" />
            <span>Infrastructure Topology Map</span>
          </div>
          <div className="flex items-center gap-4 text-xs font-mono">
            <span className="text-green-400">{data.healthy_nodes} Healthy</span>
            <span className="text-orange-400">{data.degraded_nodes} Degraded</span>
            <span className="text-red-500">{data.critical_nodes} Critical</span>
          </div>
        </CardTitle>
      </CardHeader>
      <CardContent className="p-0 flex-1 relative bg-[#0a0a0a]">
        <ReactFlow 
          nodes={rfNodes} 
          edges={rfEdges} 
          fitView 
          className="bg-[#0a0a0a] top-16"
        >
          <Background color="#334155" gap={20} size={1} />
          <Controls className="fill-white bg-slate-800 border-none !opacity-80" />
        </ReactFlow>

        {/* RCA Overlay Panel */}
        {criticalNodes.length > 0 && (
          <div className="absolute bottom-6 left-6 right-6 z-20 bg-red-950/90 border border-red-500/50 backdrop-blur-md rounded-xl p-4 shadow-[0_0_30px_rgba(255,42,42,0.15)] flex gap-4">
            <div className="h-10 w-10 shrink-0 rounded-full bg-red-500/20 flex items-center justify-center">
              <ServerCrash className="h-5 w-5 text-red-500" />
            </div>
            <div>
              <h3 className="text-red-400 font-bold tracking-wide">GRAPH ROOT CAUSE ENGINE</h3>
              <p className="text-slate-300 text-sm mt-1">
                Node <span className="text-white font-mono bg-white/10 px-1 rounded">{criticalNodes[0].name}</span> identified as root cause origin.
                Traversal algorithms running to isolate blast radius.
              </p>
            </div>
            <div className="ml-auto flex items-center">
               <button className="bg-red-600 hover:bg-red-500 text-white text-sm font-semibold px-4 py-2 rounded transition-colors shadow shadow-red-500/50">
                 View Incident Brief
               </button>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
