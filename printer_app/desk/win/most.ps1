# «Печать C5 Мост» для ноутбука: держит ноутбук бодрым, усыпляет остальные программы, ПРОБЕЛ — вернуть ноутбук.
$ErrorActionPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$Host.UI.RawUI.WindowTitle = 'Печать C5 — Мост'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$app = Join-Path $root 'app'; $data = Join-Path $root 'data'
New-Item -ItemType Directory -Force $data | Out-Null
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class W {
  [DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);
  [DllImport("ntdll.dll")] public static extern int NtSuspendProcess(IntPtr h);
  [DllImport("ntdll.dll")] public static extern int NtResumeProcess(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
}
"@

# --- не спать (и при закрытой крышке), пока работает мост
[W]::SetThreadExecutionState([uint32]'0x80000041') | Out-Null
powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0
powercfg /setdcvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
powercfg /setactive SCHEME_CURRENT

# --- автозапуск вместе с Windows (после обновлений и перезагрузок мост поднимется сам)
$lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'Pechat C5 Most.lnk'
if (-not (Test-Path $lnk)) {
  $s = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
  $s.TargetPath = Join-Path $root 'Start_Most.cmd'; $s.WorkingDirectory = $root; $s.WindowStyle = 7; $s.Save()
}

# --- усыпление других программ (замораживаем, а не закрываем — ничего не теряется)
$skip = @('explorer','powershell','pwsh','conhost','cmd','javaw','java','WindowsTerminal','OpenConsole','dwm','csrss','winlogon','svchost',
  'System','Idle','sihost','ctfmon','SearchHost','SearchApp','StartMenuExperienceHost','ShellExperienceHost','TextInputHost','RuntimeBroker',
  'SecurityHealthSystray','MsMpEng','ApplicationFrameHost','SystemSettings','LockApp','taskmgr','Taskmgr','fontdrvhost','audiodg','spoolsv','lsass','services','smss','wininit')
$sfile = Join-Path $data 'suspended.txt'
function Resume-Apps {
  if (Test-Path $sfile) {
    foreach ($id in Get-Content $sfile) { $p = Get-Process -Id $id; if ($p) { [W]::NtResumeProcess($p.Handle) | Out-Null } }
    Remove-Item $sfile
  }
}
function Suspend-Apps {
  Resume-Apps
  $sess = (Get-Process -Id $PID).SessionId
  $names = Get-Process | Where-Object { $_.MainWindowHandle -ne 0 -and $_.SessionId -eq $sess -and $skip -notcontains $_.ProcessName } | Select-Object -ExpandProperty ProcessName -Unique
  $ids = @()
  foreach ($p in Get-Process | Where-Object { $names -contains $_.ProcessName -and $_.SessionId -eq $sess }) {
    if ([W]::NtSuspendProcess($p.Handle) -eq 0) { $ids += $p.Id }
  }
  $ids | Set-Content $sfile
  return ($names -join ', ')
}
function Screen-Off { [W]::PostMessage([IntPtr]0xffff, 0x0112, [IntPtr]0xF170, [IntPtr]2) | Out-Null }

# --- сам мост (Java в фоне; если упадёт — перезапуск)
$java = Join-Path $app 'runtime\bin\javaw.exe'
$pidFile = Join-Path $data 'java.pid'
function Start-Bridge {
  $old = if (Test-Path $pidFile) { Get-Process -Id (Get-Content $pidFile) } else { $null }
  if ($old -and $old.ProcessName -eq 'javaw') { return $old }
  $p = Start-Process -FilePath $java -ArgumentList @('-Xmx300m', '-jar', ('"' + (Join-Path $app 'most.jar') + '"'), ('"' + $data + '"'), ('"' + $app + '"')) -WindowStyle Hidden -PassThru
  $p.Id | Set-Content $pidFile
  return $p
}

Resume-Apps
$bridge = Start-Bridge
Start-Sleep 3
$mode = 'bridge'
$frozen = Suspend-Apps
Screen-Off
function Show {
  Clear-Host
  Write-Host ''
  Write-Host '   ПЕЧАТЬ C5 — МОСТ' -ForegroundColor Yellow
  Write-Host ''
  $st = if (Test-Path (Join-Path $data 'status.txt')) { Get-Content (Join-Path $data 'status.txt') -Encoding UTF8 } else { @('запускается…') }
  foreach ($l in $st) { Write-Host ('   ' + $l) }
  Write-Host ''
  if ($mode -eq 'bridge') {
    Write-Host '   Режим моста: остальные программы усыплены, экран выключен, ноутбук не спит.' -ForegroundColor Cyan
    Write-Host '   ПРОБЕЛ — вернуть ноутбук (мост продолжит работать)' -ForegroundColor Green
  } else {
    Write-Host '   Ноутбук в обычном режиме, мост работает в фоне.' -ForegroundColor Cyan
    Write-Host '   М — снова режим моста    В — выключить мост' -ForegroundColor Green
  }
  Write-Host ''
  Write-Host '   Настройка — с телефона: «Печать C5» → Ещё → «Ноутбук-мост».' -ForegroundColor DarkGray
}
$tick = 0
while ($true) {
  if ($bridge.HasExited) { $bridge = Start-Bridge }
  if (($tick++ % 3) -eq 0) { Show }
  if ([Console]::KeyAvailable) {
    $k = [Console]::ReadKey($true)
    if ($mode -eq 'bridge' -and $k.Key -eq 'Spacebar') { Resume-Apps; $mode = 'normal'; Show }
    elseif ($mode -eq 'normal' -and ($k.KeyChar -eq 'm' -or $k.KeyChar -eq 'M' -or $k.KeyChar -eq 'м' -or $k.KeyChar -eq 'М')) { $frozen = Suspend-Apps; $mode = 'bridge'; Show; Screen-Off }
    elseif ($mode -eq 'normal' -and ($k.KeyChar -eq 'd' -or $k.KeyChar -eq 'D' -or $k.KeyChar -eq 'в' -or $k.KeyChar -eq 'В')) {
      Stop-Process -Id $bridge.Id -Force; Remove-Item $pidFile
      powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 1
      powercfg /setdcvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 1
      powercfg /change standby-timeout-ac 30
      powercfg /setactive SCHEME_CURRENT
      Write-Host '   Мост выключен, сон и крышка — как обычно.'; Start-Sleep 2; break
    }
  }
  Start-Sleep -Milliseconds 1000
}
