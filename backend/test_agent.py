import sys
sys.path.insert(0, '..')

from backend.agent.graph import run_analysis

log = """[ERROR] PCIe Gen5 x16 slot 3 enumeration timeout after 30s
LTSSM state stuck at DETECT_ACTIVE
AER uncorrectable error: COMP_TIMEOUT (bit 14)
Device: 0000:03:00.0 (Gaudi3 AI Accelerator)
BIOS: SPR-HBM FW 2024.47.1"""

result = run_analysis(log, platform="SPR-HBM", build_id="2024.47.1")
print("Failure type:", result.get("failure_type"))
print("Component:", result.get("component"))
print("Severity:", result.get("severity"))
print("Confidence:", result.get("confidence"), "-", result.get("confidence_label"))
print("Root cause:", (result.get("root_cause") or "")[:100])
print("Similar cases:", len(result.get("similar_cases") or []))
print("Bug report title:", result.get("bug_report_title"))
print("Mock mode:", result.get("mock_mode"))
print("Error:", result.get("error"))