# Read only actual failing cached sample.
from geo_utils import ROOT
from extract_mvt import decode_tile,geometry_uint32,feature,fields
import traceback
for layer in decode_tile((ROOT/'ofm'/'9'/'386'/'206.pbf').read_bytes())[1]:
 for b in layer['features']:
  try:feature(b,layer,9,386,206)
  except Exception as e:
   print('layer',layer['name'],'keys',layer['keys'],'vals',len(layer['values']))
   for fk,tag in fields(b): 
    if fk==2:print('tag_bytes',list(tag))
   traceback.print_exc();break