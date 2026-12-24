import os
os.chdir(r'E:\3D地图\neimenggu-guide')
exec(compile(open(r'E:\3D地图\neimenggu-guide\pipeline\fetch_tiles.py',encoding='utf-8').read(), r'E:\3D地图\neimenggu-guide\pipeline\fetch_tiles.py', 'exec'), {'__name__':'__main__'})
