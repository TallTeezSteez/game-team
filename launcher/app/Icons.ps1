# The launcher's mark: a tile in the owner's colour with the triangle that means play. An icon.ico or icon.png in the owner's launcher folder wins over it.
function Draw-Mark([string]$color,[int]$size){
    $full=[Windows.Media.ColorConverter]::ConvertFromString($color)
    $deep=[Windows.Media.Color]::FromRgb([byte]($full.R*0.55),[byte]($full.G*0.55),[byte]($full.B*0.55))
    $tiny=$size -le 24; $edge=if($tiny){0}else{2}; $round=if($tiny){13}else{15}
    $visual=New-Object Windows.Media.DrawingVisual; $draw=$visual.RenderOpen()
    $draw.PushTransform((New-Object Windows.Media.ScaleTransform ($size/64),($size/64)))
    $draw.DrawRoundedRectangle((New-Object Windows.Media.LinearGradientBrush $full,$deep,60),$null,(New-Object Windows.Rect $edge,$edge,(64-2*$edge),(64-2*$edge)),$round,$round)
    $light=New-Object Windows.Media.SolidColorBrush ([Windows.Media.ColorConverter]::ConvertFromString('#FBF9FF'))
    $pen=New-Object Windows.Media.Pen $light,5; $pen.LineJoin='Round'
    $draw.DrawGeometry($light,$pen,[Windows.Media.Geometry]::Parse('M24,19 L46,32 L24,45 Z'))
    $draw.Pop(); $draw.Close()
    $bitmap=New-Object Windows.Media.Imaging.RenderTargetBitmap $size,$size,96,96,([Windows.Media.PixelFormats]::Pbgra32); $bitmap.Render($visual); $bitmap
}

function Shrink([string]$picture,[int]$size){
    $from=New-Object Windows.Media.Imaging.BitmapImage; $from.BeginInit(); $from.CacheOption='OnLoad'; $from.UriSource=[Uri]$picture; $from.EndInit()
    $visual=New-Object Windows.Media.DrawingVisual; [Windows.Media.RenderOptions]::SetBitmapScalingMode($visual,'HighQuality')
    $draw=$visual.RenderOpen(); $draw.DrawImage($from,(New-Object Windows.Rect 0,0,$size,$size)); $draw.Close()
    $bitmap=New-Object Windows.Media.Imaging.RenderTargetBitmap $size,$size,96,96,([Windows.Media.PixelFormats]::Pbgra32); $bitmap.Render($visual); $bitmap
}

function Save-Png($bitmap){
    $png=New-Object Windows.Media.Imaging.PngBitmapEncoder; $png.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bitmap)); $memory=New-Object IO.MemoryStream; $png.Save($memory); ,$memory.ToArray()
}

function Save-Icon([string]$color,[string]$picture,[string]$file){
    $pictures=foreach($size in 16,20,24,32,40,48,64,128,256){,@($size,(Save-Png $(if($picture){Shrink $picture $size}else{Draw-Mark $color $size})))}
    $icon=New-Object IO.BinaryWriter ([IO.File]::Create($file))
    $icon.Write([int16]0); $icon.Write([int16]1); $icon.Write([int16]$pictures.Count); $offset=6+16*$pictures.Count
    foreach($one in $pictures){$icon.Write([byte]($one[0]%256)); $icon.Write([byte]($one[0]%256)); $icon.Write([int16]0); $icon.Write([int16]1); $icon.Write([int16]32); $icon.Write([int]$one[1].Length); $icon.Write([int]$offset); $offset+=$one[1].Length}
    foreach($one in $pictures){$icon.Write([byte[]]$one[1])}
    $icon.Dispose()
}
