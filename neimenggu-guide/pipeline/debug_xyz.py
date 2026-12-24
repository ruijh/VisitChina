import json
from http_utils import ROOT
from coordinate import lng_lat_to_tile,tile_bbox,tile_to_lng_lat
yaml=''
print(lng_lat_to_tile.__code__.co_consts)
print(lng_lat_to_tile.__code__.co_names)
print(tuple(type(x) for x in lng_lat_to_tile(111,45,9)))
