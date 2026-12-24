import inspect,mapbox_vector_tile as m,shapely
from shapely.geometry import Point,shape
from shapely.ops import transform
import importlib.metadata
print('versions',importlib.metadata.version('mapbox-vector-tile'),shapely.__version__)
print(inspect.signature(m.decode)); print(inspect.getsource(m.decode))
f=Point(7296,5738); print('f',repr(f.wkt),'id',id(f))
g=transform(lambda a,b,c=None,tx=856,ty=437,ee=4096:(a+tx/ee,b+ty/ee),f)
print('g',g.wkt,'manual',7296+856/4096,5738+437/4096)
print('recursiveCoordinates',transform(lambda a,b: (a,b),f))
