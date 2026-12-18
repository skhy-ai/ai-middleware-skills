<#
.SYNOPSIS
Generic Windows native desktop UI capturer (Avalonia / WPF / WinUI / Win32).
Focuses a running desktop window, clicks named UIAutomation tabs or controls,
and captures cropped window PNG frames suitable for demo-video-creator slides.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$ProcessName,

    [string[]]$TabNames = @(),

    [Parameter(Mandatory = $true)]
    [string]$OutDir,

    [int]$WaitMs = 900
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

Add-Type @"
using System;
using System.Runtime.InteropServices;

public static class Win32WindowHelper {
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT {
        public int Left;
        public int Top;
        public int Right;
        public int Bottom;
    }

    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hWnd);

    [DllImport("user32.dll")]
    public static extern bool ShowWindowAsync(IntPtr hWnd, int nCmdShow);

    [DllImport("user32.dll")]
    public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
}
"@

$proc = Get-Process -Name $ProcessName -ErrorAction Stop |
    Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero } |
    Select-Object -First 1

if ($null -eq $proc -or $proc.MainWindowHandle -eq [IntPtr]::Zero) {
    throw "No visible main window found for process '$ProcessName'."
}

New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
[Win32WindowHelper]::ShowWindowAsync($proc.MainWindowHandle, 9) | Out-Null
[Win32WindowHelper]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds $WaitMs

$root = [System.Windows.Automation.AutomationElement]::FromHandle($proc.MainWindowHandle)

function Save-WindowFrame {
    param([string]$FileName)
    $rect = New-Object Win32WindowHelper+RECT
    if (-not [Win32WindowHelper]::GetWindowRect($proc.MainWindowHandle, [ref]$rect)) {
        throw "GetWindowRect failed for process '$ProcessName'."
    }
    $width = [Math]::Max(1, $rect.Right - $rect.Left)
    $height = [Math]::Max(1, $rect.Bottom - $rect.Top)
    $bmp = New-Object System.Drawing.Bitmap($width, $height)
    $gfx = [System.Drawing.Graphics]::FromImage($bmp)
    try {
        $gfx.CopyFromScreen($rect.Left, $rect.Top, 0, 0, $bmp.Size)
        $bmp.Save((Join-Path $OutDir $FileName), [System.Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $gfx.Dispose()
        $bmp.Dispose()
    }
}

$idx = 0
Save-WindowFrame -FileName ("{0:D2}_overview.png" -f $idx)

foreach ($tabName in $TabNames) {
    $idx++
    $cond = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::NameProperty,
        $tabName
    )
    $el = $root.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $cond)
    if ($null -eq $el) {
        Write-Warning "Tab or control '$tabName' not found via UIAutomation; capturing current frame."
    } else {
        $selPattern = $null
        $invPattern = $null
        if ($el.TryGetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern, [ref]$selPattern)) {
            ([System.Windows.Automation.SelectionItemPattern]$selPattern).Select()
        } elseif ($el.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$invPattern)) {
            ([System.Windows.Automation.InvokePattern]$invPattern).Invoke()
        }
        Start-Sleep -Milliseconds $WaitMs
    }
    $safeName = ($tabName -replace '[^A-Za-z0-9_-]+', '_').Trim('_').ToLowerInvariant()
    Save-WindowFrame -FileName ("{0:D2}_{1}.png" -f $idx, $safeName)
}

Write-Output "Captured $($idx + 1) GUI frame(s) to $OutDir"
