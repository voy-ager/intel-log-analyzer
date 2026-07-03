import { useNavigate, useLocation } from "react-router-dom";
import { Cpu, History, Search } from "lucide-react";
import { cn } from "../lib/utils";

export default function Navbar() {
  const navigate = useNavigate();
  const { pathname } = useLocation();

  const links = [
    { path: "/", label: "Analyze", icon: Search },
    { path: "/history", label: "History", icon: History },
  ];

  return (
    <nav className="sticky top-0 z-50 h-14 flex items-center px-6"
      style={{
        background: "rgba(5,8,15,0.9)",
        backdropFilter: "blur(20px)",
        borderBottom: "1px solid rgba(56,139,253,0.07)"
      }}>
      <div className="max-w-6xl mx-auto w-full flex items-center justify-between">
        <div className="flex items-center gap-3 cursor-pointer" onClick={() => navigate("/")}>
          <div className="w-7 h-7 rounded-lg flex items-center justify-center"
            style={{ background: "linear-gradient(135deg, #1d6be8, #388bfd)", boxShadow: "0 2px 10px rgba(56,139,253,0.3)" }}>
            <Cpu className="w-3.5 h-3.5 text-white" />
          </div>
          <span className="font-display font-bold text-white text-sm">Intel Log Analyzer</span>
          <span className="text-slate-700 text-xs mx-1">|</span>
          <span className="text-slate-600 text-xs hidden sm:block">UST Engineering · RAG-powered diagnostics</span>
        </div>

        <div className="flex items-center gap-1">
          {links.map((link) => (
            <button key={link.path}
              onClick={() => navigate(link.path)}
              className={cn(
                "flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all",
                pathname === link.path
                  ? "text-white"
                  : "text-slate-500 hover:text-slate-300"
              )}
              style={pathname === link.path ? {
                background: "rgba(56,139,253,0.12)",
                border: "1px solid rgba(56,139,253,0.2)",
              } : {}}>
              <link.icon className="w-3.5 h-3.5" />
              {link.label}
            </button>
          ))}
        </div>
      </div>
    </nav>
  );
}