import os
import shutil
from typing import Tuple, List

from logging_utils import ActionLogger
from powershell_utils import run_powershell


# ---------- SYSTEM INFO (DEEP) ----------

def collect_system_info(logger: ActionLogger) -> Tuple[bool, str]:
    """
    Collect rich system diagnostics using PowerShell.
    """
    ps_script = r"""
$sys = Get-CimInstance Win32_ComputerSystem
$os  = Get-CimInstance Win32_OperatingSystem
$bios = Get-CimInstance Win32_BIOS
$cpu = Get-CimInstance Win32_Processor
$disks = Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3"
$startup = Get-CimInstance Win32_StartupCommand -ErrorAction SilentlyContinue
$usb = Get-PnpDevice -Class USB -ErrorAction SilentlyContinue
$events = Get-WinEvent -LogName System -MaxEvents 30 -ErrorAction SilentlyContinue

Write-Output "===== BASIC SYSTEM INFO ====="
Write-Output "Computer Name : $($env:COMPUTERNAME)"
Write-Output "User Name     : $($env:USERNAME)"
Write-Output "Domain/Workgroup: $($sys.Domain)"
Write-Output "Manufacturer  : $($sys.Manufacturer)"
Write-Output "Model         : $($sys.Model)"
Write-Output "Serial Number : $($bios.SerialNumber)"
Write-Output "CPU           : $($cpu.Name)"
Write-Output ("Total RAM (GB): {0:N2}" -f ($sys.TotalPhysicalMemory / 1GB))
Write-Output "OS            : $($os.Caption) $($os.Version)"
Write-Output ""

Write-Output "===== DISK USAGE (Fixed Drives) ====="
foreach ($d in $disks) {
  $freeGB = [math]::Round($d.FreeSpace/1GB,2)
  $sizeGB = [math]::Round($d.Size/1GB,2)
  Write-Output ("Drive {0}: Used {1} GB / {2} GB (Free {3} GB)" -f $d.DeviceID, ($sizeGB - $freeGB), $sizeGB, $freeGB)
}
Write-Output ""

Write-Output "===== USB DEVICES (Current) ====="
if ($usb) {
  $usb | Sort-Object FriendlyName | ForEach-Object {
    Write-Output ("[{0}] {1} - {2}" -f $_.Status, $_.FriendlyName, $_.InstanceId)
  }
} else {
  Write-Output "No USB info available."
}
Write-Output ""

Write-Output "===== STARTUP APPLICATIONS ====="
if ($startup) {
  foreach ($s in $startup) {
    Write-Output ("Name: {0}" -f $s.Name)
    Write-Output ("Command: {0}" -f $s.Command)
    Write-Output ("Location: {0}" -f $s.Location)
    Write-Output "----------------------------------------"
  }
  Write-Output ("Total startup entries found (all users / all locations): {0}" -f $startup.Count)
} else {
  Write-Output "No startup info (or access denied)."
}
Write-Output ""

Write-Output "===== STARTUP ENABLED/DISABLED (StartupApproved) ====="
$enabledCount = 0
$disabledCount = 0
$unknownCount = 0

$paths = @(
  'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run',
  'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run'
)

foreach ($path in $paths) {
  if (Test-Path $path) {
    $props = Get-ItemProperty -Path $path
    foreach ($prop in $props.PSObject.Properties) {
      if ($prop.Name -in 'PSPath','PSParentPath','PSChildName','PSDrive','PSProvider') { continue }
      $data = $prop.Value
      if ($data -and $data.Length -gt 0) {
        # Convention: first byte = 0x02 => Enabled, 0x03 => Disabled
        if ($data[0] -eq 2) {
          $enabledCount++
        } elseif ($data[0] -eq 3) {
          $disabledCount++
        } else {
          $unknownCount++
        }
      } else {
        $unknownCount++
      }
    }
  }
}

Write-Output ("Approx. enabled startup apps: {0}" -f $enabledCount)
Write-Output ("Approx. disabled startup apps: {0}" -f $disabledCount)
Write-Output ("Other/unknown entries: {0}" -f $unknownCount)
Write-Output ""

Write-Output "===== RECENT SYSTEM EVENTS (System log, last 30) ====="
if ($events) {
  foreach ($e in $events) {
    Write-Output ("[{0}] ID {1} {2}" -f $e.TimeCreated, $e.Id, $e.LevelDisplayName)
    Write-Output ($e.Message)
    Write-Output "----------------------------------------"
  }
} else {
  Write-Output "No events (or access denied)."
}
"""
    success, output = run_powershell(ps_script)
    logger.log("Collect System Info", success, "Collected full system diagnostics.")
    return success, output


# ---------- QUICK ACTIONS ----------

