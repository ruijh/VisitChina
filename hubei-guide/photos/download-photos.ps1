$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$dir = 'E:\3D地图\hubei-guide\photos\final'
New-Item -ItemType Directory -Path $dir -Force | Out-Null
Add-Type -AssemblyName System.Drawing
$items = @(
  @{ id = 'yellow_crane'; url = 'https://upload.wikimedia.org/wikipedia/commons/4/47/Yellow_Crane_Tower%2C_2013_photo.jpg' },
  @{ id = 'east_lake'; url = 'https://upload.wikimedia.org/wikipedia/commons/5/5b/East_lake_Wuhan_view_.jpg' },
  @{ id = 'hubei_museum'; url = 'https://upload.wikimedia.org/wikipedia/commons/b/b2/Hubei_Provincial_Museum_20180406_164929.jpg' },
  @{ id = 'hubei_art'; url = 'https://upload.wikimedia.org/wikipedia/commons/6/67/Hubei-Museum-of-Art-0142.jpg' },
  @{ id = 'gudao'; url = 'https://upload.wikimedia.org/wikipedia/commons/f/ff/Gude_Buddhist_Temple_in_Wuhan.jpg' },
  @{ id = 'mulan'; url = 'https://www.hubei.gov.cn/jmct/jcms/lyjq/hbwajq/202208/W020220830385503770644.jpg' },
  @{ id = 'three_gorges'; url = 'https://upload.wikimedia.org/wikipedia/commons/4/4e/Three_Gorges_Dam.jpg' },
  @{ id = 'qingju'; url = 'https://upload.wikimedia.org/wikipedia/commons/4/4d/Qingjiang_Gallery_01.jpg' },
  @{ id = 'sanyou'; url = 'http://en.hubei.gov.cn/tourism_2018/cities_2018/yichang_tourism2018/attractions_yichang/201305/W020141226579430505055.jpg' },
  @{ id = 'gezhouba'; url = 'https://upload.wikimedia.org/wikipedia/commons/d/db/Xiling_Gorge_2016_3.jpg' },
  @{ id = 'wudang'; url = 'https://upload.wikimedia.org/wikipedia/commons/e/e5/Wudangshan_pic_9.jpg' },
  @{ id = 'shennong'; url = 'https://upload.wikimedia.org/wikipedia/commons/2/2c/Shennongjia%2C_Hubei%2C_China_-_panoramio_%286%29.jpg' },
  @{ id = 'enshi_canyon'; url = 'https://upload.wikimedia.org/wikipedia/commons/d/d5/%E6%81%A9%E6%96%BD%E5%A4%A7%E5%B3%A1%E8%B0%B77_-_panoramio.jpg' },
  @{ id = 'tenglong'; url = 'https://upload.wikimedia.org/wikipedia/commons/a/ab/Tenglong_Cave.jpg' },
  @{ id = 'puyuan'; url = 'https://upload.wikimedia.org/wikipedia/commons/4/44/Suobuya_Stone_Forest_20240726_161747.jpg' },
  @{ id = 'tusi'; url = 'https://upload.wikimedia.org/wikipedia/commons/8/8c/%E4%BF%AF%E7%9E%B0%E6%81%A9%E6%96%BD%E5%9C%9F%E5%8F%B8%E5%9F%8E.jpg' },
  @{ id = 'chibi'; url = 'http://en.hubei.gov.cn/photo_gallery/scenery/201205/W020120524618967549761.jpg' },
  @{ id = 'gui_yuan'; url = 'https://upload.wikimedia.org/wikipedia/commons/0/01/Guiyuan_Temple%2C_Wuhan_%2810160047775%29.jpg' },
  @{ id = 'chongyang'; url = 'https://www.hubei.gov.cn/jmct/jcms/lyjq/hbwajq/202208/W020220829574081947297.png' },
  @{ id = 'mingxianling'; url = 'https://upload.wikimedia.org/wikipedia/commons/c/c3/Mingxianling_minglou.jpg' },
  @{ id = 'validation'; url = '' }
) | Where-Object { $_.id -ne 'validation' }
$results = @()
foreach ($item in $items) {
  $target = Join-Path $dir ($item.id + '.jpg')
  $client = New-Object System.Net.WebClient
  $client.Headers.Add('User-Agent', 'Mozilla/5.0 (compatible; TravelGuideResearch/1.0)')
  try {
    $client.DownloadFile($item.url, $target)
    $img = [System.Drawing.Image]::FromFile($target)
    $results += [PSCustomObject]@{ id = $item.id; width = $img.Width; height = $img.Height; format = $img.RawFormat.ToString(); bytes = (Get-Item $target).Length }
    $img.Dispose()
  } catch { $results += [PSCustomObject]@{ id = $item.id; error = $_.Exception.Message } } finally { $client.Dispose() }
}
$results | ConvertTo-Json -Depth 3