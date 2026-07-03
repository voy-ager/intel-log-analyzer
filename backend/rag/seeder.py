import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from backend.rag.store import add_failure, get_collection_stats

SEED_FAILURES = [
    {
        "log_id": "seed_001",
        "log_content": """[ERROR] PCIe Gen5 x16 slot 3 enumeration timeout after 30s
LTSSM state stuck at DETECT_ACTIVE
AER uncorrectable error: COMP_TIMEOUT (bit 14)
Device: 0000:03:00.0 vendor=8086 device=0bd5 (Gaudi3 AI Accelerator)
PCIe link training failed: Gen5 speed negotiation unsuccessful
BIOS: SPR-HBM FW 2024.45.3 | BMC: 2.87.58f421a
dmesg: pcieport 0000:00:1c.0: AER: Uncorrectable (Non-Fatal) error received""",
        "failure_type": "PCIe",
        "component": "PCIe Slot 3 / Gaudi3",
        "platform": "SPR-HBM",
        "severity": "high",
        "root_cause": "PCIe Gen5 link training failure due to signal integrity degradation at high speed. The LTSSM state machine cannot complete training past DETECT_ACTIVE, indicating the receiver is not responding to training sequences.",
        "resolution": "1. Reduce PCIe slot 3 speed to Gen4 in BIOS. 2. Apply hotfix patch 2024-PCIe-004. 3. Check physical slot for debris or bent pins. 4. Replace Gaudi3 card if issue persists after firmware update.",
    },
    {
        "log_id": "seed_002",
        "log_content": """[FATAL] UEFI POST time regression detected
POST time: 47.3 seconds (threshold: 40.0 seconds)
Previous POST time: 38.1 seconds (build 2024.45.3)
DDR5 memory training extended by 9.2 seconds
DIMM slots affected: A0, A1, B0, B1 (64GB DDR5-4800)
Microcode version: 0x2B000590
Memory training log: rank-to-rank crosstalk detected on channel B""",
        "failure_type": "UEFI",
        "component": "DDR5 Memory / POST",
        "platform": "SPR-HBM",
        "severity": "medium",
        "root_cause": "POST time regression caused by DDR5 memory training latency increase in microcode 0x2B000590. Rank-to-rank crosstalk on memory channel B forces extended training cycles.",
        "resolution": "1. Downgrade microcode to 0x2B000480. 2. Disable rank interleaving on channel B temporarily. 3. File bug against microcode team with training logs. 4. Apply BIOS patch BKC-2024-MEM-012.",
    },
    {
        "log_id": "seed_003",
        "log_content": """[ERROR] BMC Redfish fan manual override rejected
PUT /redfish/v1/Chassis/1/Thermal HTTP/1.1 -> 500 Internal Server Error
Response: {"error": {"code": "InternalError", "message": "Fan PID controller lock acquisition failed"}}
BMC FW version: 2.87.58f421a
Fan zone: Zone_CPU (fans 1-4)
Previous successful override: 2024-11-10 14:23:11
Syslog: bmcd[1247]: PID controller mutex timeout after 5000ms""",
        "failure_type": "BMC",
        "component": "BMC Redfish / Fan Control",
        "platform": "SPR-HBM",
        "severity": "medium",
        "root_cause": "BMC fan PID controller mutex deadlock. The PID control loop is holding a mutex that blocks Redfish API override requests. Caused by a race condition in BMC FW 2.87.58f421a.",
        "resolution": "1. Restart BMC daemon: ipmitool mc reset cold. 2. Upgrade BMC FW to 2.88.1a (includes mutex fix). 3. If urgent, power cycle the BMC via IPMI. 4. File bug BMC-2024-FAN-007 against BMC firmware team.",
    },
    {
        "log_id": "seed_004",
        "log_content": """[ERROR] Boot order not persisted after cold reset
Expected boot order: [NVMe0, PXE, USB]
Actual boot order after reset: [PXE, NVMe0, USB]
NVRAM write verification: FAILED
BIOS version: SPR-HBM 2024.47.1
Cold reset count: 3 (all reproduce)
Warm reset: boot order preserved (does not reproduce)
NVRAM region: 0xFFF00000-0xFFF7FFFF""",
        "failure_type": "UEFI",
        "component": "NVRAM / Boot Manager",
        "platform": "SPR-HBM",
        "severity": "medium",
        "root_cause": "BIOS NVRAM write failure during cold reset power cycle. The NVRAM region is not being properly flushed before power loss on cold reset, causing boot order revert to defaults. Warm reset works because NVRAM flush completes before restart.",
        "resolution": "1. Apply BIOS patch NVRAM-FIX-2024-003. 2. Workaround: use warm reset instead of cold. 3. Check NVRAM voltage rail stability during cold reset. 4. Escalate to BIOS team with NVRAM write traces.",
    },
    {
        "log_id": "seed_005",
        "log_content": """[ERROR] Virtual media ISO mount failed
NFS mount timeout after 3 retries
Server: 10.105.42.18, Path: /exports/validation/iso/spr_test.iso
Error: Connection timed out (errno 110)
Network connectivity: confirmed (ping OK, iperf OK)
BMC Redfish: POST /redfish/v1/Managers/1/VirtualMedia/CD/Actions/VirtualMedia.InsertMedia
HTTP Response: 503 Service Unavailable
NFS server load: unknown (no monitoring access)""",
        "failure_type": "BMC",
        "component": "Virtual Media / NFS",
        "platform": "SPR-HBM",
        "severity": "low",
        "root_cause": "NFS server overload causing mount timeouts. The server at 10.105.42.18 is responding to ping but rejecting NFS connections under load. BMC virtual media relies on NFS mount which fails silently.",
        "resolution": "1. Check NFS server load and active connections. 2. Use HTTP-based ISO mounting instead of NFS. 3. Copy ISO to local BMC storage if available. 4. Schedule validation during off-peak NFS hours.",
    },
    {
        "log_id": "seed_006",
        "log_content": """[CRITICAL] Kernel oops on NVMe surprise removal
BUG: unable to handle kernel paging request at ffffc90003a2b000
IP: nvme_remove_dead_ctrl+0x8f/0x120
PGD 0 P4D 0
Oops: 0000 [#1] SMP NOPTI
CPU: 4 PID: 1847 Comm: kworker/4:2
Call Trace: nvme_remove_dead_ctrl_work+0x18/0x30
           process_one_work+0x1b2/0x3d0
Kernel: 5.15.0-91-generic
NVMe device: /dev/nvme0 (Samsung PM9A3 3.84TB)""",
        "failure_type": "RAS",
        "component": "NVMe / PCIe Hotplug",
        "platform": "SPR-HBM",
        "severity": "critical",
        "root_cause": "Kernel panic triggered by NVMe surprise removal during active I/O. The nvme_remove_dead_ctrl function dereferences a NULL pointer when the device disappears mid-operation. Known kernel bug fixed in 5.15.0-94.",
        "resolution": "1. Apply kernel hotfix patch 2024-11-KP-004. 2. Upgrade kernel to 5.15.0-94 or later. 3. Disable hotplug testing until kernel is patched. 4. Use graceful NVMe removal sequence instead of surprise removal.",
    },
    {
        "log_id": "seed_007",
        "log_content": """[ERROR] SSL certificate chain validation failed
BMC TLS handshake error during Redfish session
Error: X509_V_ERR_UNABLE_TO_GET_ISSUER_CERT_LOCALLY (20)
Certificate CN: bmc-spr-hbm-rack42.intel.com
Issuer: Intel Internal CA G3
Local trust store: /etc/ssl/certs/intel-ca.pem
OpenSSL version: 3.0.2
Last successful connection: 2024-11-08
CA cert expiry: 2024-12-01 (expires in 23 days)""",
        "failure_type": "BMC",
        "component": "BMC TLS / Certificate",
        "platform": "SPR-HBM",
        "severity": "high",
        "root_cause": "Intel Internal CA G3 certificate approaching expiry. The local trust store has not been updated with the renewed CA certificate, causing chain validation failures.",
        "resolution": "1. Update /etc/ssl/certs/intel-ca.pem with renewed CA cert. 2. Run: update-ca-certificates. 3. Restart BMC Redfish service. 4. Set calendar reminder for CA renewal 60 days before expiry.",
    },
    {
        "log_id": "seed_008",
        "log_content": """[ERROR] PCIe AER uncorrectable error - DPC triggered
pcieport 0000:00:1c.3: DPC: containment event, status:0x1f05 source_id:0x00e8
pcieport 0000:00:1c.3: DPC: unmasked uncorrectable error detected
nvme 0000:e1:00.0: frozen state error detected, reset controller
AER: Multiple Corrected errors received
Slot: PCIe x4 slot 7 (NVMe 2)
DPC trigger: ERR_FATAL
Recovery: DPC recovery sequence initiated""",
        "failure_type": "PCIe",
        "component": "PCIe AER / DPC / NVMe",
        "platform": "ICX-SP",
        "severity": "high",
        "root_cause": "PCIe Downstream Port Containment (DPC) triggered by fatal AER error on NVMe slot 7. Multiple corrected errors preceded the fatal event, indicating a deteriorating PCIe lane. The NVMe controller entered frozen state.",
        "resolution": "1. Check PCIe slot 7 physical connection. 2. Run PCIe lane margining test. 3. Replace NVMe if lane margining shows degradation below threshold. 4. Enable AER logging and monitor for error escalation pattern.",
    },
    {
        "log_id": "seed_009",
        "log_content": """[ERROR] Memory ECC uncorrectable error
EDAC MC0: 1 UE on mc#0csrow#2channel#0 (csrow:2 channel:0 page:0x12ab3 offset:0x40 grain:8)
DIMM location: CPU0_DIMM_A2 (slot 2, channel 0)
Error address: 0x0000012ab30040
ECC syndrome: 0x4a21
Previous correctable errors on same DIMM: 47 (last 24h)
Memory: 32GB DDR5 Samsung M321R4GA3BB6-CQKOL
Platform: SPR-HBM Build 2024.46.2""",
        "failure_type": "Memory",
        "component": "DDR5 ECC / DIMM",
        "platform": "SPR-HBM",
        "severity": "critical",
        "root_cause": "DDR5 DIMM in slot CPU0_DIMM_A2 has developed an uncorrectable ECC error after 47 correctable errors in 24 hours. The escalation from CE to UCE indicates physical DIMM degradation — the memory cell can no longer be corrected.",
        "resolution": "1. Immediately replace DIMM CPU0_DIMM_A2. 2. RMA Samsung M321R4GA3BB6-CQKOL with error logs. 3. Run memtest86+ on replacement DIMM before installation. 4. Monitor neighboring DIMMs for elevated CE rates.",
    },
    {
        "log_id": "seed_010",
        "log_content": """[ERROR] IPMI SEL full - events lost
ipmitool sel list: SEL is 100% full (512/512 entries)
Oldest entry: 2024-10-15 (32 days ago)
Critical events in last 24h: 23
SEL overflow policy: drop-oldest
Missing events window: unknown
Platform: ICX-SP | BMC FW: 2.85.3c
Monitoring alert: SEL_FULL fired at 03:15 UTC""",
        "failure_type": "BMC",
        "component": "IPMI SEL / Event Logging",
        "platform": "ICX-SP",
        "severity": "medium",
        "root_cause": "IPMI System Event Log reached 100% capacity, causing event loss with drop-oldest policy. 32 days of uncollected events filled the 512-entry SEL buffer. Critical events from the overflow window are unrecoverable.",
        "resolution": "1. Immediately: ipmitool sel clear (after backing up: ipmitool sel list > sel_backup.txt). 2. Set up automated SEL collection every 24h via cron. 3. Change overflow policy to stop-logging for critical systems. 4. Configure SEL full alert at 80% capacity.",
    },
    {
        "log_id": "seed_011",
        "log_content": """[ERROR] Secure Boot verification failure
UEFI Secure Boot: signature verification failed
Image: \\EFI\\redhat\\shimx64.efi
Error: 0x1A (Security Violation)
DB keys: Microsoft UEFI CA 2011, Intel Platform Key 2023
DBX: updated 2024-10-01 (revocation list v78)
Shim version: 15.7 (signed 2023-08-14)
MOK: not enrolled
Previous boot: successful (2024-11-10)""",
        "failure_type": "UEFI",
        "component": "Secure Boot / Shim",
        "platform": "SPR-HBM",
        "severity": "high",
        "root_cause": "Secure Boot failure after DBX revocation list update v78 (2024-10-01) revoked the certificate used to sign shim 15.7. The installed shim version is now on the revocation list and cannot boot.",
        "resolution": "1. Boot in Secure Boot disabled mode temporarily. 2. Update shim to version 15.8 or later (not revoked). 3. Enroll updated shim in MOK if using custom signing. 4. Check RHEL security advisory for shim update package.",
    },
    {
        "log_id": "seed_012",
        "log_content": """[ERROR] Thermal shutdown imminent - CPU package temperature critical
CPU Package Temp: 94°C (critical threshold: 95°C)
Throttling active: P-state forced to P8 (800MHz)
Fan speed: 100% (6200 RPM) - fans responding normally
Ambient temp: 38°C (rack inlet)
TDP: 350W (SPR-HBM at full load)
Workload: stress-ng --cpu 64 --vm 4 --vm-bytes 80%
Thermal paste: applied 6 months ago""",
        "failure_type": "Thermal",
        "component": "CPU Thermal / Cooling",
        "platform": "SPR-HBM",
        "severity": "critical",
        "root_cause": "CPU approaching thermal shutdown under full stress load with 38°C ambient temperature. The combination of high ambient temp and potentially degraded thermal paste is pushing the CPU to its critical threshold despite fans at 100%.",
        "resolution": "1. Stop stress test immediately. 2. Check rack ambient cooling - 38°C is above recommended 27°C. 3. Reapply thermal paste (6 months under stress load is borderline). 4. Reduce workload TDP or add rack cooling. 5. Set thermal alert at 85°C for early warning.",
    },
    {
        "log_id": "seed_013",
        "log_content": """[ERROR] UEFI variable store corruption detected
Variable: BootOrder (GUID: 8BE4DF61-93CA-11D2-AA0D-00E098032B8C)
NVRAM error: checksum mismatch (stored: 0x4A2F, computed: 0x4A31)
Affected variables: BootOrder, Boot0001, Boot0002
Variable store: corrupted region 0x48000-0x4C000
Recovery: loading factory defaults
BIOS: SPR-HBM 2024.47.1 | Flash: Winbond W25Q256JV""",
        "failure_type": "UEFI",
        "component": "NVRAM / Variable Store",
        "platform": "SPR-HBM",
        "severity": "high",
        "root_cause": "UEFI NVRAM variable store corruption with checksum mismatch. The BootOrder variable and associated entries are corrupted, forcing factory default load. Likely caused by power loss during NVRAM write or flash memory wear.",
        "resolution": "1. Export current working config before any changes. 2. Reflash BIOS NVRAM region using FPT tool. 3. Check flash memory health (write cycles). 3. Apply NVRAM write protection in BIOS settings. 4. Investigate power stability during last BIOS update.",
    },
    {
        "log_id": "seed_014",
        "log_content": """[ERROR] RAS MCERR assert detected
Machine Check Error: MCERR signal asserted on socket 0
MCA Bank 5 (IMC0): 0xBD80000000000E0F
Status: UC=1 EN=1 PCC=1 S=0 AR=0
Address: 0x000000047A301800
MISC: 0x0000000000000086
Error type: Memory controller read error
Affected: Channel 2, DIMM slot B1
System action: IERR asserted, forced reset""",
        "failure_type": "RAS",
        "component": "RAS MCA / Memory Controller",
        "platform": "ICX-SP",
        "severity": "critical",
        "root_cause": "Machine Check Architecture (MCA) uncorrectable error in IMC0 memory controller, bank 5. The PCC bit indicates processor context was corrupted, forcing a system reset. The error address points to a specific DIMM location indicating hardware failure.",
        "resolution": "1. Replace DIMM in slot B1 on socket 0. 2. Collect MCA error logs with mcelog before reset. 3. Run offline memory diagnostics on replacement. 4. Check memory controller firmware for known errata. 5. Escalate to Intel RAS team if error recurs after DIMM replacement.",
    },
    {
        "log_id": "seed_015",
        "log_content": """[ERROR] BIOS firmware update verification failed
FW update package: SPR_BIOS_2024.48.0.bin
Signature verification: FAILED
Expected hash (SHA256): 3a7f9c2e1b...
Computed hash: 3a7f9c2e1c...
Download source: https://firmware.intel.com/spr/bios/
File size: 32,456,192 bytes (expected: 32,456,192 bytes)
Attempt: 3/3 (all failed)
BMC flash controller: ready""",
        "failure_type": "UEFI",
        "component": "BIOS Update / Firmware Integrity",
        "platform": "SPR-HBM",
        "severity": "medium",
        "root_cause": "BIOS firmware update package hash mismatch indicating file corruption during download. The file size matches but hash differs by one bit in the last byte, suggesting network corruption or storage bit flip during download.",
        "resolution": "1. Re-download firmware package from official Intel source. 2. Verify SHA256 hash before flashing: Get-FileHash SPR_BIOS_2024.48.0.bin. 3. Use wired network connection for firmware downloads. 4. If hash still mismatches, contact Intel support — possible corrupted release.",
    },
    {
        "log_id": "seed_016",
        "log_content": """[ERROR] SR-IOV Virtual Function creation failed
echo 16 > /sys/bus/pci/devices/0000:af:00.0/sriov_numvfs
Error: -ENOSPC (no space left on device)
Physical Function: 0000:af:00.0 (Intel E810 100GbE)
Requested VFs: 16, Max supported: 64
Current VFs allocated: 0
IOMMU: enabled (VT-d)
IOMMU group: 47 (shared with 3 other devices)
Kernel: 5.15.0-91-generic""",
        "failure_type": "PCIe",
        "component": "SR-IOV / IOMMU",
        "platform": "ICX-SP",
        "severity": "medium",
        "root_cause": "SR-IOV VF creation fails with ENOSPC despite 0 current VFs. The IOMMU group 47 is shared with 3 other devices, exhausting IOMMU address space required for VF isolation. Shared IOMMU groups prevent proper VF allocation.",
        "resolution": "1. Enable ACS (Access Control Services) in BIOS to isolate PCIe devices into separate IOMMU groups. 2. Move E810 to a slot with dedicated IOMMU group. 3. Alternatively: use vfio-pci with relaxed IOMMU group isolation (security tradeoff). 4. Check Intel E810 driver version for IOMMU fixes.",
    },
    {
        "log_id": "seed_017",
        "log_content": """[ERROR] Power supply redundancy lost
PSU1: ONLINE (1200W, 98% efficiency)
PSU2: FAULT - output voltage out of range
PSU2 output: 11.4V (expected: 12.0V ± 2%)
PSU2 temperature: 67°C (threshold: 70°C)
BMC alert: PSU_REDUNDANCY_LOST
System load: 780W (65% of PSU1 capacity)
PSU2 model: Delta Electronics DPS-1200FB A
Last PSU2 event: AC_IN_LOST 3 days ago""",
        "failure_type": "Thermal",
        "component": "PSU / Power Redundancy",
        "platform": "SPR-HBM",
        "severity": "high",
        "root_cause": "PSU2 output voltage degraded to 11.4V (5% below nominal) after an AC input loss event 3 days ago. The PSU did not fully recover from the AC_IN_LOST event, indicating internal component damage. System is now running without redundancy.",
        "resolution": "1. RMA PSU2 immediately - do not attempt repair. 2. System can continue at reduced capacity on PSU1 (780W < 1200W max). 3. Reduce system load to below 600W until PSU2 replacement arrives. 4. Set BMC alert for PSU1 load >80%.",
    },
    {
        "log_id": "seed_018",
        "log_content": """[ERROR] UEFI Shell script execution timeout
UEFI Shell script: startup.nsh
Command: MemTest.efi -v -l 3 (full memory test)
Timeout: 3600 seconds (1 hour limit)
Progress at timeout: 23% (channel A complete, channel B in progress)
Memory capacity: 1TB DDR5 (16x 64GB DIMMs)
BIOS setting: Shell Timeout = 3600
Previous successful run time: N/A (first run on this config)""",
        "failure_type": "UEFI",
        "component": "UEFI Shell / Memory Test",
        "platform": "SPR-HBM",
        "severity": "low",
        "root_cause": "UEFI memory test timeout is not a failure — the test is working correctly but 1TB DDR5 requires significantly more than 1 hour for a full level-3 memory test. The timeout was set for smaller memory configurations.",
        "resolution": "1. Increase Shell Timeout to 14400 (4 hours) for 1TB configs. 2. Use targeted memory test (specific DIMM slots) instead of full scan. 3. Run OS-level memtest86+ which has no timeout constraint. 4. For CI/CD: use level-1 quick test in UEFI, full test offline.",
    },
    {
        "log_id": "seed_019",
        "log_content": """[ERROR] Intel Gaudi3 accelerator not recognized post-firmware update
lspci: 0000:e1:00.0 Processing accelerators: Intel Corporation Gaudi3 AI Training Accelerator (rev 01)
Driver: habanalabs (version 1.16.0)
dmesg: habanalabs 0000:e1:00.0: Failed to load firmware, err=-110
Firmware file: /lib/firmware/habanalabs/gaudi3/gaudi3-boot-fit.itb
Firmware version attempted: 1.16.0 (updated from 1.14.2)
hl-smi: No devices found""",
        "failure_type": "PCIe",
        "component": "Gaudi3 / HabanaLabs Driver",
        "platform": "SPR-HBM",
        "severity": "high",
        "root_cause": "Gaudi3 firmware version 1.16.0 incompatible with habanalabs driver 1.16.0 after update. The firmware load fails with timeout (-110) indicating the card is not responding to the new firmware image format. Version mismatch between driver and firmware.",
        "resolution": "1. Rollback Gaudi3 firmware to 1.14.2: hl-fw-loader --restore. 2. Check habanalabs driver release notes for required firmware version. 3. Update driver to 1.17.0 which supports firmware 1.16.0. 4. Follow Gaudi3 firmware update procedure: driver first, then firmware.",
    },
    {
        "log_id": "seed_020",
        "log_content": """[ERROR] ACPI DSDT table validation error
ACPI: DSDT 0x000000007FB45000 011A94 (v02 INTEL  SPR_HBM  00000001 INTL 20220331)
ACPI Error: [_SB.PC00.RP01._PRT] Namespace lookup failure, AE_NOT_FOUND
ACPI Error: Method parse/execution failed \\_SB.PC00.RP01._PRT, AE_NOT_FOUND
ACPI: Interpreter enabled
OS reports: 4 ACPI errors during table load
PCIe hotplug: non-functional (dependent on _PRT method)
Kernel: 5.15.0-91 | ACPI: 20220331""",
        "failure_type": "UEFI",
        "component": "ACPI / PCIe Hotplug",
        "platform": "SPR-HBM",
        "severity": "medium",
        "root_cause": "ACPI DSDT table contains a broken _PRT (PCI Routing Table) method for PCIe root port RP01. The namespace reference AE_NOT_FOUND means the DSDT references an object that doesn't exist in the ACPI namespace, disabling PCIe interrupt routing and hotplug.",
        "resolution": "1. Apply BIOS update with corrected DSDT table. 2. Workaround: override DSDT with corrected table via kernel parameter acpi_override. 3. Report to BIOS team with DSDT dump: acpidump > acpi.dump. 4. Disable ACPI hotplug if not needed: pciehp.pciehp_force=0.",
    },
]


def seed_knowledge_base():
    print(f"Seeding knowledge base with {len(SEED_FAILURES)} Intel firmware failure cases...")
    for i, failure in enumerate(SEED_FAILURES):
        add_failure(**failure)
        print(f"  [{i+1}/{len(SEED_FAILURES)}] Added: {failure['log_id']} — {failure['component']}")
    stats = get_collection_stats()
    print(f"\nKnowledge base ready: {stats['total_entries']} entries in ChromaDB")


if __name__ == "__main__":
    seed_knowledge_base()