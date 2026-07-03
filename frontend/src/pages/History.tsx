import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { useQuery } from "@tanstack/react-query";
import { Clock, CheckCircle, ChevronRight, Database, RefreshCw } from "lucide-react";
import { getHistory, getKbStats } from "../lib/api";
import Navbar from "../components/Navbar";
import { severityClass, formatDate, cn } from "../lib/utils";

export default function HistoryPage() {
  const navigate = useNavigate();

  const { data: history, isLoading, refetch } = useQuery({
    queryKey: ["history"],
    queryFn: () => getHistory().then(r => r.data),
    refetchInterval: 10_000,
  });

  const { data: kbStats } = useQuery({
    queryKey: ["kb-stats"],
    queryFn: () => getKbStats().then(r => r.data),
  });

  return (
    <div className="min-h-screen" style={{ background: "var(--navy)" }}>
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute top-0 right-0 w-[500px] h-[500px] rounded-full"
          style={{ background: "radial-gradient(circle, rgba(56,139,253,0.04) 0%, transparent 65%)" }} />
      </div>

      <Navbar />

      <div className="max-w-4xl mx-auto px-6 py-10 relative z-10">
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
          <div className="flex items-end justify-between">
            <div>
              <p className="text-xs font-mono tracking-widest mb-2" style={{ color: "var(--accent)" }}>
                ANALYSIS HISTORY
              </p>
              <h1 className="font-display text-3xl font-bold text-white">Past Diagnoses</h1>
              <p className="text-slate-500 text-sm mt-1">
                Approved analyses are added to the knowledge base automatically
              </p>
            </div>
            <button onClick={() => refetch()} className="btn-secondary flex items-center gap-2 text-xs py-2">
              <RefreshCw className="w-3.5 h-3.5" /> Refresh
            </button>
          </div>

          {/* KB stats */}
          {kbStats && (
            <div className="flex items-center gap-6 mt-6 p-4 rounded-xl"
              style={{ background: "rgba(56,139,253,0.05)", border: "1px solid rgba(56,139,253,0.1)" }}>
              <div className="flex items-center gap-2">
                <Database className="w-4 h-4" style={{ color: "var(--accent)" }} />
                <span className="text-sm font-medium text-slate-300">Knowledge Base</span>
              </div>
              <div className="flex items-center gap-1">
                <span className="text-2xl font-display font-bold text-white">{kbStats.total_entries}</span>
                <span className="text-slate-500 text-sm">entries</span>
              </div>
              <div className="text-xs font-mono text-slate-500">
                Model: {kbStats.embedding_model}
              </div>
              <div className="ml-auto">
                <span className="text-xs px-2 py-1 rounded-full"
                  style={{ background: "rgba(52,211,153,0.1)", color: "#34d399", border: "1px solid rgba(52,211,153,0.2)" }}>
                  {kbStats.llm_mode === "mock" ? "Mock mode" : "Live LLM"}
                </span>
              </div>
            </div>
          )}
        </motion.div>

        {isLoading ? (
          <div className="text-center py-20">
            <RefreshCw className="w-6 h-6 animate-spin mx-auto mb-3" style={{ color: "var(--accent)" }} />
            <p className="text-slate-500 text-sm">Loading history...</p>
          </div>
        ) : !history?.length ? (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}
            className="glass rounded-2xl p-16 text-center">
            <Clock className="w-10 h-10 mx-auto mb-4 text-slate-700" />
            <h3 className="font-display text-lg font-bold text-white mb-2">No analyses yet</h3>
            <p className="text-slate-500 text-sm mb-6">Run your first log analysis to see it here</p>
            <button onClick={() => navigate("/")} className="btn-primary">Start analyzing</button>
          </motion.div>
        ) : (
          <div className="space-y-3">
            {history.map((item: any, i: number) => (
              <motion.div key={item.analysis_id}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.05 }}
                onClick={() => navigate(`/results/${item.analysis_id}`)}
                className="glass rounded-xl px-5 py-4 cursor-pointer glass-hover flex items-center gap-4">
                <div className="flex items-center gap-3 flex-1 min-w-0">
                  <div className="w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0"
                    style={{ background: "rgba(56,139,253,0.08)", border: "1px solid rgba(56,139,253,0.12)" }}>
                    {item.approved
                      ? <CheckCircle className="w-4 h-4" style={{ color: "#34d399" }} />
                      : <Clock className="w-4 h-4" style={{ color: "var(--accent)" }} />
                    }
                  </div>
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-medium text-slate-200 font-mono">
                        {item.failure_type}
                      </span>
                      <span className={cn("text-xs px-2 py-0.5 rounded-full", severityClass(item.severity))}>
                        {item.severity}
                      </span>
                      {item.approved && (
                        <span className="text-xs px-2 py-0.5 rounded-full"
                          style={{ background: "rgba(52,211,153,0.1)", color: "#34d399", border: "1px solid rgba(52,211,153,0.15)" }}>
                          In KB
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-500 mt-0.5 truncate">
                      {item.platform} · {item.component || "Unknown component"}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-4 flex-shrink-0">
                  <div className="text-right">
                    <div className="text-xs font-mono font-medium" style={{ color: "var(--accent)" }}>
                      {Math.round(item.confidence * 100)}%
                    </div>
                    <div className="text-xs text-slate-600">{formatDate(item.created_at)}</div>
                  </div>
                  <ChevronRight className="w-4 h-4 text-slate-700" />
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}