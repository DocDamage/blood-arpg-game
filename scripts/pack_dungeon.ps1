Add-Type -AssemblyName System.Drawing
$atlas=[Drawing.Bitmap]::new(1024,512)
$g=[Drawing.Graphics]::FromImage($atlas)
$g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::HighQuality
function Add-ItemSprite($slot,$sheet,$x,$y,$w,$h){
 $file=Get-ChildItem dg -Filter "$sheet*.png" | Select-Object -First 1
 $src=[Drawing.Bitmap]::new($file.FullName)
 $ratio=$src.Width/480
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
Add-ItemSprite 24 Traps 129 160 53 56
Add-ItemSprite 25 special 330 24 59 59
Add-ItemSprite 26 Traps 10 20 60 60
Add-ItemSprite 27 Traps 75 90 51 59
Add-ItemSprite 28 doors 240 151 68 68
Add-ItemSprite 29 doors 392 10 76 68
Add-ItemSprite 30 special 204 24 56 60
Add-ItemSprite 31 Magical 75 20 66 69
$g.Dispose()
$atlas.Save("$pwd\assets\ui\sanctuary_props.png",[Drawing.Imaging.ImageFormat]::Png)
$atlas.Dispose()
