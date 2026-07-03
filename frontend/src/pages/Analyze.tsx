import { useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { useDropzone } from "react-dropzone";
import { useMutation } from "@tanstack/react-query";
import { Upload, FileText, X, Loader2, Cpu, Zap, Database, Brain } from "lucide-react";
import { analyzeLog } from "../lib/api";
import Navbar from "../components/Navbar";
import { useQuery } from "@tanstack/react-query";
import { getKbStats } from "../lib/api";

const SAMPLE_LOGS = [
  {
    label: "PCIe Timeout",
    platform: "SPR-HBM",
    log: `[ERROR] PCIe Gen5 x16 slot 3 enumeration timeout after 30s
LTSSM state stuck at DETECT_ACTIVE
AER uncorrectable error: COMP_TIMEOUT (bit 14)
Device: 0000:03:00.0 (Gaudi3 AI Accelerator)
PCIe link training failed: Gen5 speed negotiation unsuccessful
BIOS: SPR-HBM FW 2024.47.1`,
  },
  {
    label: "Memory ECC",
    platform: "SPR-HBM",
    log: `[ERROR] Memory ECC uncorrectable error
EDAC MC0: 1 UE on mc#0csrow#2channel#0
DIMM location: CPU0_DIMM_A2 (slot 2, channel 0)
ECC syndrome: 0x4a21
Previous correctable errors on same DIMM: 47 (last 24h)
Memory: 32GB DDR5 Samsung`,
  },
  {
    label: "BMC Fan Fault",
    platform: "SPR-HBM",
    log: `[ERROR] BMC Redfish fan manual override rejected
PUT /redfish/v1/Chassis/1/Thermal HTTP/1.1 -> 500 Internal Server Error
Response: Fan PID controller lock acquisition failed
BMC FW version: 2.87.58f421a
Syslog: bmcd[1247]: PID controller mutex timeout after 5000ms`,
  },
];

const STEPS = [
  { icon: Brain, label: "Classifying failure type" },
  { icon: Database, label: "Searching knowledge base" },
  { icon: Zap, label: "Generating diagnosis" },
  { icon: FileText, label: "Drafting bug report" },
];

export default function AnalyzePage() {
  const navigate = useNavigate();
  const [log, setLog] = useState("");
  const [platform, setPlatform] = useState("SPR-HBM");
  const [buildId, setBuildId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [currentStep, setCurrentStep] = useState(0);

  const { data: kbStats } = useQuery({
    queryKey: ["kb-stats"],
    queryFn: () => getKbStats().then(r => r.data),
  });

  const mutation = useMutation({
    mutationFn: () => analyzeLog({ log_content: log, platform, build_id: buildId || "unknown" }),
    onMutate: () => {
      setCurrentStep(0);
      const interval = setInterval(() => {
        setCurrentStep(prev => {
          if (prev >= STEPS.length - 1) { clearInterval(interval); return prev; }
          return prev + 1;
        });
      }, 1200);
    },
    onSuccess: (res) => {
      navigate(`/results/${res.data.analysis_id}`, { state: { result: res.data } });
    },
  });

  const onDrop = useCallback((files: File[]) => {
    const f = files[0];
    if (!f) return;
    setFile(f);
    const reader = new FileReader();
    reader.onload = (e) => setLog(e.target?.result as string || "");
    reader.readAsText(f);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop, accept: { "text/plain": [".log", ".txt"], "text/xml": [".xml"], "application/json": [".json"] },
    maxFiles: 1, maxSize: 50_000,
  });

  const canAnalyze = log.trim().length > 10 && !mutation.isPending;

  return (
    <div className="min-h-screen" style={{ background: "var(--navy)" }}>
      {/* Ambient */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute top-[-10%] right-[10%] w-[500px] h-[500px] rounded-full"
          style={{ background: "radial-gradient(circle, rgba(56,139,253,0.06) 0%, transparent 65%)" }} />
        <div className="absolute bottom-[10%] left-[5%] w-[400px] h-[400px] rounded-full"
          style={{ background: "radial-gradient(circle, rgba(34,211,238,0.04) 0%, transparent 65%)" }} />
      </div>

      <Navbar />

      <div className="max-w-4xl mx-auto px-6 py-12 relative z-10">
        {/* Header */}
        <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} className="mb-10">
          <p className="text-xs font-mono tracking-widest mb-3" style={{ color: "var(--accent)" }}>
            AI-POWERED DIAGNOSTICS
          </p>
          <h1 className="font-display text-4xl font-bold text-white mb-3">
            Firmware Log <span className="gradient-text">Analyzer</span>
          </h1>
          <p className="text-slate-400 text-base max-w-xl">
            Paste a failure log. The RAG pipeline retrieves similar past failures, generates a root cause diagnosis, and drafts a bug report — in under 30 seconds.
          </p>

          {kbStats && (
            <div className="flex items-center gap-2 mt-4">
              <div className="w-1.5 h-1.5 rounded-full animate-pulse" style={{ background: "var(--accent-cyan)" }} />
              <span className="text-xs font-mono" style={{ color: "var(--accent-cyan)" }}>
                {kbStats.total_entries} cases in knowledge base · {kbStats.embedding_model}
              </span>
            </div>
          )}
        </motion.div>

        <AnimatePresence mode="wait">
          {mutation.isPending ? (
            <motion.div key="loading"
              initial={{ opacity: 0, scale: 0.97 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0 }}
              className="glass rounded-2xl p-16 text-center"
            >
              <div className="w-16 h-16 rounded-2xl flex items-center justify-center mx-auto mb-6"
                style={{ background: "rgba(56,139,253,0.08)", border: "1px solid rgba(56,139,253,0.15)" }}>
                <Cpu className="w-7 h-7 animate-pulse" style={{ color: "var(--accent)" }} />
              </div>
              <h3 className="font-display text-xl font-bold text-white mb-2">Running analysis pipeline</h3>
              <p className="text-slate-500 text-sm mb-8">LangGraph agent processing your log...</p>
              <div className="space-y-3 max-w-xs mx-auto">
                {STEPS.map((step, i) => (
                  <motion.div key={step.label}
                    initial={{ opacity: 0.3 }}
                    animate={{ opacity: i <= currentStep ? 1 : 0.3 }}
                    className="flex items-center gap-3 text-sm"
                    style={{ color: i <= currentStep ? "var(--accent)" : "#475569" }}
                  >
                    {i < currentStep ? (
                      <div className="w-4 h-4 rounded-full flex items-center justify-center flex-shrink-0"
                        style={{ background: "rgba(52,211,153,0.2)" }}>
                        <div className="w-1.5 h-1.5 rounded-full" style={{ background: "#34d399" }} />
                      </div>
                    ) : i === currentStep ? (
                      <Loader2 className="w-4 h-4 animate-spin flex-shrink-0" />
                    ) : (
                      <div className="w-4 h-4 rounded-full border flex-shrink-0"
                        style={{ borderColor: "#1e2d4a" }} />
                    )}
                    {step.label}
                  </motion.div>
                ))}
              </div>
            </motion.div>
          ) : (
            <motion.div key="form" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              className="space-y-5">

              {/* Sample logs */}
              <div>
                <p className="text-xs text-slate-500 mb-2">Try a sample log:</p>
                <div className="flex gap-2 flex-wrap">
                  {SAMPLE_LOGS.map((s) => (
                    <button key={s.label}
                      onClick={() => { setLog(s.log); setPlatform(s.platform); }}
                      className="text-xs px-3 py-1.5 rounded-lg transition-all"
                      style={{ background: "rgba(56,139,253,0.08)", color: "var(--accent)", border: "1px solid rgba(56,139,253,0.15)" }}
                    >
                      {s.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Log input */}
              <div className="glass rounded-2xl overflow-hidden">
                <div className="flex items-center justify-between px-4 py-3"
                  style={{ borderBottom: "1px solid rgba(56,139,253,0.08)", background: "rgba(5,8,15,0.5)" }}>
                  <span className="text-xs font-mono text-slate-500 uppercase tracking-widest">Failure Log</span>
                  <div className="flex items-center gap-2">
                    {file && (
                      <span className="text-xs text-slate-400 flex items-center gap-1">
                        <FileText className="w-3 h-3" /> {file.name}
                        <button onClick={() => { setFile(null); setLog(""); }}
                          className="ml-1 text-slate-600 hover:text-slate-400">
                          <X className="w-3 h-3" />
                        </button>
                      </span>
                    )}
                  </div>
                </div>
                <textarea
                  value={log}
                  onChange={e => setLog(e.target.value)}
                  placeholder="Paste your firmware failure log here...

[ERROR] PCIe Gen5 x16 slot 3 enumeration timeout
LTSSM state stuck at DETECT_ACTIVE
..."
                  rows={12}
                  className="w-full p-4 text-sm font-mono text-slate-300 resize-none outline-none"
                  style={{ background: "transparent", lineHeight: "1.6", caretColor: "var(--accent)" }}
                />
              </div>

              {/* Drop zone */}
              <div {...getRootProps()}
                className="rounded-xl p-4 text-center cursor-pointer transition-all"
                style={{
                  background: isDragActive ? "rgba(56,139,253,0.06)" : "rgba(8,13,24,0.4)",
                  border: `1.5px dashed ${isDragActive ? "rgba(56,139,253,0.4)" : "rgba(56,139,253,0.1)"}`,
                }}>
                <input {...getInputProps()} />
                <Upload className="w-4 h-4 mx-auto mb-1" style={{ color: isDragActive ? "var(--accent)" : "#475569" }} />
                <p className="text-xs text-slate-600">
                  {isDragActive ? "Drop here" : "Or drop a .log .txt .xml file"}
                </p>
              </div>

              {/* Config row */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium mb-1.5 text-slate-500">Platform</label>
                  <select value={platform} onChange={e => setPlatform(e.target.value)} className="input-base">
                    <option value="SPR-HBM">SPR-HBM (Sapphire Rapids)</option>
                    <option value="ICX-SP">ICX-SP (Ice Lake)</option>
                    <option value="EMR">EMR (Emerald Rapids)</option>
                    <option value="GNR">GNR (Granite Rapids)</option>
                    <option value="Unknown">Unknown Platform</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium mb-1.5 text-slate-500">Build ID (optional)</label>
                  <input value={buildId} onChange={e => setBuildId(e.target.value)}
                    placeholder="2024.47.1" className="input-base font-mono" />
                </div>
              </div>

              {/* Analyze button */}
              <button onClick={() => mutation.mutate()} disabled={!canAnalyze}
                className="btn-primary w-full flex items-center justify-center gap-2 py-3 text-base">
                <Zap className="w-4 h-4" />
                Analyze Log
              </button>

              {mutation.isError && (
                <div className="text-sm text-red-400 px-4 py-3 rounded-xl text-center"
                  style={{ background: "rgba(239,68,68,0.08)", border: "1px solid rgba(239,68,68,0.15)" }}>
                  Analysis failed. Check that the backend is running on port 8001.
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}