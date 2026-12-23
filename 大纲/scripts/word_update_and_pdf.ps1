param(
    [Parameter(Mandatory=$true)][string]$DocxPath,
    [Parameter(Mandatory=$true)][string]$OutPdfPath
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new()

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($DocxPath, $false, $false)
    # Rely strictly on built-in TOC1/TOC2/TOC3 styles in styles.xml (no post-hoc override hack!)
    foreach ($toc in $doc.TablesOfContents) {
        $toc.Update()
    }
    $doc.Fields.Update() | Out-Null
    foreach ($sec in $doc.Sections) {
        foreach ($f in $sec.Footers) {
            if ($f.Exists) { $f.Range.Fields.Update() | Out-Null }
        }
        foreach ($h in $sec.Headers) {
            if ($h.Exists) { $h.Range.Fields.Update() | Out-Null }
        }
    }
    $doc.Repaginate()
    foreach ($toc in $doc.TablesOfContents) {
        $toc.Update()
    }
    $doc.Save()
    $pages = $doc.ComputeStatistics(2)  # wdStatisticPages = 2
    $doc.ExportAsFixedFormat($OutPdfPath, 17)
    Write-Output "WORD_COM_OK: Pages=$pages PDF=$OutPdfPath"
    $doc.Close($false)
} finally {
    $word.Quit($false)
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
