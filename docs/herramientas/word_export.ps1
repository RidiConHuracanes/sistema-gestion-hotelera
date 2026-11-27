param($entrada, $docxFinal, $pdfFinal)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
  $doc = $word.Documents.Open($entrada, $false, $false, $false)
  "abierto"
  foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
  "indices: " + $doc.TablesOfContents.Count
  $doc.Fields.Update() | Out-Null
  $doc.Fields.Update() | Out-Null
  foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
  foreach ($tof in $doc.TablesOfFigures) { $tof.Update() }
  foreach ($toc in $doc.TablesOfContents) { $toc.UpdatePageNumbers() }
  "campos ok"
  $doc.SaveAs2([ref]$docxFinal, [ref]16)
  "docx guardado"
  $doc.SaveAs2([ref]$pdfFinal, [ref]17)
  "pdf guardado"
  "paginas: " + $doc.ComputeStatistics(2)
  $doc.Close([ref]0)
} catch { "ERROR: $_" } finally { $word.Quit(); "fin" }
