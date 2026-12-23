$OutputEncoding = [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
$docxPath = "E:\HuanCun\Desktop\项目_小高速\科技报告\2026年度科技报告_第1章_高机动多足底盘_20261223.docx"
$pdfPath  = "E:\HuanCun\AI_tmp\Gemini\tmp_20261223_tech_report\tech_report_preview.pdf"

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($docxPath, $false, $false)
    Start-Sleep -Milliseconds 500
    $null = $doc.Fields.Update()
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    foreach ($tof in $doc.TablesOfFigures)  { $tof.Update() }
    foreach ($sec in $doc.Sections) {
        $null = $sec.Headers.Item(1).Range.Fields.Update()
        $null = $sec.Footers.Item(1).Range.Fields.Update()
    }
    $doc.Repaginate()
    # Second pass after repagination to lock exact page numbers across TOC / List of Figures / List of Tables
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    foreach ($tof in $doc.TablesOfFigures)  { $tof.Update() }
    $doc.Repaginate()
    $pages = $doc.ComputeStatistics(2)
    $doc.Save()
    $doc.ExportAsFixedFormat($pdfPath, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1)
    $doc.Close($false)
    Write-Output "WORD_COM_OK TotalPages=$pages PDF=$pdfPath"
} finally {
    $word.Quit()
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
}
