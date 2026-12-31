Add-Type -AssemblyName System.Drawing
$atlas=[Drawing.Bitmap]::new(1024,768)
$g=[Drawing.Graphics]::FromImage($atlas)
$g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::HighQuality
function Add-ItemSprite($slot,$sheet,$x,$y,$w,$h){
 $file=Get-ChildItem dg,packs -Filter "$sheet*.png" | Select-Object -First 1
 $src=[Drawing.Bitmap]::new($file.FullName)
 $ratio=if($sheet -like "town*"){$src.Width/408}else{$src.Width/480}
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
$base=[Drawing.Bitmap]::new("$pwd\assets\ui\sanctuary_props.png")
$g.DrawImageUnscaled($base,0,0)
$base.Dispose()
Add-ItemSprite 32 special 83 25 52 56
Add-ItemSprite 33 special 342 96 56 60
Add-ItemSprite 34 special 279 95 52 59
Add-ItemSprite 35 town10 20 45 124 68
Add-ItemSprite 36 town14 10 131 66 41
Add-ItemSprite 37 town00 275 43 101 83
Add-ItemSprite 38 town05 15 17 49 70
Add-ItemSprite 39 town05 187 166 51 81
Add-ItemSprite 40 town10 268 50 44 59
Add-ItemSprite 41 town14 327 214 39 38
Add-ItemSprite 42 town05 270 18 47 72
Add-ItemSprite 43 town12 46 164 33 39
Add-ItemSprite 44 town14 176 213 79 44
Add-ItemSprite 45 town00 310 204 62 60
Add-ItemSprite 46 Magical 284 172 32 63
Add-ItemSprite 47 Magical 81 170 38 72
$g.Dispose()
$atlas.Save("$pwd\assets\ui\sanctuary_props.png",[Drawing.Imaging.ImageFormat]::Png)
$atlas.Dispose()

