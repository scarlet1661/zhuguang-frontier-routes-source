param([string]$Zone='H08R3D')
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../Automation/Evidence/K01Interior1032')).Path
$rows=foreach($z in @('H08R2',$Zone)){
 $dir=Join-Path $root "appliance-M02R2-$z-C02/haven/1080"
 $im=[Drawing.Bitmap]::new((Join-Path $dir 'both.png'))
 try {
  if($im.Width -ne 1920 -or $im.Height -ne 1080){throw 'wrong camera resolution'}
  foreach($rect in @(@('left door',0,420,247,231),@('opal strip',512,353,303,24),@('bowl',735,414,110,82),@('tin',1225,572,66,109))){
   $sum=0.0;$white=0;$n=0;$sum2=0.0
   for($y=$rect[2];$y -lt $rect[2]+$rect[4];$y+=2){
    for($x=$rect[1];$x -lt $rect[1]+$rect[3];$x+=2){
     $c=$im.GetPixel($x,$y)
     $v=.2126*$c.R+.7152*$c.G+.0722*$c.B
     $sum+=$v;$sum2+=$v*$v;$n++
     if($v -ge 250){$white++}
    }
   }
   [pscustomobject]@{zone=$z;roi=$rect[0];mean=[Math]::Round($sum/$n,2);sigma=[Math]::Round([Math]::Sqrt($sum2/$n-($sum/$n)*($sum/$n)),2);nearWhitePct=[Math]::Round(100*$white/$n,2)}
  }
 } finally {$im.Dispose()}
}
$rows|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $root "$Zone/spot-check.json") -Encoding utf8
$rows|Format-Table
