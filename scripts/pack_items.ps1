Add-Type -AssemblyName System.Drawing
$atlas=[Drawing.Bitmap]::new(512,192)
$g=[Drawing.Graphics]::FromImage($atlas)
$g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::HighQuality
function Add-ItemSprite($slot,$sheet,$x,$y,$w,$h){
 $file=Get-ChildItem packs -Filter "$sheet*.png" | Select-Object -First 1
 $src=[Drawing.Bitmap]::new($file.FullName)
 $ratio=$src.Width/544
 $crop=[Drawing.Rectangle]::new([int]($x*$ratio),[int]($y*$ratio),[int]($w*$ratio),[int]($h*$ratio))
 $piece=$src.Clone($crop,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
 $x1=$piece.Width;$y1=$piece.Height;$x2=0;$y2=0
 for($j=0;$j -lt $piece.Height;$j++){for($i=0;$i -lt $piece.Width;$i++){
  $c=$piece.GetPixel($i,$j)
  if($c.A -lt 56){$piece.SetPixel($i,$j,[Drawing.Color]::Transparent);continue}
  $x1=[Math]::Min($x1,$i);$y1=[Math]::Min($y1,$j);$x2=[Math]::Max($x2,$i);$y2=[Math]::Max($y2,$j)
 }}
 $cw=$x2-$x1+1;$ch=$y2-$y1+1
 $k=60/[Math]::Max($cw,$ch)
 $dw=[int]($cw*$k);$dh=[int]($ch*$k)
 $dst=[Drawing.Rectangle]::new(($slot%8*64+(64-$dw)/2),([Math]::Floor($slot/8)*64+(64-$dh)/2),$dw,$dh)
 $g.DrawImage($piece,$dst,$x1,$y1,$cw,$ch,[Drawing.GraphicsUnit]::Pixel)
 $piece.Dispose();$src.Dispose()
}
$m='Containers';$v='12. Weapons and armory_';$d='12. Weapons And Armor V';$a='16. Weapons';$p='12. Treasure';$b='16. Dragon'
Add-ItemSprite 0 $m 38 314 31 37
Add-ItemSprite 1 $b 117 70 35 171
Add-ItemSprite 2 $a 54 53 32 142
Add-ItemSprite 3 $m 3 314 32 37
Add-ItemSprite 4 $d 190 170 50 105
Add-ItemSprite 5 $a 222 305 58 93
Add-ItemSprite 6 $v 361 224 45 54
Add-ItemSprite 7 $m 222 315 32 38
Add-ItemSprite 8 $b 98 415 62 37
Add-ItemSprite 9 $m 255 314 28 34
Add-ItemSprite 10 $m 233 80 28 39
Add-ItemSprite 11 $m 265 80 29 39
Add-ItemSprite 12 $m 507 190 35 44
Add-ItemSprite 13 $m 255 155 31 34
Add-ItemSprite 14 '20. Legendary' 442 284 55 72
Add-ItemSprite 15 $m 117 274 32 36
Add-ItemSprite 16 $p 264 240 60 46
Add-ItemSprite 17 $p 113 151 59 65
Add-ItemSprite 18 $d 154 63 50 96
Add-ItemSprite 19 $m 100 314 32 40
Add-ItemSprite 20 $a 60 205 49 94
Add-ItemSprite 21 $m 120 156 35 36
Add-ItemSprite 22 $v 112 73 22 70
Add-ItemSprite 23 $a 264 56 40 136
$g.Dispose()
$atlas.Save((Join-Path (Get-Location) 'assets/ui/pack_items.png'),[Drawing.Imaging.ImageFormat]::Png)
$atlas.Dispose()