def flush_dns(logger: ActionLogger) -> Tuple[bool, str]:
    success, output = run_powershell("ipconfig /flushdns")
    logger.log("Flush DNS", success, output)
    return success, output


def reset_wifi_adapter(logger: ActionLogger) -> Tuple[bool, str]:
    ps = r"""
$adapters = Get-NetAdapter -Name "Wi-Fi","WLAN" -ErrorAction SilentlyContinue
if ($adapters) {
    $adapters | Restart-NetAdapter -Confirm:$false

    # Get unique adapter names
    $names = $adapters | Select-Object -ExpandProperty Name -Unique
    $nameList = $names -join ", "

    Write-Output "Restarted Wi-Fi adapters: $nameList"
} else {
    Write-Output "No Wi-Fi adapter named 'Wi-Fi' or 'WLAN' found. No changes made."
}
"""
    success, output = run_powershell(ps)
    logger.log("Reset Wi-Fi Adapter", success, output)
    return success, output


def clear_temp_files(logger: ActionLogger) -> Tuple[bool, str]:
    temp_paths: List[str] = []
    for env_var in ("TEMP", "TMP"):
        p = os.environ.get(env_var)
        if p and p not in temp_paths:
            temp_paths.append(p)

    deleted_count = 0
    errors = []
    for base in temp_paths:
        if not base or not os.path.exists(base):
            continue
        for root, dirs, files in os.walk(base, topdown=False):
            for name in files:
                fpath = os.path.join(root, name)
                try:
                    os.remove(fpath)
                    deleted_count += 1
                except Exception as e:
                    errors.append(f"{fpath}: {e}")
            for name in dirs:
                dpath = os.path.join(root, name)
                try:
                    os.rmdir(dpath)
                except Exception:
                    pass

    success = True
    detail = f"Deleted approximately {deleted_count} temp files.\n"
    if errors:
        detail += f"{len(errors)} files could not be deleted (in use or access denied)."
    logger.log("Clear Temp Files", success, detail)
    return success, detail


def open_event_viewer(logger: ActionLogger) -> Tuple[bool, str]:
    import subprocess
    try:
        subprocess.Popen(["eventvwr.msc"], shell=True)
        logger.log("Open Event Viewer", True, "Launched eventvwr.msc")
        return True, "Event Viewer opened."
    except Exception as e:
        logger.log("Open Event Viewer", False, str(e))
        return False, f"Failed to open Event Viewer: {e}"


def map_network_drive(logger: ActionLogger, drive_letter: str, unc_path: str) -> Tuple[bool, str]:
    ps = f'net use {drive_letter}: "{unc_path}" /persistent:yes'
    success, output = run_powershell(ps)
    logger.log(f"Map Drive {drive_letter}", success, output)
    return success, output


def disconnect_network_drive(logger: ActionLogger, drive_letter: str) -> Tuple[bool, str]:
    ps = f'net use {drive_letter}: /delete /y'
    success, output = run_powershell(ps)
    logger.log(f"Disconnect Drive {drive_letter}", success, output)
    return success, output


def run_test_pings(logger: ActionLogger, hosts: List[str], count: int = 4) -> Tuple[bool, str]:
    all_output = []
    overall_success = True
    for h in hosts:
        h = h.strip()
        if not h:
            continue
        ps = f'ping {h} -n {count}'
        success, output = run_powershell(ps)
        overall_success = overall_success and success
        all_output.append(f"===== PING {h} =====\n{output}\n")
    joined = "\n".join(all_output) if all_output else "No hosts specified."
    logger.log("Test Pings", overall_success, joined)
    return overall_success, joined


# ---------- SYSTEM CLEANUP + REPORT ----------

def _get_disk_free_gb() -> float:
    drive = os.environ.get("SystemDrive", "C:")
    usage = shutil.disk_usage(drive + "\\")
    free_gb = round(usage.free / (1024**3), 2)
    return free_gb


def _get_startup_count() -> int:
    """
    Return approximate count of ENABLED startup apps,
    based on StartupApproved registry keys (similar to Task Manager).
    """
    ps = r"""
$enabledCount = 0
$paths = @(
  'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run',
  'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run'
)

foreach ($path in $paths) {
  if (Test-Path $path) {
    $props = Get-ItemProperty -Path $path
    foreach ($prop in $props.PSObject.Properties) {
      if ($prop.Name -in 'PSPath','PSParentPath','PSChildName','PSDrive','PSProvider') { continue }
      $data = $prop.Value
      if ($data -and $data.Length -gt 0 -and $data[0] -eq 2) {
        $enabledCount++
      }
    }
  }
}

$enabledCount
"""
    success, output = run_powershell(ps)
    if success:
        try:
            return int(output.strip())
        except Exception:
            return 0
    return 0


