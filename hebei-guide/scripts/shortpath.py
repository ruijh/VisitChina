import ctypes
p=r'E:\3D地图\hebei-guide\data\osm\hebei-bbox.osm.pbf'
b=ctypes.create_unicode_buffer(32768);n=ctypes.windll.kernel32.GetShortPathNameW(p,b,32768)
print('shortpath',b.value,n)
