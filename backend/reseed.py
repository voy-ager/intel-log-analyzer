import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rag.store import get_collection_stats, add_failure

SEED_FAILURES = [
    {
        "log_id": "seed_001",
        "log_content": """[ERROR] PCIe Gen5 x16 slot 3 enumeration timeout after 30s
LTSSM state stuck at DETECT_ACTIVE
AER uncorrectable error: COMP_TIMEOUT (bit 14)
Device: 0000:03:00.0 vendor=8086 device=0bd5 (Gaudi3 AI Accelerator)
PCIe link training failed: Gen5 speed negotiation unsuccessful
BIOS: SPR-HBM FW 2024.45.3 | BMC: 2.87.58f421a""",
        "failure_type": "PCIe", "component": "PCIe Slot 3 / Gaudi3",
        "platform": "SPR-HBM", "severity": "high",
        "root_cause": "PCIe Gen5 link training failure due to signal integrity degradation.",
        "resolution": "1. Reduce PCIe slot 3 speed to Gen4 in BIOS. 2. Apply hotfix patch 2024-PCIe-004.",
    },
    {
        "log_id": "seed_002",
        "log_content": """[FATAL] UEFI POST time regression detected
POST time: 47.3 seconds (threshold: 40.0 seconds)
DDR5 memory training extended by 9.2 seconds
Microcode version: 0x2B000590""",
        "failure_type": "UEFI", "component": "DDR5 Memory / POST",
        "platform": "SPR-HBM", "severity": "medium",
        "root_cause": "POST time regression caused by DDR5 memory training latency increase in microcode 0x2B000590.",
        "resolution": "1. Downgrade microcode to 0x2B000480. 2. Apply BIOS patch BKC-2024-MEM-012.",
    },
    {
        "log_id": "seed_003",
        "log_content": """[ERROR] BMC Redfish fan manual override rejected
PUT /redfish/v1/Chassis/1/Thermal HTTP/1.1 -> 500 Internal Server Error
Fan PID controller lock acquisition failed
BMC FW version: 2.87.58f421a""",
        "failure_type": "BMC", "component": "BMC Redfish / Fan Control",
        "platform": "SPR-HBM", "severity": "medium",
        "root_cause": "BMC fan PID controller mutex deadlock in BMC FW 2.87.58f421a.",
        "resolution": "1. Restart BMC: ipmitool mc reset cold. 2. Upgrade BMC FW to 2.88.1a.",
    },
    {
        "log_id": "seed_004",
        "log_content": """[ERROR] Boot order not persisted after cold reset
Expected: [NVMe0, PXE, USB] Actual: [PXE, NVMe0, USB]
NVRAM write verification: FAILED""",
        "failure_type": "UEFI", "component": "NVRAM / Boot Manager",
        "platform": "SPR-HBM", "severity": "medium",
        "root_cause": "BIOS NVRAM write failure during cold reset power cycle.",
        "resolution": "1. Apply BIOS patch NVRAM-FIX-2024-003. 2. Use warm reset as workaround.",
    },
    {
        "log_id": "seed_005",
        "log_content": """[ERROR] Virtual media ISO mount failed
NFS mount timeout after 3 retries
Server: 10.105.42.18, Path: /exports/validation/iso
Error: Connection timed out (errno 110)""",
        "failure_type": "BMC", "component": "Virtual Media / NFS",
        "platform": "SPR-HBM", "severity": "low",
        "root_cause": "NFS server overload causing mount timeouts.",
        "resolution": "1. Use HTTP-based ISO mounting. 2. Schedule during off-peak hours.",
    },
    {
        "log_id": "seed_006",
        "log_content": """[CRITICAL] Kernel oops on NVMe surprise removal
BUG: unable to handle kernel paging request
IP: nvme_remove_dead_ctrl+0x8f/0x120
Call Trace: nvme_remove_dead_ctrl_work""",
        "failure_type": "RAS", "component": "NVMe / PCIe Hotplug",
        "platform": "SPR-HBM", "severity": "critical",
        "root_cause": "Kernel panic on NVMe surprise removal. Fixed in kernel 5.15.0-94.",
        "resolution": "1. Apply kernel hotfix 2024-11-KP-004. 2. Upgrade kernel to 5.15.0-94.",
    },
    {
        "log_id": "seed_007",
        "log_content": """[ERROR] SSL certificate chain validation failed
BMC TLS handshake error
Error: X509_V_ERR_UNABLE_TO_GET_ISSUER_CERT_LOCALLY
CA cert expiry: 2024-12-01""",
        "failure_type": "BMC", "component": "BMC TLS / Certificate",
        "platform": "SPR-HBM", "severity": "high",
        "root_cause": "Intel Internal CA G3 certificate approaching expiry.",
        "resolution": "1. Update /etc/ssl/certs/intel-ca.pem. 2. Run update-ca-certificates.",
    },
    {
        "log_id": "seed_008",
        "log_content": """[ERROR] PCIe AER uncorrectable error DPC triggered
pcieport 0000:00:1c.3: DPC: containment event
AER: Multiple Corrected errors received
DPC trigger: ERR_FATAL""",
        "failure_type": "PCIe", "component": "PCIe AER / DPC",
        "platform": "ICX-SP", "severity": "high",
        "root_cause": "PCIe DPC triggered by fatal AER error. Deteriorating PCIe lane.",
        "resolution": "1. Check PCIe slot physical connection. 2. Run PCIe lane margining test.",
    },
    {
        "log_id": "seed_009",
        "log_content": """[ERROR] Memory ECC uncorrectable error
EDAC MC0: 1 UE on mc#0csrow#2channel#0
DIMM location: CPU0_DIMM_A2
Previous correctable errors on same DIMM: 47""",
        "failure_type": "Memory", "component": "DDR5 ECC / DIMM",
        "platform": "SPR-HBM", "severity": "critical",
        "root_cause": "DDR5 DIMM physical degradation after 47 correctable errors escalated to UCE.",
        "resolution": "1. Replace DIMM CPU0_DIMM_A2 immediately. 2. RMA with error logs.",
    },
    {
        "log_id": "seed_010",
        "log_content": """[ERROR] IPMI SEL full - events lost
SEL is 100% full (512/512 entries)
SEL overflow policy: drop-oldest
Missing events window: unknown""",
        "failure_type": "BMC", "component": "IPMI SEL / Event Logging",
        "platform": "ICX-SP", "severity": "medium",
        "root_cause": "IPMI SEL reached 100% capacity, causing event loss.",
        "resolution": "1. ipmitool sel clear after backup. 2. Set up automated SEL collection.",
    },
    {
        "log_id": "seed_011",
        "log_content": """[ERROR] Secure Boot verification failure
UEFI Secure Boot: signature verification failed
Image: shimx64.efi
Error: 0x1A (Security Violation)
DBX updated 2024-10-01 revocation list v78""",
        "failure_type": "UEFI", "component": "Secure Boot / Shim",
        "platform": "SPR-HBM", "severity": "high",
        "root_cause": "DBX revocation list v78 revoked shim 15.7 certificate.",
        "resolution": "1. Update shim to 15.8+. 2. Re-enroll in MOK if custom signing.",
    },
    {
        "log_id": "seed_012",
        "log_content": """[ERROR] Thermal shutdown imminent
CPU Package Temp: 94C (critical threshold: 95C)
Throttling active: P-state forced to P8
Fan speed: 100% (6200 RPM)
Ambient temp: 38C""",
        "failure_type": "Thermal", "component": "CPU Thermal / Cooling",
        "platform": "SPR-HBM", "severity": "critical",
        "root_cause": "CPU approaching thermal shutdown. High ambient temp + degraded thermal paste.",
        "resolution": "1. Stop workload. 2. Fix rack ambient cooling. 3. Reapply thermal paste.",
    },
    {
        "log_id": "seed_013",
        "log_content": """[ERROR] UEFI variable store corruption
Variable: BootOrder checksum mismatch
stored: 0x4A2F, computed: 0x4A31
Recovery: loading factory defaults""",
        "failure_type": "UEFI", "component": "NVRAM / Variable Store",
        "platform": "SPR-HBM", "severity": "high",
        "root_cause": "UEFI NVRAM variable store corruption with checksum mismatch.",
        "resolution": "1. Reflash BIOS NVRAM with FPT tool. 2. Check flash memory health.",
    },
    {
        "log_id": "seed_014",
        "log_content": """[ERROR] RAS MCERR assert detected
Machine Check Error: MCERR on socket 0
MCA Bank 5 (IMC0): UC=1 EN=1 PCC=1
Error type: Memory controller read error""",
        "failure_type": "RAS", "component": "RAS MCA / Memory Controller",
        "platform": "ICX-SP", "severity": "critical",
        "root_cause": "MCA uncorrectable error in IMC0, PCC bit set — processor context corrupted.",
        "resolution": "1. Replace DIMM B1. 2. Collect MCA logs with mcelog before reset.",
    },
    {
        "log_id": "seed_015",
        "log_content": """[ERROR] BIOS firmware update hash mismatch
FW update: SPR_BIOS_2024.48.0.bin
Expected SHA256: 3a7f9c2e1b...
Computed SHA256: 3a7f9c2e1c...
Attempt: 3/3 all failed""",
        "failure_type": "UEFI", "component": "BIOS Update / Firmware Integrity",
        "platform": "SPR-HBM", "severity": "medium",
        "root_cause": "BIOS firmware package hash mismatch indicating download corruption.",
        "resolution": "1. Re-download firmware. 2. Verify SHA256 before flashing.",
    },
    {
        "log_id": "seed_016",
        "log_content": """[ERROR] SR-IOV VF creation failed
echo 16 > sriov_numvfs -> Error: -ENOSPC
IOMMU group 47 shared with 3 other devices""",
        "failure_type": "PCIe", "component": "SR-IOV / IOMMU",
        "platform": "ICX-SP", "severity": "medium",
        "root_cause": "IOMMU group shared with other devices exhausting address space for VF allocation.",
        "resolution": "1. Enable ACS in BIOS to isolate PCIe devices. 2. Move NIC to dedicated slot.",
    },
    {
        "log_id": "seed_017",
        "log_content": """[ERROR] Power supply redundancy lost
PSU2 output: 11.4V (expected 12.0V)
BMC alert: PSU_REDUNDANCY_LOST
Last PSU2 event: AC_IN_LOST 3 days ago""",
        "failure_type": "Thermal", "component": "PSU / Power Redundancy",
        "platform": "SPR-HBM", "severity": "high",
        "root_cause": "PSU2 output voltage degraded after AC_IN_LOST event — internal damage.",
        "resolution": "1. RMA PSU2 immediately. 2. Reduce load below 600W until replacement.",
    },
    {
        "log_id": "seed_018",
        "log_content": """[ERROR] UEFI Shell script timeout
MemTest.efi -v -l 3 full memory test
Timeout: 3600 seconds
Progress at timeout: 23%
Memory capacity: 1TB DDR5""",
        "failure_type": "UEFI", "component": "UEFI Shell / Memory Test",
        "platform": "SPR-HBM", "severity": "low",
        "root_cause": "Timeout too short for 1TB DDR5 full level-3 memory test.",
        "resolution": "1. Increase Shell Timeout to 14400 for 1TB. 2. Use OS-level memtest86+.",
    },
    {
        "log_id": "seed_019",
        "log_content": """[ERROR] Gaudi3 not recognized post-firmware update
habanalabs: Failed to load firmware err=-110
Firmware: gaudi3-boot-fit.itb version 1.16.0
Updated from 1.14.2
hl-smi: No devices found""",
        "failure_type": "PCIe", "component": "Gaudi3 / HabanaLabs Driver",
        "platform": "SPR-HBM", "severity": "high",
        "root_cause": "Gaudi3 firmware 1.16.0 incompatible with habanalabs driver 1.16.0.",
        "resolution": "1. Rollback firmware: hl-fw-loader --restore. 2. Update driver to 1.17.0.",
    },
    {
        "log_id": "seed_020",
        "log_content": """[ERROR] ACPI DSDT validation error
ACPI Error: _SB.PC00.RP01._PRT Namespace lookup failure AE_NOT_FOUND
PCIe hotplug: non-functional""",
        "failure_type": "UEFI", "component": "ACPI / PCIe Hotplug",
        "platform": "SPR-HBM", "severity": "medium",
        "root_cause": "ACPI DSDT _PRT method references non-existent namespace object.",
        "resolution": "1. Apply BIOS update with corrected DSDT. 2. Override DSDT via kernel.",
    },
]


if __name__ == "__main__":
    print(f"Seeding {len(SEED_FAILURES)} failures...")
    for i, f in enumerate(SEED_FAILURES):
        add_failure(**f)
        print(f"  [{i+1}/{len(SEED_FAILURES)}] {f['log_id']} — {f['component']}")
    stats = get_collection_stats()
    print(f"\nDone. Total entries: {stats['total_entries']}")