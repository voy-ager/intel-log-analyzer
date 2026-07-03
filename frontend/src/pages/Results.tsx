import { useState } from "react";
import { useLocation, useParams, useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { useQuery, useMutation } from "@tanstack/react-query";
import {
  ArrowLeft, CheckCircle, Copy, Check,
  Sparkles, Shield, Loader2, ThumbsUp
} from "lucide-react";
import { getAnalysis, approveAnalysis } from "../lib/api";
import type { AnalysisResult } from "../lib/api";
import Navbar from "../components/Navbar";
import { severityClass, confidenceColor, cn } from "../lib/utils";

function ConfidenceMeter({ score, label }: { score: number; label: string }) {
  const color = confidenceColor(label);
  return (
    <div className="space-y-2">
      <div className="flex justify-between text-xs">
        <span className="text-slate-500">Confidence</span>
        <span className="font-mono font-medium" style={{ color }}>{Math.round(score * 100)}% — {label}</span>
      </div>
      <div className="h-1.5 rounded-full overflow-hidden" style={{ background: "rgba(56,139,253,0.1)" }}>
        <motion.div className="h-full rounded-full"
          style={{ background: color }}
          initial={{ width: 0 }}
          animate={{ width: `${score * 100}%` }}
          transition={{ duration: 0.8, ease: "easeOut" }}
        />
      </div>
    </div>
  );
}

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button onClick={() => { navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 2000); }}
      className="flex items-center gap-1 text-xs transition-colors"
      style={{ color: copied ? "#34d399" : "#475569" }}>
      {copied ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
      {copied ? "Copied" : "Copy"}
    </button>
  );
}

