# Windows host gate (manual v2.4, Section 4; D30). Run in PowerShell as Administrator on the
# workstation before every session day (frx-hv and WSL2 sessions; and before booting frx-native).
# Prints PASS/FAIL per item; read only.
$ok = $true
function Chk($name, $cond) { if ($cond) { "PASS $name" } else { "FAIL $name"; $script:ok = $false } }
$cv = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
Chk "Windows build 26300.9974" ("$($cv.CurrentBuild).$($cv.UBR)" -eq '26300.9974')
Chk "BIOS 3.29.0" ((Get-CimInstance Win32_BIOS).SMBIOSBIOSVersion -eq '3.29.0')
Chk "WSL 3.0.5.0" ((wsl --version | Out-String) -replace "`0", '' -match 'WSL version: 3\.0\.5\.0')
Chk "no update installed after 2026-12-02" (-not (Get-HotFix | Where-Object { $_.InstalledOn -gt [datetime]'2026-12-02' }))
$p = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings' -ErrorAction SilentlyContinue
Chk "Windows Update paused beyond today (until $($p.PauseUpdatesExpiryTime))" ($p -and ([datetime]$p.PauseUpdatesExpiryTime -gt (Get-Date).AddDays(1)))
Chk "no reboot pending" (-not (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired'))
$st = Get-ItemProperty 'HKLM:\SOFTWARE\Policies\Microsoft\WindowsStore' -ErrorAction SilentlyContinue
Chk "Store automatic app updates off" ($st -and $st.AutoDownload -eq 2)
$dell = Get-Service | Where-Object { $_.DisplayName -match 'Dell|SupportAssist' }
Chk "Dell services stopped and Manual" (-not ($dell | Where-Object { $_.Status -ne 'Stopped' -or $_.StartType -ne 'Manual' }))
Chk "power plan Balanced 381b4222" ((powercfg /getactivescheme) -match '381b4222-f694-41f0-9685-ff5bb260df2e')
Chk "frx-ubuntu off" ((Get-VM frx-ubuntu -ErrorAction SilentlyContinue).State -ne 'Running')
"OneDrive: pause syncing for the session (taskbar icon > Pause syncing) - manual step"
if ($ok) { "[host gate] ALL PASS" } else { "[host gate] STOP: fix the FAIL items before the session" }
