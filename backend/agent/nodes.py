import json
import re
from typing import Any
from .state import AgentState, SimilarCase
from api.config import get_settings

settings = get_settings()


def classify_node(state: AgentState) -> AgentState:
    """Node 1: Classify the failure type and component."""
    log = state["raw_log"]

    failure_patterns = {
        "PCIe": ["pcie", "pcieport", "aer", "dpc", "ltssm", "gen5", "gen4", "enumeration", "link training", "sriov"],
        "UEFI": ["uefi", "bios", "post", "nvram", "boot order", "secure boot", "efi", "acpi", "dsdt", "uefi shell"],
        "BMC": ["bmc", "redfish", "ipmi", "sel", "fan", "virtual media", "ipmitool", "baseboard"],
        "Memory": ["ecc", "dimm", "ddr5", "ddr4", "memory training", "edac", "mc0", "uce", "ce "],
        "RAS": ["mcerr", "mca", "ierr", "machine check", "ras", "mcelog", "mci_status"],
        "Thermal": ["thermal", "temperature", "fan speed", "throttl", "psu", "power supply", "cooling"],
        "Driver": ["habanalabs", "driver", "firmware load", "dmesg", "modprobe", "insmod"],
    }

    component_patterns = {
        "Gaudi3": ["gaudi3", "habanalabs", "hl-smi", "0bd5"],
        "NVMe": ["nvme", "pm9a3", "samsung pm"],
        "PCIe Slot": ["slot", "0000:", "pcieport"],
        "DDR5 Memory": ["ddr5", "dimm", "ecc"],
        "BMC Fan": ["fan", "pid controller", "thermal zone"],
        "NVRAM": ["nvram", "variable store", "bootorder"],
        "CPU": ["cpu package", "processor", "socket 0", "p-state"],
        "PSU": ["psu", "power supply", "ac_in"],
    }

    log_lower = log.lower()
    scores = {}
    for ftype, patterns in failure_patterns.items():
        scores[ftype] = sum(1 for p in patterns if p in log_lower)

    failure_type = max(scores, key=scores.get) if max(scores.values()) > 0 else "Unknown"

    component = "Unknown"
    for comp, patterns in component_patterns.items():
        if any(p.lower() in log_lower for p in patterns):
            component = comp
            break

    severity_keywords = {
        "critical": ["fatal", "critical", "panic", "oops", "ierr", "uce", "mcerr", "shutdown"],
        "high": ["error", "failed", "failure", "timeout", "uncorrectable"],
        "medium": ["warning", "warn", "degraded", "retry", "mismatch"],
        "low": ["info", "notice", "skipped"],
    }

    severity = "medium"
    for sev, keywords in severity_keywords.items():
        if any(k in log_lower for k in keywords):
            severity = sev
            break

    keywords = []
    for patterns in failure_patterns.values():
        for p in patterns:
            if p in log_lower and p not in keywords:
                keywords.append(p)

    return {
        **state,
        "failure_type": failure_type,
        "component": component,
        "severity": severity,
        "keywords": keywords[:10],
        "current_step": "classify",
    }


def retrieve_node(state: AgentState) -> AgentState:
    """Node 2: Retrieve similar past failures from ChromaDB."""
    from rag.store import search_similar

    log = state["raw_log"]
    failure_type = state.get("failure_type")

    results = search_similar(log, n_results=5)

    similar_cases = []
    for r in results:
        if r["similarity_score"] > 0.15:
            similar_cases.append(SimilarCase(
                log_id=r["log_id"],
                similarity_score=r["similarity_score"],
                failure_type=r["failure_type"],
                component=r["component"],
                root_cause=r["root_cause"],
                resolution=r["resolution"],
                platform=r["platform"],
                snippet=r["snippet"][:200],
            ))

    return {
        **state,
        "similar_cases": similar_cases,
        "current_step": "retrieve",
    }


def analyze_node(state: AgentState) -> AgentState:
    """Node 3: Generate root cause analysis."""
    if settings.llm_mock_mode:
        return _mock_analyze(state)
    return _llm_analyze(state)


def draft_node(state: AgentState) -> AgentState:
    """Node 4: Draft a structured bug report."""
    if settings.llm_mock_mode:
        return _mock_draft(state)
    return _llm_draft(state)


