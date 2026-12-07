# Screenshot of the Power BI Desktop window whose title contains -Title (brought to the front and maximised first).
# Optional -ClickX/-ClickY (0..1 of the report canvas area guessed from the window) with -Ctrl: Ctrl+click, e.g. a page navigator entry.
# Used only to look at the generated report pages during testing. Run in Windows PowerShell 5.1.
param([string]$Title = 'Applebees', [string]$Out, [double]$ClickX = -1, [double]$ClickY = -1, [switch]$Ctrl, [int]$Wait = 4)
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System; using System.Runtime.InteropServices;
public class W32 {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(int f, int x, int y, int d, int e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, int f, int e);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  public struct RECT { public int L, T, R, B; }
}
'@
[W32]::SetProcessDPIAware() | Out-Null
$p = Get-Process PBIDesktop | Where-Object { $_.MainWindowTitle -like "*$Title*" } | Select-Object -First 1
if (-not $p) { throw "no Power BI Desktop window with '$Title'" }
$h = $p.MainWindowHandle
[W32]::ShowWindow($h, 3) | Out-Null; [W32]::SetForegroundWindow($h) | Out-Null; Start-Sleep -Milliseconds 800
$r = New-Object W32+RECT; [W32]::GetWindowRect($h, [ref]$r) | Out-Null
if ($ClickX -ge 0) {
    $x = [int]($r.L + ($r.R - $r.L) * $ClickX); $y = [int]($r.T + ($r.B - $r.T) * $ClickY)
    [W32]::SetCursorPos($x, $y)
    if ($Ctrl) { [W32]::keybd_event(0x11, 0, 0, 0) }
    [W32]::mouse_event(2, 0, 0, 0, 0); [W32]::mouse_event(4, 0, 0, 0, 0)
    if ($Ctrl) { [W32]::keybd_event(0x11, 0, 2, 0) }
    [W32]::SetCursorPos($r.R - 5, $r.B - 5)
}
Start-Sleep $Wait
$w = $r.R - $r.L; $hh = $r.B - $r.T
$bmp = New-Object System.Drawing.Bitmap $w, $hh
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($r.L, $r.T, 0, 0, $bmp.Size)
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()
Write-Output "$Out ${w}x$hh"
