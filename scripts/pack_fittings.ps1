Add-Type -AssemblyName System.Drawing
$atlas=[Drawing.Bitmap]::new(1024,896)
$g=[Drawing.Graphics]::FromImage($atlas)
$g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::HighQuality
function Add-ItemSprite($slot,$sheet,$x,$y,$w,$h){
 $file=Get-Item "house$sheet.png"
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

Add-ItemSprite 0 4 107 36 33 41
Add-ItemSprite 1 4 246 35 28 42
Add-ItemSprite 2 4 187 39 29 37
Add-ItemSprite 3 4 233 79 21 29
Add-ItemSprite 4 4 296 83 43 27
Add-ItemSprite 5 4 331 39 19 39
Add-ItemSprite 6 4 7 108 31 38
Add-ItemSprite 7 4 254 112 35 32
Add-ItemSprite 8 4 126 224 36 39
Add-ItemSprite 9 4 163 225 35 37
Add-ItemSprite 10 4 225 227 21 35
Add-ItemSprite 11 4 249 226 35 37
Add-ItemSprite 12 4 269 178 34 24
Add-ItemSprite 13 4 104 229 20 31
Add-ItemSprite 14 4 305 176 30 23
Add-ItemSprite 15 4 150 201 38 23
Add-ItemSprite 16 5 19 45 128 73
Add-ItemSprite 17 5 156 44 94 73
Add-ItemSprite 18 5 19 189 132 72
Add-ItemSprite 19 5 169 190 56 70
Add-ItemSprite 20 5 241 190 55 70
Add-ItemSprite 21 5 276 52 39 58
Add-ItemSprite 22 5 335 66 40 39
Add-ItemSprite 23 12 32 46 103 59
Add-ItemSprite 24 9 13 39 44 49
Add-ItemSprite 25 9 192 39 59 49
Add-ItemSprite 26 9 266 92 57 43
Add-ItemSprite 27 9 166 138 49 31
Add-ItemSprite 28 9 118 137 43 33
Add-ItemSprite 29 9 64 137 46 33
Add-ItemSprite 30 9 351 38 42 51
Add-ItemSprite 31 9 93 179 34 38
Add-ItemSprite 32 13 278 45 96 79
Add-ItemSprite 33 13 19 132 57 67
Add-ItemSprite 34 13 211 207 67 57
Add-ItemSprite 35 13 308 208 72 56
Add-ItemSprite 36 10 5 180 38 46
Add-ItemSprite 37 10 134 179 33 47
Add-ItemSprite 38 10 202 180 26 43
Add-ItemSprite 39 10 368 178 35 48
Add-ItemSprite 40 2 150 21 63 68
Add-ItemSprite 41 2 323 99 58 58
Add-ItemSprite 42 2 218 107 94 56
Add-ItemSprite 43 2 77 20 62 71
Add-ItemSprite 44 2 249 178 57 63
Add-ItemSprite 45 2 186 178 50 62
Add-ItemSprite 46 4 255 148 18 23
Add-ItemSprite 47 4 311 233 22 29
Add-ItemSprite 48 14 216 137 38 41
Add-ItemSprite 49 14 262 137 38 41
Add-ItemSprite 50 15 205 91 42 40
Add-ItemSprite 51 16 102 42 44 50
Add-ItemSprite 52 16 302 42 43 50
Add-ItemSprite 53 14 268 192 21 32
Add-ItemSprite 54 14 144 187 29 35
Add-ItemSprite 55 16 11 176 43 40
$g.Dispose()
$atlas.Save((Join-Path (Get-Location) 'assets/ui/fittings.png'),[Drawing.Imaging.ImageFormat]::Png)
$atlas.Dispose()
