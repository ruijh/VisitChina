import json,math,sys
from pathlib import Path
from coordinate import tile_to_lng_lat
ROW=1
def castPoint(metreXY):return tile_to_lng_lat(metreXY)
print("native_original_get_conversion_no_fake",castPoint([413,184,9]))
