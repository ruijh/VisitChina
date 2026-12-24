import subprocess,json
r=subprocess.run(["mcode-tools.cmd","upload-temp-url","E:/3D地图/zhejiang-guide/photos/review/xixi-source.jpg"],capture_output=True,text=True,encoding="utf-8",errors="replace");print(r.stdout)
