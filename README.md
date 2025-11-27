🧰 IT Support Toolbox for Windows
A complete one-click diagnostic & repair utility for IT support teams.

Built with Python + PowerShell + PyQt5, packaged as a single portable EXE.

🚀 Overview

IT Support Toolbox is an all-in-one Windows desktop utility designed for:

IT Support / Helpdesk Engineers

System Administrators

MSPs (Managed Service Providers)

Home users who want a complete maintenance tool

The tool performs deep system diagnostics, network checks, cleanup operations, Windows repairs, and generates a professional PDF report — all from a simple, clean UI.

Runs as a single EXE with automatic administrator elevation.

🎯 Key Features
🔍 System Diagnostics

Collect complete system information with one click:

Hardware details (manufacturer, model, serial, CPU, RAM)

Windows version & build

Disk usage (per drive)

USB device list (including errors/faulty devices)

Startup apps (enabled vs disabled)

30 most recent System Event Logs

Domain/workgroup details

⚡ Quick Actions

Tools commonly needed during live troubleshooting:

Flush DNS

Reset Wi-Fi adapter

Clear temp files

Open Event Viewer

Map / Disconnect network drives

Multi-host ping test (DNS, gateway, VPN, custom targets)

🧹 System Clean-up + Summary

Runs cleanup actions and generates a simple optimization summary:

Temp file cleanup

Startup analysis

Disk space before/after

Suggestions for better performance

Perfect for home users or after resolving a ticket.

🛠️ Advanced Tools

Deep-level inspection & repair utilities:

Installed apps (name, version, publisher, installed date)

Windows Product Key (best-effort OEM extraction)

Installed drivers (version, date, manufacturer)

Disk Cleanup (cleanmgr)

DISM health scan + restore

SFC /scannow

CHKDSK /scan

🤖 Offline AI Error Analyzer

Paste any error → the tool explains:

Possible cause

What it usually means

Basic troubleshooting steps

This works fully offline, no API keys or internet required.

📄 Full Health Check + PDF Report

One button performs every check and repair, then generates a formatted PDF containing:

System diagnostics

Installed apps

Drivers list

Cleanup results

DISM / SFC / CHKDSK output

Recommendations

Perfect for documentation, handovers, and audits.

🧾 Logging System

Every action is recorded with timestamp and status.

Logs can be exported as:

.txt

.json


Download the EXE from GitHub Releases and run it:

👉 Download Latest Release

The app automatically elevates to Administrator.

🏗️ Project Structure
IT_Support_Toolbox/
│
├── main.py                → UI & application core
├── actions.py             → All diagnostic + repair functions
├── logging_utils.py       → Logger (txt + JSON)
├── powershell_utils.py    → PowerShell command executor
├── report_utils.py        → PDF report generator
│
└── README.md

🔧 Build Your Own EXE

If you want to rebuild the tool yourself:

pyinstaller --onefile --noconsole --name "IT_Support_Toolbox" main.py


Your EXE will appear in:

dist/IT_Support_Toolbox.exe

🛡️ Requirements (for source use)

Python 3.10+

PyQt5

ReportLab

PyInstaller

Windows with PowerShell 5+

🤝 Contributing

Pull requests and suggestions are welcome!
Feel free to open an issue for bugs, enhancements, or feature requests.
