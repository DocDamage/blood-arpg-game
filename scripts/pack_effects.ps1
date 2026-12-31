param([string]$Source='effects',[string]$Output='assets/vfx')
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
foreach ($pair in @('5,23','1,29','5,22','7,14','3,15','3,6','7,5','7,15')){
 $pack,$effect=$pair.Split(',')
 $suffix=if($pack -eq '1'){ 'Pack' }else{ "Pack $pack" }
 $files=Get-ChildItem $Source -Directory | Where-Object Name -Like "*VFX $suffix" | Get-ChildItem -Recurse -File | Where-Object Name -Match "^Effect \($effect\)\d+\.png$" | Sort-Object {[int]($_.BaseName.Split(')')[-1])}
 if(!$files){throw "Missing $pair"}
 $i=0
 foreach($f in $files){
 $b=[Drawing.Bitmap]::FromFile($f.FullName)
 if(!$i){$size=$b.Width;$sheet=[Drawing.Bitmap]::new($size*$files.Count,$size);$g=[Drawing.Graphics]::FromImage($sheet)}
 if($b.Width -ne $size -or $b.Height -ne $size -or $b.GetPixel(0,0).A -ne 0){throw $f.FullName}
 $g.DrawImageUnscaled($b,$size*$i,0);$b.Dispose();$i++
 }
 "$pair $size x $i"
 $g.Dispose();$sheet.Save((Join-Path (Resolve-Path $Output) "beat_$($pack)_$effect.png"),[Drawing.Imaging.ImageFormat]::Png);$sheet.Dispose()
}
