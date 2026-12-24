import requests
q="[out:json][timeout:40];(nwr[name~\"瑶琳|梅峰|九曲云环|云和梯田\"](27.5,118.3,30.2,121.0););out center tags 100;"
r=requests.post("https://overpass.private.coffee/api/interpreter",data={"data":q},headers={"User-Agent":"ZhejiangGuide-Research/1.0 contact: educational-standalone-local"},timeout=60)
print(r.status_code)
print(r.text[:40000])