def run_cleanup_and_report(logger: ActionLogger) -> Tuple[bool, str]:
    # Before metrics
    before_disk = _get_disk_free_gb()
    before_startup = _get_startup_count()

    # Cleanup actions
    temp_success, temp_details = clear_temp_files(logger)

    # For safety, we are not auto-disabling services/startup in v1
    disabled_services = 0
    removed_startup = 0

    # After metrics
    after_disk = _get_disk_free_gb()
    after_startup = _get_startup_count()

    freed_space = round(after_disk - before_disk, 2)
    startup_diff = before_startup - after_startup

    # "AI-style" summary (offline)
    lines = []
    lines.append("System Clean-up Summary")
    lines.append("======================")
    lines.append(f"Free disk space before: {before_disk} GB")
    lines.append(f"Free disk space after : {after_disk} GB")
    lines.append(f"Estimated space freed : {freed_space} GB")
    lines.append("")
    lines.append(f"Enabled startup items before : {before_startup}")
    lines.append(f"Enabled startup items after  : {after_startup}")
    lines.append(f"Net change                  : {startup_diff} items")
    lines.append("")
    lines.append("Actions performed:")
    lines.append(f"- Temporary files cleaned. Details: {temp_details}")
    if disabled_services > 0:
        lines.append(f"- Disabled {disabled_services} non-essential services.")
    if removed_startup > 0:
        lines.append(f"- Removed {removed_startup} unnecessary startup entries.")
    else:
        lines.append("- Startup/services optimization not automated in this version (review manually).")
    lines.append("")
    lines.append("Suggestions for long-term maintenance:")
    lines.append("- Uninstall software you no longer use.")
    lines.append("- Keep Windows and drivers up to date.")
    lines.append("- Consider upgrading RAM or moving to SSD if performance is slow.")
    lines.append("- Run periodic disk cleanup and check for malware.")
    lines.append("- Reduce the number of startup apps using Task Manager (Startup tab).")

    summary = "\n".join(lines)
    success_overall = temp_success
    logger.log("System Clean-up + Report", success_overall, summary)
    return success_overall, summary


# ---------- OFFLINE "AI" ERROR HELPER ----------

def analyze_error_message(error_text: str) -> str:
    """
    Offline, rule-based error analyzer.
    No external AI or API needed.
    """
    text = error_text.lower()
    explanations = []
    steps = []

    if "0x" in text or "exception" in text or "error" in text:
        explanations.append("This looks like a system or application error code/exception.")
        steps.append("Search the exact error code along with the application or component name.")
        steps.append("Check Event Viewer > Windows Logs > Application/System for more detailed logs.")

    if "dns" in text:
        explanations.append("The error appears related to DNS (name resolution).")
        steps.append("Flush DNS cache and test with 'ping 8.8.8.8' and 'ping google.com'.")
        steps.append("Verify DNS server settings on the network adapter.")

    if "access is denied" in text or "permission" in text:
        explanations.append("This seems to be a permissions or privilege issue.")
        steps.append("Try running the application/command as Administrator.")
        steps.append("Check NTFS permissions on the referenced file/folder.")

    if "network" in text or "unreachable" in text or "timeout" in text:
        explanations.append("The issue is likely network connectivity related.")
        steps.append("Check IP configuration using 'ipconfig'.")
        steps.append("Ping the default gateway, then DNS servers, then external websites.")

    if "disk" in text or "space" in text or "full" in text:
        explanations.append("This may be related to low disk space or disk issues.")
        steps.append("Check free space on the system drive and clear unnecessary files.")
        steps.append("Consider running 'chkdsk' if disk problems are suspected.")

    if "service" in text or "failed to start" in text:
        explanations.append("It seems a Windows service failed to start.")
        steps.append("Open 'services.msc' and inspect the service status and dependencies.")
        steps.append("Review related entries in Event Viewer for that service.")

    if not explanations:
        explanations.append("The error message doesn't match specific patterns in this helper.")
        explanations.append("However, you can still follow generic troubleshooting steps below.")

    if not steps:
        steps.extend([
            "Note exactly when and where the error occurs (app, action, time).",
            "Check Event Viewer around that time for related errors.",
            "Verify network connectivity, disk space, and any recent system changes.",
        ])

    explanation_str = "Possible meaning(s):\n- " + "\n- ".join(explanations)
    steps_str = "Suggested basic troubleshooting steps:\n- " + "\n- ".join(steps)

    return explanation_str + "\n\n" + steps_str


# ---------- INSTALLED SOFTWARE / PRODUCT KEY ----------