export default function ResultsPage() {
  const { id } = useParams<{ id: string }>();
  const { state } = useLocation();
  const navigate = useNavigate();
  const [approved, setApproved] = useState(false);
  const [notes, setNotes] = useState("");
  const [editedRootCause, setEditedRootCause] = useState("");
  const [activeTab, setActiveTab] = useState<"diagnosis" | "similar" | "report">("diagnosis");

  const { data: result } = useQuery({
    queryKey: ["analysis", id],
    queryFn: () => getAnalysis(id!).then(r => r.data),
    initialData: state?.result as AnalysisResult | undefined,
    enabled: !state?.result,
  });

  const approveMutation = useMutation({
    mutationFn: () => approveAnalysis(id!, {
      edited_root_cause: editedRootCause || result?.root_cause,
      engineer_notes: notes,
    }),
    onSuccess: () => setApproved(true),
  });

  if (!result) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: "var(--navy)" }}>
      <Loader2 className="w-8 h-8 animate-spin" style={{ color: "var(--accent)" }} />
    </div>
  );

  const tabs = [
    { key: "diagnosis", label: "Diagnosis" },
    { key: "similar", label: `Similar Cases (${result.similar_cases.length})` },
    { key: "report", label: "Bug Report" },
  ];

  return (
    <div className="min-h-screen" style={{ background: "var(--navy)" }}>
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute top-0 right-0 w-[500px] h-[500px] rounded-full"
          style={{ background: "radial-gradient(circle, rgba(56,139,253,0.05) 0%, transparent 65%)" }} />
      </div>

      <Navbar />

      <div className="max-w-6xl mx-auto px-6 py-8 relative z-10">
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="mb-6">
          <button onClick={() => navigate("/")}
            className="flex items-center gap-1.5 text-slate-500 hover:text-slate-300 text-sm mb-4 transition-colors">
            <ArrowLeft className="w-4 h-4" /> New Analysis
          </button>
          <div className="flex items-start justify-between flex-wrap gap-4">
            <div>
              <div className="flex items-center gap-3 flex-wrap mb-1">
                <h1 className="font-display text-2xl font-bold text-white">{result.failure_type} Failure</h1>
                <span className={cn("text-xs px-2.5 py-0.5 rounded-full font-medium", severityClass(result.severity))}>
                  {result.severity.toUpperCase()}
                </span>
                {result.mock_mode && (
                  <span className="text-xs px-2.5 py-0.5 rounded-full"
                    style={{ background: "rgba(56,139,253,0.1)", color: "#60a5fa", border: "1px solid rgba(56,139,253,0.2)" }}>
                    <Sparkles className="w-3 h-3 inline mr-1" />Mock mode
                  </span>
                )}
              </div>
              <p className="text-slate-500 text-sm">
                {result.component} · {result.platform} · Build {result.build_id}
              </p>
            </div>
            <AnimatePresence>
              {approved ? (
                <motion.div initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }}
                  className="flex items-center gap-2 px-4 py-2 rounded-xl text-sm"
                  style={{ background: "rgba(52,211,153,0.08)", border: "1px solid rgba(52,211,153,0.2)", color: "#34d399" }}>
                  <CheckCircle className="w-4 h-4" /> Added to knowledge base
                </motion.div>
              ) : (
                <button onClick={() => approveMutation.mutate()}
                  disabled={approveMutation.isPending}
                  className="btn-primary flex items-center gap-2">
                  {approveMutation.isPending
                    ? <Loader2 className="w-4 h-4 animate-spin" />
                    : <><ThumbsUp className="w-4 h-4" /> Approve & Add to KB</>
                  }
                </button>
              )}
            </AnimatePresence>
          </div>
        </motion.div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          <div className="lg:col-span-2 space-y-4">
            <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}
              className="glass rounded-2xl p-5">
              <ConfidenceMeter score={result.confidence} label={result.confidence_label} />
            </motion.div>

            <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }}>
              <div className="flex gap-1 p-1 rounded-xl mb-4"
                style={{ background: "rgba(8,13,24,0.6)", border: "1px solid rgba(56,139,253,0.08)" }}>
                {tabs.map(t => (
                  <button key={t.key} onClick={() => setActiveTab(t.key as any)}
                    className="flex-1 py-2 text-xs font-medium rounded-lg transition-all"
                    style={activeTab === t.key ? {
                      background: "linear-gradient(135deg, #1d6be8, #388bfd)",
                      color: "white",
                    } : { color: "#64748b" }}>
                    {t.label}
                  </button>
                ))}
              </div>

              <AnimatePresence mode="wait">
                {activeTab === "diagnosis" && (
                  <motion.div key="diag" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0 }} className="space-y-4">

                    <div className="glass rounded-2xl overflow-hidden">
                      <div className="flex items-center justify-between px-4 py-3"
                        style={{ borderBottom: "1px solid rgba(56,139,253,0.08)", background: "rgba(5,8,15,0.5)" }}>
                        <span className="text-xs font-mono text-slate-500 uppercase tracking-widest">Root Cause</span>
                        <div className="flex items-center gap-3">
                          <span className="text-xs px-2 py-0.5 rounded-full"
                            style={{ background: "rgba(56,139,253,0.1)", color: "#60a5fa", border: "1px solid rgba(56,139,253,0.2)" }}>
                            <Sparkles className="w-3 h-3 inline mr-1" />AI Generated
                          </span>
                          <CopyButton text={result.root_cause} />
                        </div>
                      </div>
                      <div className="p-4">
                        <textarea
                          value={editedRootCause || result.root_cause}
                          onChange={e => setEditedRootCause(e.target.value)}
                          rows={3}
                          className="w-full text-sm leading-relaxed text-slate-300 resize-none outline-none"
                          style={{ background: "transparent", caretColor: "var(--accent)" }}
                        />
                      </div>
                    </div>

                    <div className="glass rounded-2xl p-4">
                      <p className="text-xs font-mono text-slate-500 uppercase tracking-widest mb-3">Technical Analysis</p>
                      <p className="text-sm leading-relaxed text-slate-300">{result.explanation}</p>
                    </div>

                    <div className="glass rounded-2xl p-4">
                      <p className="text-xs font-mono text-slate-500 uppercase tracking-widest mb-3">Affected Components</p>
                      <div className="flex flex-wrap gap-2">
                        {result.affected_components.map((c, i) => (
                          <span key={i} className="text-xs px-3 py-1 rounded-lg font-mono"
                            style={{ background: "rgba(56,139,253,0.08)", color: "var(--accent)", border: "1px solid rgba(56,139,253,0.15)" }}>
                            {c}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div className="glass rounded-2xl p-4">
                      <p className="text-xs font-mono text-slate-500 uppercase tracking-widest mb-3">Recommended Actions</p>
                      <div className="space-y-2">
                        {result.recommended_actions.map((action, i) => (
                          <div key={i} className="flex items-start gap-3 text-sm text-slate-300">
                            <span className="flex-shrink-0 w-5 h-5 rounded-full flex items-center justify-center text-xs font-mono mt-0.5"
                              style={{ background: "rgba(56,139,253,0.1)", color: "var(--accent)" }}>
                              {i + 1}
                            </span>
                            {action}
                          </div>
                        ))}
                      </div>
                    </div>
                  </motion.div>
                )}

                {activeTab === "similar" && (
                  <motion.div key="similar" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0 }} className="space-y-3">
                    {result.similar_cases.length === 0 ? (
                      <div className="glass rounded-2xl p-8 text-center text-slate-500 text-sm">
                        No similar cases found in knowledge base yet.
                        <br />Approve diagnoses to grow the knowledge base.
                      </div>
                    ) : result.similar_cases.map((c, i) => (
                      <motion.div key={c.log_id}
                        initial={{ opacity: 0, x: -8 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.05 }}
                        className="glass rounded-2xl p-4 glass-hover">
                        <div className="flex items-start justify-between mb-3">
                          <div>
                            <span className="text-xs font-mono text-slate-400">{c.component}</span>
                            <div className="flex items-center gap-2 mt-1">
                              <span className={cn("text-xs px-2 py-0.5 rounded-full", severityClass("medium"))}>
                                {c.failure_type}
                              </span>
                              <span className="text-xs text-slate-600">{c.platform}</span>
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="text-xs font-mono font-medium"
                              style={{ color: confidenceColor(c.similarity_score > 0.8 ? "High" : c.similarity_score > 0.5 ? "Medium" : "Low") }}>
                              {Math.round(c.similarity_score * 100)}%
                            </div>
                            <div className="text-xs text-slate-600">similarity</div>
                          </div>
                        </div>
                        <p className="text-xs text-slate-400 mb-2">{c.root_cause}</p>
                        <div className="pt-2" style={{ borderTop: "1px solid rgba(56,139,253,0.06)" }}>
                          <p className="text-xs text-slate-500 mb-1">Resolution</p>
                          <p className="text-xs text-slate-300">{c.resolution}</p>
                        </div>
                      </motion.div>
                    ))}
                  </motion.div>
                )}

                {activeTab === "report" && (
                  <motion.div key="report" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0 }} className="glass rounded-2xl overflow-hidden">
                    <div className="flex items-center justify-between px-4 py-3"
                      style={{ borderBottom: "1px solid rgba(56,139,253,0.08)", background: "rgba(5,8,15,0.5)" }}>
                      <span className="text-xs font-mono text-slate-500 uppercase tracking-widest">Bug Report Draft</span>
                      <CopyButton text={`${result.bug_report_title}\n\n${result.bug_report_description}`} />
                    </div>
                    <div className="p-4">
                      <div className="mb-3 pb-3" style={{ borderBottom: "1px solid rgba(56,139,253,0.08)" }}>
                        <p className="text-xs text-slate-500 mb-1">Title</p>
                        <p className="text-sm font-medium text-white">{result.bug_report_title}</p>
                      </div>
                      <pre className="text-xs text-slate-400 whitespace-pre-wrap leading-relaxed font-mono">
                        {result.bug_report_description}
                      </pre>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          </div>

          <div className="space-y-4">
            <motion.div initial={{ opacity: 0, x: 16 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.2 }}
              className="glass rounded-2xl p-5">
              <div className="flex items-center gap-2 mb-3">
                <Shield className="w-4 h-4" style={{ color: "var(--accent)" }} />
                <span className="text-sm font-medium text-slate-200">Engineer Review</span>
              </div>
              {approved ? (
                <div className="text-center py-4">
                  <CheckCircle className="w-8 h-8 mx-auto mb-2" style={{ color: "#34d399" }} />
                  <p className="text-sm text-slate-300">Added to knowledge base</p>
                  <p className="text-xs text-slate-500 mt-1">Future analyses will use this case</p>
                </div>
              ) : (
                <>
                  <p className="text-xs text-slate-500 mb-3">
                    Approving adds this diagnosis to the knowledge base, improving future analyses.
                  </p>
                  <div className="mb-3">
                    <label className="block text-xs text-slate-500 mb-1.5">Engineer notes (optional)</label>
                    <textarea value={notes} onChange={e => setNotes(e.target.value)}
                      placeholder="Additional context..."
                      rows={3}
                      className="input-base text-xs resize-none"
                      style={{ height: "auto" }}
                    />
                  </div>
                  <button onClick={() => approveMutation.mutate()} disabled={approveMutation.isPending}
                    className="btn-primary w-full flex items-center justify-center gap-2 text-sm">
                    {approveMutation.isPending
                      ? <Loader2 className="w-4 h-4 animate-spin" />
                      : <><ThumbsUp className="w-4 h-4" /> Approve</>
                    }
                  </button>
                </>
              )}
            </motion.div>

            <motion.div initial={{ opacity: 0, x: 16 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.25 }}
              className="glass rounded-2xl p-5">
              <p className="text-xs font-mono text-slate-600 uppercase tracking-wider mb-3">Analysis Info</p>
              {[
                ["Platform", result.platform],
                ["Build ID", result.build_id],
                ["Failure Type", result.failure_type],
                ["Component", result.component],
                ["Severity", result.severity.toUpperCase()],
                ["Similar Cases", result.similar_cases.length.toString()],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between text-xs py-1.5"
                  style={{ borderBottom: "1px solid rgba(56,139,253,0.05)" }}>
                  <span className="text-slate-600">{k}</span>
                  <span className="text-slate-400 font-mono">{v}</span>
                </div>
              ))}
            </motion.div>
          </div>
        </div>
      </div>
    </div>
  );
}