param([string]$Docx, [string]$Pdf)
# Abre el informe en Word, actualiza la tabla de contenidos y los campos, guarda y exporta a PDF.
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Docx)
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    $doc.Fields.Update() | Out-Null
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    $doc.Save()
    if ($Pdf) { $doc.ExportAsFixedFormat($Pdf, 17) }
    "paginas=" + $doc.ComputeStatistics(2)
    $doc.Close()
} finally {
    $word.Quit()
}