def get_installed_software(logger: ActionLogger) -> Tuple[bool, str]:
    """
    Get Windows product key (best-effort) + installed applications with version, publisher, install date.
    """
    ps = r"""
function Get-WindowsProductKey {
  $hklm = Get-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' -ErrorAction SilentlyContinue
  if (-not $hklm) { return $null }

  $digitalProductId = $hklm.DigitalProductId
  if (-not $digitalProductId) { return $null }

  $key = ""
  $chars = "BCDFGHJKMPQRTVWXY2346789"

  $pid = $digitalProductId[52..(52+14)]
  for ($i=24; $i -ge 0; $i--) {
    $r = 0
    for ($j=14; $j -ge 0; $j--) {
      $r = ($r * 256) -bxor $pid[$j]
      $pid[$j] = [math]::Floor($r / 24)
      $r = $r % 24
    }
    $key = $chars[$r] + $key
    if ((($i + 1) % 5) -eq 0 -and $i -ne 0) {
      $key = "-" + $key
    }
  }
  return $key
}

$winKey = Get-WindowsProductKey

Write-Output "===== WINDOWS PRODUCT KEY (BEST EFFORT) ====="
if ($winKey) {
  Write-Output "Product Key: $winKey"
} else {
  Write-Output "Could not read Windows product key (OEM/Store license or access denied)."
}
Write-Output ""

Write-Output "===== INSTALLED APPLICATIONS ====="
$paths = @(
  'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
  'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*'
)

$apps = foreach ($path in $paths) {
  Get-ItemProperty $path -ErrorAction SilentlyContinue |
    Where-Object { $_.DisplayName } |
    Select-Object DisplayName, DisplayVersion, Publisher, InstallDate
}

if ($apps) {
  $apps | Sort-Object DisplayName | Format-Table -AutoSize | Out-String
} else {
  Write-Output "No installed applications found or access denied."
}
"""
    success, output = run_powershell(ps)
    logger.log("Installed Software Report", success, "Collected installed apps and Windows product key.")
    return success, output


# ---------- INSTALLED DRIVERS ----------

def get_installed_drivers(logger: ActionLogger) -> Tuple[bool, str]:
    """
    Get list of installed PnP signed drivers with version/date.
    """
    ps = r"""
Write-Output "===== INSTALLED DRIVERS (PnP Signed) ====="
$drivers = Get-CimInstance Win32_PnPSignedDriver -ErrorAction SilentlyContinue |
  Select-Object DeviceName, Manufacturer, DriverVersion, DriverDate |
  Sort-Object DeviceName

if ($drivers) {
  $drivers | Format-Table -AutoSize | Out-String
} else {
  Write-Output "No driver info available or access denied."
}
"""
    success, output = run_powershell(ps)
    logger.log("Installed Drivers Report", success, "Collected installed drivers list.")
    return success, output


# ---------- DISK CLEANUP (CLEANMGR) ----------

def run_cleanmgr(logger: ActionLogger) -> Tuple[bool, str]:
    """
    Launch Disk Cleanup in 'very low disk' mode on the system drive.
    """
    ps = r"""
$drive = $env:SystemDrive
Write-Output "Launching Disk Cleanup (cleanmgr.exe) for drive $drive in very low disk mode..."
Start-Process cleanmgr.exe -ArgumentList "/d $drive /verylowdisk" -Verb RunAs
"""
    success, output = run_powershell(ps)
    logger.log("Disk Cleanup (cleanmgr)", success, output)
    return success, output


# ---------- DISM / SFC / CHKDSK ----------

def run_dism_healthcheck(logger: ActionLogger) -> Tuple[bool, str]:
    """
    Run DISM ScanHealth + RestoreHealth.
    """
    ps = r"""
Write-Output "Running: DISM /Online /Cleanup-Image /ScanHealth"
DISM /Online /Cleanup-Image /ScanHealth
Write-Output ""
Write-Output "Running: DISM /Online /Cleanup-Image /RestoreHealth"
DISM /Online /Cleanup-Image /RestoreHealth
"""
    success, output = run_powershell(ps)
    logger.log("DISM Health Check (Scan + Restore)", success, output)
    return success, output


def run_sfc_scan(logger: ActionLogger) -> Tuple[bool, str]:
    """
    Run System File Checker.
    """
    ps = r"""
Write-Output "Running: sfc /scannow"
sfc /scannow
"""
    success, output = run_powershell(ps)
    logger.log("SFC Scan (sfc /scannow)", success, output)
    return success, output


def run_chkdsk_scan(logger: ActionLogger) -> Tuple[bool, str]:
    """
    Run CHKDSK in online scan mode on the system drive (no reboot).
    """
    ps = r"""
$drive = $env:SystemDrive
Write-Output "Running: chkdsk $drive /scan"
chkdsk $drive /scan
"""
    success, output = run_powershell(ps)
    logger.log("CHKDSK Scan", success, output)
    return success, output