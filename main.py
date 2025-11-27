import sys
import ctypes
from typing import List

from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTextEdit, QLabel, QFileDialog, QGroupBox,
    QGridLayout, QInputDialog, QMessageBox
)

from logging_utils import ActionLogger
from actions import (
    collect_system_info,
    flush_dns,
    reset_wifi_adapter,
    clear_temp_files,
    open_event_viewer,
    map_network_drive,
    disconnect_network_drive,
    run_test_pings,
    run_cleanup_and_report,
    analyze_error_message,
    get_installed_software,
    get_installed_drivers,
    run_cleanmgr,
    run_dism_healthcheck,
    run_sfc_scan,
    run_chkdsk_scan,
)
from report_utils import generate_pdf_report


def ensure_admin():
    """
    Auto-elevate process to Administrator if needed.
    Works best when compiled to EXE.
    """
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        is_admin = False

    if not is_admin:
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, " ".join(sys.argv), None, 1
        )
        sys.exit(0)


class ITSupportToolbox(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("IT Support Toolbox by Sarath M Warrier - Windows")
        self.resize(1100, 700)

        self.logger = ActionLogger()

        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)

        self.ai_input = QTextEdit()
        self.ai_output = QTextEdit()
        self.ai_output.setReadOnly(True)

        main_layout = QHBoxLayout()
        left_layout = QVBoxLayout()
        right_layout = QVBoxLayout()

        left_layout.addWidget(self._build_system_info_group())
        left_layout.addWidget(self._build_quick_actions_group())
        left_layout.addWidget(self._build_cleanup_group())
        left_layout.addWidget(self._build_advanced_tools_group())
        left_layout.addWidget(self._build_logging_group())

        right_layout.addWidget(QLabel("Output / Logs:"))
        right_layout.addWidget(self.output_area, stretch=2)
        right_layout.addWidget(self._build_ai_helper_group(), stretch=1)

        main_layout.addLayout(left_layout, stretch=1)
        main_layout.addLayout(right_layout, stretch=2)

        self.setLayout(main_layout)

        welcome = "Welcome! IT Support Toolbox by Sarath M Warrier initialized."
        self.append_output(welcome)
        self.logger.log("App Start", True, welcome)

    # ---------- UI GROUPS ----------

    def _build_system_info_group(self) -> QGroupBox:
        box = QGroupBox("Diagnostics")
        layout = QVBoxLayout()

        btn_sysinfo = QPushButton("System Info (Detailed)")
        btn_sysinfo.clicked.connect(self.on_system_info)

        layout.addWidget(btn_sysinfo)
        box.setLayout(layout)
        return box

    def _build_quick_actions_group(self) -> QGroupBox:
        box = QGroupBox("Quick Actions")
        layout = QGridLayout()

        btn_flush_dns = QPushButton("Flush DNS")
        btn_flush_dns.clicked.connect(self.on_flush_dns)

        btn_reset_wifi = QPushButton("Reset Wi-Fi Adapter")
        btn_reset_wifi.clicked.connect(self.on_reset_wifi)

        btn_clear_temp = QPushButton("Clear Temp Files")
        btn_clear_temp.clicked.connect(self.on_clear_temp)

        btn_open_ev = QPushButton("Open Event Viewer")
        btn_open_ev.clicked.connect(self.on_open_event_viewer)

        btn_map_drive = QPushButton("Map Network Drive")
        btn_map_drive.clicked.connect(self.on_map_drive)

        btn_disc_drive = QPushButton("Disconnect Network Drive")
        btn_disc_drive.clicked.connect(self.on_disconnect_drive)

        btn_ping = QPushButton("Test Pings")
        btn_ping.clicked.connect(self.on_test_pings)

        layout.addWidget(btn_flush_dns,   0, 0)
        layout.addWidget(btn_reset_wifi,  0, 1)
        layout.addWidget(btn_clear_temp,  1, 0)
        layout.addWidget(btn_open_ev,     1, 1)
        layout.addWidget(btn_map_drive,   2, 0)
        layout.addWidget(btn_disc_drive,  2, 1)
        layout.addWidget(btn_ping,        3, 0, 1, 2)

        box.setLayout(layout)
        return box

    def _build_cleanup_group(self) -> QGroupBox:
        box = QGroupBox("Home User - System Clean-up + Report")
        layout = QVBoxLayout()

        btn_cleanup = QPushButton("Run Clean-up + Generate Report")
        btn_cleanup.clicked.connect(self.on_cleanup_report)

        layout.addWidget(btn_cleanup)
        box.setLayout(layout)
        return box

    def _build_advanced_tools_group(self) -> QGroupBox:
        box = QGroupBox("Advanced Tools / Health Check")
        layout = QVBoxLayout()

        btn_apps = QPushButton("Installed Apps + Product Key")
        btn_apps.clicked.connect(self.on_installed_software)

        btn_drivers = QPushButton("Installed Drivers List")
        btn_drivers.clicked.connect(self.on_installed_drivers)

        btn_cleanmgr = QPushButton("Run Disk Cleanup (cleanmgr)")
        btn_cleanmgr.clicked.connect(self.on_cleanmgr)

        btn_dism = QPushButton("Run DISM Check + Restore")
        btn_dism.clicked.connect(self.on_dism_healthcheck)

        btn_sfc = QPushButton("Run SFC /scannow")
        btn_sfc.clicked.connect(self.on_sfc_scan)

        btn_chkdsk = QPushButton("Run CHKDSK /scan")
        btn_chkdsk.clicked.connect(self.on_chkdsk_scan)

        btn_full = QPushButton("Full Health Check + PDF Report")
        btn_full.clicked.connect(self.on_full_health_check_pdf)

        layout.addWidget(btn_apps)
        layout.addWidget(btn_drivers)
        layout.addWidget(btn_cleanmgr)
        layout.addWidget(btn_dism)
        layout.addWidget(btn_sfc)
        layout.addWidget(btn_chkdsk)
        layout.addWidget(btn_full)

        box.setLayout(layout)
        return box

    def _build_logging_group(self) -> QGroupBox:
        box = QGroupBox("Logging")
        layout = QVBoxLayout()

        btn_save_logs = QPushButton("Save Logs (txt + json)")
        btn_save_logs.clicked.connect(self.on_save_logs)

        btn_clear_logs = QPushButton("Clear Logs (in-memory)")
        btn_clear_logs.clicked.connect(self.on_clear_logs)

        layout.addWidget(btn_save_logs)
        layout.addWidget(btn_clear_logs)

        box.setLayout(layout)
        return box

    def _build_ai_helper_group(self) -> QGroupBox:
        box = QGroupBox("AI Helper - Error Explanation (Offline)")
        layout = QVBoxLayout()

        layout.addWidget(QLabel("Paste error message:"))
        layout.addWidget(self.ai_input)

        btn_analyze = QPushButton("Analyze Error")
        btn_analyze.clicked.connect(self.on_analyze_error)
        layout.addWidget(btn_analyze)

        layout.addWidget(QLabel("AI Helper Output:"))
        layout.addWidget(self.ai_output)

        box.setLayout(layout)
        return box

    # ---------- HELPERS ----------

    def append_output(self, text: str) -> None:
        self.output_area.append(text + "\n")

    # ---------- BUTTON HANDLERS ----------

    def on_system_info(self):
        success, output = collect_system_info(self.logger)
        self.append_output("===== SYSTEM INFO (DETAILED) =====")
        self.append_output(output)

    def on_flush_dns(self):
        success, output = flush_dns(self.logger)
        self.append_output("===== FLUSH DNS =====")
        self.append_output(output)

    def on_reset_wifi(self):
        success, output = reset_wifi_adapter(self.logger)
        self.append_output("===== RESET WI-FI ADAPTER =====")
        self.append_output(output)

    def on_clear_temp(self):
        success, output = clear_temp_files(self.logger)
        self.append_output("===== CLEAR TEMP FILES =====")
        self.append_output(output)

    def on_open_event_viewer(self):
        success, output = open_event_viewer(self.logger)
        self.append_output("===== OPEN EVENT VIEWER =====")
        self.append_output(output)

    def on_map_drive(self):
        drive, ok1 = QInputDialog.getText(self, "Map Drive", "Drive letter (e.g., Z):")
        if not ok1 or not drive.strip():
            return
        if ":" in drive:
            drive = drive.replace(":", "")
        unc, ok2 = QInputDialog.getText(self, "Map Drive", "UNC path (e.g., \\\\server\\share):")
        if not ok2 or not unc.strip():
            return
        success, output = map_network_drive(self.logger, drive.strip(), unc.strip())
        self.append_output(f"===== MAP DRIVE {drive.upper()}: =====")
        self.append_output(output)

    def on_disconnect_drive(self):
        drive, ok = QInputDialog.getText(self, "Disconnect Drive", "Drive letter (e.g., Z):")
        if not ok or not drive.strip():
            return
        if ":" in drive:
            drive = drive.replace(":", "")
        success, output = disconnect_network_drive(self.logger, drive.strip())
        self.append_output(f"===== DISCONNECT DRIVE {drive.upper()}: =====")
        self.append_output(output)

    def on_test_pings(self):
        hosts_str, ok = QInputDialog.getText(
            self,
            "Test Pings",
            "Enter hosts separated by comma (e.g. 8.8.8.8, 1.1.1.1, google.com):"
        )
        if not ok or not hosts_str.strip():
            return
        hosts = [h.strip() for h in hosts_str.split(",")]
        success, output = run_test_pings(self.logger, hosts)
        self.append_output("===== TEST PINGS =====")
        self.append_output(output)

    def on_cleanup_report(self):
        success, summary = run_cleanup_and_report(self.logger)
        self.append_output("===== SYSTEM CLEAN-UP + REPORT =====")
        self.append_output(summary)

    def on_installed_software(self):
        success, output = get_installed_software(self.logger)
        self.append_output("===== INSTALLED SOFTWARE + WINDOWS KEY =====")
        self.append_output(output)

    def on_installed_drivers(self):
        success, output = get_installed_drivers(self.logger)
        self.append_output("===== INSTALLED DRIVERS =====")
        self.append_output(output)

    def on_cleanmgr(self):
        success, output = run_cleanmgr(self.logger)
        self.append_output("===== DISK CLEANUP (CLEANMGR) =====")
        self.append_output(output)

    def on_dism_healthcheck(self):
        self.append_output("===== DISM HEALTH CHECK (SCAN + RESTORE) =====")
        self.append_output("This may take a while. Please wait...")
        success, output = run_dism_healthcheck(self.logger)
        self.append_output(output)

    def on_sfc_scan(self):
        self.append_output("===== SFC /SCANNOW =====")
        self.append_output("This may take a while. Please wait...")
        success, output = run_sfc_scan(self.logger)
        self.append_output(output)

    def on_chkdsk_scan(self):
        self.append_output("===== CHKDSK /SCAN =====")
        self.append_output("This may take a while. Please wait...")
        success, output = run_chkdsk_scan(self.logger)
        self.append_output(output)

    def on_save_logs(self):
        directory = QFileDialog.getExistingDirectory(self, "Select folder to save logs")
        if not directory:
            return
        from datetime import datetime
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        txt_path = f"{directory}/IT_Toolbox_Log_{ts}.txt"
        json_path = f"{directory}/IT_Toolbox_Log_{ts}.json"

        try:
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(self.logger.to_text())
            with open(json_path, "w", encoding="utf-8") as f:
                f.write(self.logger.to_json())
            QMessageBox.information(
                self,
                "Logs Saved",
                f"Logs saved as:\n{txt_path}\n{json_path}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Error Saving Logs", str(e))

    def on_clear_logs(self):
        self.logger.clear()
        self.append_output("===== LOGS CLEARED (IN-MEMORY) =====")

    def on_analyze_error(self):
        error_text = self.ai_input.toPlainText().strip()
        if not error_text:
            return
        analysis = analyze_error_message(error_text)
        self.ai_output.setPlainText(analysis)

    def on_full_health_check_pdf(self):
        """
        Runs a sequence of diagnostics/repairs and generates a PDF report.
        """
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save PDF report as",
            "",
            "PDF Files (*.pdf)"
        )
        if not file_path:
            return
        if not file_path.lower().endswith(".pdf"):
            file_path += ".pdf"

        self.append_output("===== FULL HEALTH CHECK + PDF REPORT =====")
        self.append_output("Running full diagnostics and maintenance. This may take a long time...")

        sections = {}

        ok, out = collect_system_info(self.logger)
        sections["System Info (Detailed)"] = out

        ok2, out2 = get_installed_software(self.logger)
        sections["Installed Software + Windows Key"] = out2

        ok3, out3 = get_installed_drivers(self.logger)
        sections["Installed Drivers"] = out3

        ok4, out4 = run_cleanup_and_report(self.logger)
        sections["System Cleanup Summary"] = out4

        ok5, out5 = run_cleanmgr(self.logger)
        sections["Disk Cleanup (cleanmgr)"] = out5

        ok6, out6 = run_dism_healthcheck(self.logger)
        sections["DISM Health Check (Scan + Restore)"] = out6

        ok7, out7 = run_sfc_scan(self.logger)
        sections["SFC Scan (sfc /scannow)"] = out7

        ok8, out8 = run_chkdsk_scan(self.logger)
        sections["CHKDSK Scan"] = out8

        try:
            generate_pdf_report(
                file_path,
                "IT Support Toolbox by Sarath M Warrier - Full Health Report",
                sections
            )
            self.append_output(f"PDF report generated: {file_path}")
            QMessageBox.information(
                self,
                "Report Generated",
                f"Full health report saved as:\n{file_path}"
            )
        except Exception as e:
            self.append_output(f"Failed to generate PDF: {e}")
            QMessageBox.critical(self, "PDF Error", str(e))


if __name__ == "__main__":
    ensure_admin()
    app = QApplication(sys.argv)
    window = ITSupportToolbox()
    window.show()
    sys.exit(app.exec_())