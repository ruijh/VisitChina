$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$dir = 'E:\3D地图\hubei-guide\photos\final'
Add-Type -AssemblyName System.Drawing
$items = @(
  @{ id = 'yellow_crane'; url = 'https://upload.wikimedia.org/wikipedia/commons/4/47/Yellow_Crane_Tower%2C_2013_photo.jpg' },
  @{ id = 'east_lake'; url = 'https://upload.wikimedia.org/wikipedia/commons/5/5b/East_lake_Wuhan_view_.jpg' },
  @{ id = 'hubei_museum'; url = 'https://upload.wikimedia.org/wikipedia/commons/b/b2/Hubei_Provincial_Museum_20180406_164929.jpg' },
  @{ id = 'hubei_art'; url = 'https://upload.wikimedia.org/wikipedia/commons/6/67/Hubei-Museum-of-Art-0142.jpg' },
  @{ id = 'gudao'; url = 'https://upload.wikimedia.org/wikipedia/commons/f/ff/Gude_Buddhist_Temple_in_Wuhan.jpg' },
  @{ id = 'qingju'; url = 'https://upload.wikimedia.org/wikipedia/commons/4/4d/Qingjiang_Gallery_01.jpg' },
  @{ id = 'gezhouba'; url = 'https://upload.wikimedia.org/wikipedia/commons/d/db/Xiling_Gorge_2016_3.jpg' },
  @{ id = 'wudang'; url = 'https://upload.wikimedia.org/wikipedia/commons/e/e5/Wudangshan_pic_9.jpg' },
  @{ id = 'shennong'; url = 'https://upload.wikimedia.org/wikipedia/commons/2/2c/Shennongjia%2C_Hubei%2C_China_-_panoramio_%286%29.jpg' },
  @{ id = 'enshi_canyon'; url = 'https://upload.wikimedia.org/wikipedia/commons/d/d5/%E6%81%A9%E6%96%BD%E5%A4%A7%E5%B3%A1%E8%B0%B77_-_panoramio.jpg' },
  @{ id = 'tenglong'; url = 'https://upload.wikimedia.org/wikipedia/commons/a/ab/Tenglong_Cave.jpg' },
  @{ id = 'puyuan'; url = 'https://upload.wikimedia.org/wikipedia/commons/4/44/Suobuya_Stone_Forest_20240726_161747.jpg' },
  @{ id = 'tusi'; url = 'https://upload.wikimedia.org/wikipedia/commons/8/8c/%E4%BF%AF%E7%9E%B0%E6%81%A9%E6%96%BD%E5%9C%9F%E5%8F%B8%E5%9F%8E.jpg' },
  @{ id = 'gui_yuan'; url = 'https://upload.wikimedia.org/wikipedia/commons/0/01/Guiyuan_Temple%2C_Wuhan_%2810160047775%29.jpg' },
  @{ id = 'mingxianling'; url = 'https://upload.wikimedia.org/wikipedia/commons/c/c3/Mingxianling_minglou.jpg' },
  @{ id = 'validation'; url = '' }
) | Where-Object { $_.id -ne 'validation' }
$results = @()
foreach ($item in $items) {
  $uri = [Uri]$item.url
  $filename = $uri.Segments[$uri.Segments.Length - 1]
  $width = if ($item.id -eq 'mingxianling') { 600 } elseif ($item.id -eq 'enshi_canyon') { 800 } else { 1280 }
  $thumb = $item.url.Replace('/wikipedia/commons/', '/wikipedia/commons/thumb/') + ('/' + [string]$width + 'px-' + $filename)
  $target = Join-Path $dir ($item.id + '.jpg')
  $client = New-Object System.Net.WebClient
  $client.Headers.Add('User-Agent', 'TravelGuideResearch/1.0 (photo attribution record retained)')
  try {
    $client.DownloadFile($thumb, $target)
    $img = [System.Drawing.Image]::FromFile($target)
    $results += [PSCustomObject]@{ id = $item.id; width = $img.Width; height = $img.Height; bytes = (Get-Item $target).Length; thumbnail = $thumb }
    $img.Dispose()
  } catch { $results += [PSCustomObject]@{ id = $item.id; error = $_.Exception.Message; thumbnail = $thumb } } finally { $client.Dispose() }
}
$results | ConvertTo-Json -Depth 3