def _mock_analyze(state: AgentState) -> AgentState:
    failure_type = state.get("failure_type", "Unknown")
    component = state.get("component", "Unknown")
    severity = state.get("severity", "medium")
    similar = state.get("similar_cases", [])
    log = state.get("raw_log", "")

    mock_diagnoses = {
        "PCIe": {
            "root_cause": f"PCIe link training failure detected on {component}. The LTSSM state machine cannot complete Gen5 speed negotiation, indicating signal integrity degradation or hardware incompatibility at high PCIe speeds.",
            "explanation": "The error pattern shows classic PCIe enumeration timeout symptoms. The device fails to respond to training sequences within the required timeframe. Based on similar cases in the knowledge base, this is most commonly caused by: (1) signal integrity issues at Gen5 speeds, (2) firmware incompatibility between the host and endpoint device, or (3) physical connector/slot degradation.",
            "recommended_actions": [
                "Reduce PCIe speed to Gen4 in BIOS as immediate workaround",
                "Apply latest hotfix patch for PCIe Gen5 signal integrity",
                "Inspect physical slot for debris or bent connector pins",
                "Run PCIe lane margining test to quantify signal quality",
                "Check endpoint device firmware version compatibility",
            ],
            "affected_components": ["PCIe Controller", component, "BIOS PCIe Config"],
        },
        "UEFI": {
            "root_cause": f"UEFI firmware error affecting {component}. The BIOS/UEFI subsystem encountered an unexpected state that requires investigation of NVRAM integrity and boot configuration.",
            "explanation": "The log indicates a UEFI-layer failure with characteristic symptoms of NVRAM corruption or configuration persistence issues. Similar failures in the knowledge base suggest this class of error often follows power events or BIOS updates.",
            "recommended_actions": [
                "Apply latest BIOS patch addressing identified issue",
                "Clear NVRAM and restore from known-good configuration backup",
                "Check power rail stability during BIOS operations",
                "Verify BIOS version compatibility with current hardware BOM",
                "Collect full BIOS event log for root cause trace",
            ],
            "affected_components": ["UEFI Firmware", component, "System NVRAM"],
        },
        "BMC": {
            "root_cause": f"BMC subsystem failure in {component}. The Baseboard Management Controller encountered an error that disrupts remote management and monitoring capabilities.",
            "explanation": "The BMC error pattern indicates a service or daemon failure within the BMC stack. Similar cases show this often results from BMC firmware bugs, resource exhaustion, or configuration conflicts.",
            "recommended_actions": [
                "Restart affected BMC service: ipmitool mc reset warm",
                "Upgrade BMC firmware to latest stable version",
                "Check BMC resource utilization (memory, process count)",
                "Review BMC configuration for conflicting settings",
                "If persistent: cold reset BMC via IPMI power cycle",
            ],
            "affected_components": ["BMC Firmware", component, "IPMI Stack"],
        },
        "Memory": {
            "root_cause": f"DDR5 memory error detected on {component}. The memory subsystem has reported an error that may indicate DIMM degradation or memory controller issues.",
            "explanation": "The ECC error pattern shows memory failures that require immediate attention. Escalation from correctable to uncorrectable errors is a strong indicator of physical DIMM degradation.",
            "recommended_actions": [
                "Replace affected DIMM immediately if UCE detected",
                "Run memtest86+ on all memory channels",
                "Check DIMM seating and socket cleanliness",
                "Monitor CE rate — >10 CE/hour warrants DIMM replacement",
                "Review memory controller firmware for known errata",
            ],
            "affected_components": ["DDR5 DIMM", "Memory Controller", component],
        },
        "RAS": {
            "root_cause": f"RAS (Reliability, Availability, Serviceability) event detected affecting {component}. A machine check or hardware error has been reported by the platform RAS subsystem.",
            "explanation": "The RAS event indicates a hardware-level error that the platform's reliability infrastructure has detected and logged. These errors require systematic investigation of the hardware component indicated by the MCA bank.",
            "recommended_actions": [
                "Collect full MCA error logs with mcelog before any resets",
                "Identify specific hardware component from MCA bank address",
                "Replace identified failing hardware component",
                "Run platform diagnostic suite post-replacement",
                "Escalate to Intel RAS team if error pattern is novel",
            ],
            "affected_components": ["RAS Subsystem", component, "Hardware Platform"],
        },
    }

    diagnosis = mock_diagnoses.get(failure_type, mock_diagnoses["UEFI"])

    confidence = 0.55
    if similar:
        top_score = similar[0].similarity_score if similar else 0
        confidence = min(0.95, 0.45 + (top_score * 0.5) + (len(similar) * 0.03))

    if confidence >= 0.85:
        confidence_label = "High"
    elif confidence >= 0.65:
        confidence_label = "Medium"
    else:
        confidence_label = "Low"

    return {
        **state,
        "root_cause": diagnosis["root_cause"],
        "confidence": round(confidence, 2),
        "confidence_label": confidence_label,
        "affected_components": diagnosis["affected_components"],
        "explanation": diagnosis["explanation"],
        "recommended_actions": diagnosis["recommended_actions"],
        "current_step": "analyze",
        "mock_mode": True,
    }


