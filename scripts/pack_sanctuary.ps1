Add-Type -AssemblyName System.Drawing
$atlas=[Drawing.Bitmap]::new(1024,384)
$g=[Drawing.Graphics]::FromImage($atlas)
$g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::HighQuality
function Add-ItemSprite($slot,$sheet,$x,$y,$w,$h){
 $file=Get-ChildItem packs -Filter "$sheet*.png" | Select-Object -First 1
 $src=[Drawing.Bitmap]::new($file.FullName)
 $ratio=$src.Width/408
 $crop=[Drawing.Rectangle]::new([int]($x*$ratio),[int]($y*$ratio),[int]($w*$ratio),[int]($h*$ratio))
 $piece=$src.Clone($crop,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
 $x1=$piece.Width;$y1=$piece.Height;$x2=0;$y2=0
 for($j=0;$j -lt $piece.Height;$j++){for($i=0;$i -lt $piece.Width;$i++){
  $c=$piece.GetPixel($i,$j)
  if($c.A -lt 56){$piece.SetPixel($i,$j,[Drawing.Color]::Transparent);continue}
  $x1=[Math]::Min($x1,$i);$y1=[Math]::Min($y1,$j);$x2=[Math]::Max($x2,$i);$y2=[Math]::Max($y2,$j)
 }}
 $cw=$x2-$x1+1;$ch=$y2-$y1+1
 $k=124/[Math]::Max($cw,$ch)
 $dw=[int]($cw*$k);$dh=[int]($ch*$k)
 $dst=[Drawing.Rectangle]::new(($slot%8*128+(128-$dw)/2),([Math]::Floor($slot/8)*128+(128-$dh)/2),$dw,$dh)
 $g.DrawImage($piece,$dst,$x1,$y1,$cw,$ch,[Drawing.GraphicsUnit]::Pixel)
 $piece.Dispose();$src.Dispose()
}
Add-ItemSprite 0 town08 49 156 43 34
Add-ItemSprite 1 town00 17 46 76 78
Add-ItemSprite 2 town00 110 49 78 63
Add-ItemSprite 3 town11 353 77 28 29
Add-ItemSprite 4 town01 136 128 62 80
Add-ItemSprite 5 town10 16 188 134 72
Add-ItemSprite 6 town03 6 225 140 143
Add-ItemSprite 7 town07 118 50 133 92
Add-ItemSprite 8 town12 314 115 51 44
Add-ItemSprite 9 town05 149 20 65 68
Add-ItemSprite 10 town05 219 105 92 57
Add-ItemSprite 11 town01 7 130 57 75
Add-ItemSprite 12 town12 312 235 36 36
Add-ItemSprite 13 town02 203 112 63 53
Add-ItemSprite 14 town02 9 172 59 46
Add-ItemSprite 15 town03 280 194 110 176
Add-ItemSprite 16 town11 192 148 35 34
Add-ItemSprite 17 town10 239 190 54 71
Add-ItemSprite 18 town11 318 146 30 35
Add-ItemSprite 19 town11 285 149 33 32
Add-ItemSprite 20 town04 10 135 70 42
Add-ItemSprite 21 town03 109 51 98 129
Add-ItemSprite 22 town05 321 98 60 59
Add-ItemSprite 23 town10 167 192 56 68
$g.Dispose()
$atlas.Save((Join-Path (Get-Location) 'assets/ui/sanctuary_props.png'),[Drawing.Imaging.ImageFormat]::Png)
$atlas.Dispose()

