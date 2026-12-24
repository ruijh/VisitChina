$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$dir = 'E:\3D地图\hubei-guide\photos\final'
Add-Type -AssemblyName System.Drawing
$items = @(
  @{ id = 'yellow_crane'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/4/47/Yellow_Crane_Tower%2C_2013_photo.jpg/960px-Yellow_Crane_Tower%2C_2013_photo.jpg' },
  @{ id = 'east_lake'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5b/East_lake_Wuhan_view_.jpg/1280px-East_lake_Wuhan_view_.jpg' },
  @{ id = 'hubei_museum'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b2/Hubei_Provincial_Museum_20180406_164929.jpg/960px-Hubei_Provincial_Museum_20180406_164929.jpg' },
  @{ id = 'hubei_art'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/6/67/Hubei-Museum-of-Art-0142.jpg/1280px-Hubei-Museum-of-Art-0142.jpg' },
  @{ id = 'gudao'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f9/Gude_Temple.jpg/1280px-Gude_Temple.jpg' },
  @{ id = 'mulan'; url = 'https://www.hubei.gov.cn/jmct/jcms/lyjq/hbwajq/202208/W020220830385503770644.jpg' },
  @{ id = 'three_gorges'; url = 'https://upload.wikimedia.org/wikipedia/commons/4/4e/Three_Gorges_Dam.jpg' },
  @{ id = 'qingju'; url = 'https://www.hubei.gov.cn/jmct/jcms/lyjq/hbwajq/202208/W020220829542147309744.jpg' },
  @{ id = 'sanyou'; url = 'http://en.hubei.gov.cn/tourism_2018/cities_2018/yichang_tourism2018/attractions_yichang/201305/W020141226579430505055.jpg' },
  @{ id = 'gezhouba'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/d/db/Xiling_Gorge_2016_3.jpg/1280px-Xiling_Gorge_2016_3.jpg' },
  @{ id = 'wudang'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e5/Wudangshan_pic_9.jpg/1280px-Wudangshan_pic_9.jpg' },
  @{ id = 'shennong'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/2/2c/Shennongjia%2C_Hubei%2C_China_-_panoramio_%286%29.jpg/1280px-Shennongjia%2C_Hubei%2C_China_-_panoramio_%286%29.jpg' },
  @{ id = 'enshi_canyon'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/03/%E6%81%A9%E6%96%BD%E5%A4%A7%E5%B3%A1%E8%B0%B73_-_panoramio.jpg/250px-%E6%81%A9%E6%96%BD%E5%A4%A7%E5%B3%A1%E8%B0%B73_-_panoramio.jpg' },
  @{ id = 'tenglong'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ab/Tenglong_Cave.jpg/960px-Tenglong_Cave.jpg' },
  @{ id = 'puyuan'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/4/44/Suobuya_Stone_Forest_20240726_161747.jpg/1280px-Suobuya_Stone_Forest_20240726_161747.jpg' },
  @{ id = 'tusi'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8c/%E4%BF%AF%E7%9E%B0%E6%81%A9%E6%96%BD%E5%9C%9F%E5%8F%B8%E5%9F%8E.jpg/1280px-%E4%BF%AF%E7%9E%B0%E6%81%A9%E6%96%BD%E5%9C%9F%E5%8F%B8%E5%9F%8E.jpg' },
  @{ id = 'chibi'; url = 'http://en.hubei.gov.cn/photo_gallery/scenery/201205/W020120524618967549761.jpg' },
  @{ id = 'gui_yuan'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/01/Guiyuan_Temple%2C_Wuhan_%2810160047775%29.jpg/960px-Guiyuan_Temple%2C_Wuhan_%2810160047775%29.jpg' },
  @{ id = 'chongyang'; url = 'https://www.hubei.gov.cn/jmct/jcms/lyjq/hbwajq/202208/W020220829574081947297.png' },
  @{ id = 'mingxianling'; url = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c3/Mingxianling_minglou.jpg/600px-Mingxianling_minglou.jpg' },
  @{ id = 'validation'; url = '' }
) | Where-Object { $_.id -ne 'validation' }
$results = @()
foreach ($item in $items) {
  $target = Join-Path $dir ($item.id + '.jpg')
  $client = New-Object System.Net.WebClient
  $client.Headers.Add('User-Agent', 'Mozilla/5.0')
  try {
    $client.DownloadFile($item.url, $target)
    $img = [System.Drawing.Image]::FromFile($target)
    $results += [PSCustomObject]@{ id = $item.id; width = $img.Width; height = $img.Height; bytes = (Get-Item $target).Length }
    $img.Dispose()
  } catch { $results += [PSCustomObject]@{ id = $item.id; error = $_.Exception.Message } } finally { $client.Dispose() }
}
$results | ConvertTo-Json -Depth 3