def _mock_draft(state: AgentState) -> AgentState:
    failure_type = state.get("failure_type", "Unknown")
    component = state.get("component", "Unknown")
    platform = state.get("platform", "SPR-HBM")
    build_id = state.get("build_id", "unknown")
    root_cause = state.get("root_cause", "")
    severity = state.get("severity", "medium")
    actions = state.get("recommended_actions", [])

    title = f"[{platform}][{failure_type}] {component} failure — {severity.upper()} severity"

    actions_text = "\n".join(f"{i+1}. {a}" for i, a in enumerate(actions))

    description = f"""## Summary
{failure_type} failure detected on {component} for platform {platform}, build {build_id}.

## Root Cause
{root_cause}

## Severity
{severity.upper()}

## Steps to Reproduce
1. Run firmware validation suite on {platform} platform
2. Execute {failure_type} validation test suite
3. Observe failure in {component} component

## Affected Components
{chr(10).join(f'- {c}' for c in state.get('affected_components', [component]))}

## Recommended Fix
{actions_text}

## Additional Context
- Platform: {platform}
- Build ID: {build_id}
- Failure Type: {failure_type}
- Diagnosed by: Intel Log Analyzer v1.0 (AI-assisted, human-reviewed)

## Logs
See attached failure log for full error trace.
"""

    return {
        **state,
        "bug_report_title": title,
        "bug_report_description": description,
        "current_step": "draft",
        "mock_mode": True,
    }


def _llm_analyze(state: AgentState) -> AgentState:
    import anthropic
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    similar = state.get("similar_cases", [])
    similar_context = ""
    if similar:
        similar_context = "\n\nSIMILAR PAST FAILURES FROM KNOWLEDGE BASE:\n"
        for i, case in enumerate(similar[:3]):
            similar_context += f"\n[Case {i+1}] Similarity: {case.similarity_score:.0%}\n"
            similar_context += f"Component: {case.component} | Platform: {case.platform}\n"
            similar_context += f"Root Cause: {case.root_cause}\n"
            similar_context += f"Resolution: {case.resolution}\n"

    prompt = f"""You are an expert Intel firmware validation engineer analyzing a failure log.

FAILURE LOG:
{state['raw_log']}

PRE-CLASSIFICATION:
- Failure Type: {state.get('failure_type')}
- Component: {state.get('component')}
- Severity: {state.get('severity')}
{similar_context}

Provide a structured diagnosis in this exact JSON format:
{{
  "root_cause": "one clear sentence stating what failed and why",
  "confidence": 0.85,
  "explanation": "2-3 sentences explaining the technical reasoning",
  "affected_components": ["component1", "component2"],
  "recommended_actions": ["action1", "action2", "action3", "action4"]
}}

Be specific, technical, and actionable. Reference the similar cases if relevant."""

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=800,
        messages=[{"role": "user", "content": prompt}],
    )

    response = message.content[0].text
    try:
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
        else:
            raise ValueError("No JSON found")
    except Exception:
        data = {
            "root_cause": response[:200],
            "confidence": 0.6,
            "explanation": response,
            "affected_components": [state.get("component", "Unknown")],
            "recommended_actions": ["Review full log and consult hardware team"],
        }

    confidence = float(data.get("confidence", 0.6))
    if confidence >= 0.85:
        confidence_label = "High"
    elif confidence >= 0.65:
        confidence_label = "Medium"
    else:
        confidence_label = "Low"

    return {
        **state,
        "root_cause": data.get("root_cause", ""),
        "confidence": confidence,
        "confidence_label": confidence_label,
        "affected_components": data.get("affected_components", []),
        "explanation": data.get("explanation", ""),
        "recommended_actions": data.get("recommended_actions", []),
        "current_step": "analyze",
        "mock_mode": False,
    }


def _llm_draft(state: AgentState) -> AgentState:
    import anthropic
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    prompt = f"""You are an Intel firmware validation engineer writing a bug report.

Failure Type: {state.get('failure_type')}
Component: {state.get('component')}
Platform: {state.get('platform')}
Root Cause: {state.get('root_cause')}
Severity: {state.get('severity')}
Recommended Actions: {json.dumps(state.get('recommended_actions', []))}

Write a professional bug report with:
- TITLE: one line, format: [Platform][FailureType] Component — Severity
- DESCRIPTION: markdown format with sections: Summary, Root Cause, Steps to Reproduce, Affected Components, Recommended Fix

Respond in JSON: {{"title": "...", "description": "..."}}"""

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )

    response = message.content[0].text
    try:
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        data = json.loads(json_match.group()) if json_match else {}
    except Exception:
        data = {}

    return {
        **state,
        "bug_report_title": data.get("title", f"[{state.get('platform')}][{state.get('failure_type')}] {state.get('component')} failure"),
        "bug_report_description": data.get("description", "See attached logs."),
        "current_step": "draft",
        "mock_mode": False,
    }