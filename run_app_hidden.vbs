Option Explicit

Dim shell, fso, batchPath, exitCode, errorDescription, message
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
batchPath = fso.BuildPath(fso.GetParentFolderName(WScript.ScriptFullName), "run_app.bat")

On Error Resume Next
exitCode = shell.Run(Chr(34) & batchPath & Chr(34) & " --no-console", 0, True)
errorDescription = Err.Description
If Err.Number <> 0 Then exitCode = 1
On Error GoTo 0

If exitCode <> 0 Then
    message = UnicodeText("C571 0020 C2E4 D589 C5D0 0020 C2E4 D328 D588 C2B5 B2C8 B2E4 002E 0020") & _
        "run_app.bat" & UnicodeText("B97C 0020 C2E4 D589 D574 0020 C624 B958 0020 B0B4 C6A9 C744 0020 D655 C778 D558 C138 C694 002E")
    If errorDescription <> "" Then message = message & vbCrLf & errorDescription
    If LCase(fso.GetFileName(WScript.FullName)) = "cscript.exe" Then
        WScript.StdErr.WriteLine message
    Else
        MsgBox message, vbCritical, "AutomaticallyAdjustText"
    End If
End If
WScript.Quit exitCode

Function UnicodeText(hexValues)
    Dim value, result
    result = ""
    For Each value In Split(hexValues, " ")
        If value <> "" Then result = result & ChrW(CLng("&H" & value))
    Next
    UnicodeText = result
End Function
