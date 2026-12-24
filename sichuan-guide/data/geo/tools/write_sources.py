"""Write comprehensive provenance from verified files; do not alter geography."""
from datetime import datetime, timezone
from geo_utils import ROOT, load_json, write_json, sha256, WORK, bbox_dict
iterations=0
audit=load_json(ROOT/"research"/"self-validate.json")
docs=load_json(ROOT/"research"/"upstream-documents.json")
ti=load_json(ROOT/"terrain"/"tiles.json")
ofm=load_json(ROOT/"ofm"/"tiles.json")
dt=load_json(ROOT/"research"/"datav-download.json")
batches=load_json(ROOT/"research"/"ofm-batches.json")
tv=load_json(ROOT/"research"/"terrain-validation.json")
geo=load_json(ROOT/"ofm"/"extraction.json")
headers=[r.get("imagery_sources","") for r in ti["records"]]
artifacts=[]
for p in sorted(ROOT.rglob("*.json")):
    if p.name!="geo-sources.json":
        artifacts.append({"file":p.relative_to(ROOT).as_posix(),"bytes":p.stat().st_size,"sha256":sha256(p.read_bytes())})
record={
 "adcode":510000,
 "created_at":datetime.now(timezone.utc).isoformat(),
 "data_authenticity_status":"complete" if audit.get("complete") else "incomplete_or_not_yet_validated",
 "scope":"Only sichuan-guide/data/geo; no other province directory modified",
 "work_bbox":[97.25,25.75,108.85,34.6],
 "datav":{
  "urls":[r["url"] for r in dt["records"]],
  "coordinate_system":"Original DataV GCJ-02, exact bytes; no conversion or boundary correction",
  "full_children":21,"outline_features":1,
  "responses":dt,
  "license_risk":"No explicit GeoJSON reuse/redistribution license was observed in either fetched response. Public access is not permission or official surveying approval. Validate license/procurement required for publication/redistribution or commercial deployment. DataV does not inherit OSM ODbL."
 },
 "terrain":{
  "provider":"Mapzen Terrain Tiles / AWS public elevation-tiles-prod terrarium PNG",
  "url_template":"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png",
  "zoom":9,"bbox":[96.8,25.3,109.3,35.1],
  "tile_count":ti["tile_count"],"verified_count":ti["verified_count"],"complete":ti["complete"],
  "actual_tile_x_range":[min(r["x"] for r in ti["records"]),max(r["x"] for r in ti["records"])],
  "actual_tile_y_range":[min(r["y"] for r in ti["records"]),max(r["y"] for r in ti["records"])],
  "sha256_index":"terrain/tiles.json (each original PNG has path/url/bytes/SHA-256/imagery_sources/HTTP GET-or-HEAD evidence)",
  "total_raw_bytes":sum(r["bytes"] for r in ti["records"]),
  "imagery_counts":{"tiles_with_srtm":sum("srtm/" in h for h in headers),"pure_srtm_only":sum(h.startswith("srtm/") and "gmted/" not in h for h in headers),"srtm_and_gmted_mixed":sum("srtm/" in h and "gmted/" in h for h in headers)},
  "source_precision":"SRTM nominal 30m input / 90m nominal quality as documented, not a measurement of every z9 output pixel; GMTED sources mixed at some padded-edge tiles have coarser nominal 7.5,15,30 arcsec depending specific image. No 9m-DEM claim.",
  "outliers":"Raw PNG and RGB values unchanged; strict decode R*256+G+B/256-32768. Measured global min/max -3016 to 7361m retained, not clamped/hidden; see terrain-validation.json per-tile.",
  "required_attribution":"Mapzen; global GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey, actual header per tile retained. SRTM data courtesy USGS for SRTM, include both only when applicable.",
  "license_evidence_urls":["https://registry.opendata.aws/terrain-tiles/","https://github.com/tilezen/joerd/blob/master/docs/attribution.md","https://github.com/tilezen/joerd/blob/master/docs/data-sources.md","https://github.com/tilezen/joerd/blob/master/docs/formats.md"],
  "independent_pixel_verification":tv["complete"]
 },
 "ofm":{
  "provider":"OpenFreeMap planet", "metadata_url":"https://tiles.openfreemap.org/planet", "actual_release":ofm["url"],
  "zoom":10,"bbox":[96.75,25.25,109.35,35.1],"tile_count":ofm["tile_count"],"complete":ofm["complete"],
  "actual_tile_x_range":[min(r["x"] for r in ofm["records"]),max(r["x"] for r in ofm["records"])],
  "actual_tile_y_range":[min(r["y"] for r in ofm["records"]),max(r["y"] for r in ofm["records"])],
  "tile_hashes":"ofm/tiles.json, one exact body SHA256/path/url/bytes and response metadata per PBF; no empty tile success",
  "total_actual_pbf_bytes":ofm["tile_bytes"],
  "TOS_read_explicitly":True,"TOS_url":"https://openfreemap.org/tos/","observed_TOS_last_updated":"2026-12-19",
  "offline_TOS_rule":"No more than 3000 tiles and 50MB per download; <=4 requests and unique UA required. This map area is 1221 tiles, 40,150,351 bytes, actual concurrency<=3.",
  "actual_batch_cells":"Batches <=8 tiles, 3 workers, unique SichuanGuideGeoInput/1.0 UA. Saved checkpoint per tile, retries/resume retained by index.",
  "service_license_notes":"Data retains OSM contributors ODbL and OpenMapTiles visible attribution/CC BY 4.0; code MIT does not waive data obligations. OpenFreeMap attribution optional but retained. Public service has no SLA and permits only allowed offline fetch.",
  "geometry_preservation":"Actual source feature element_id, source layer/tile, extent, all MVT properties and geometry_raw retained. WGS84 decoded from tile-local geometry against z/x/y, no manual point generation.",
  "uncropped_buffer":"Z10 generalized per-tile geometry remains uncut/unmerged; duplicate river/city and peak features occurring on tile boundaries are intentional padded-source coverage, not fake unique objects. Builder should spatially filter and may dedupe only after keeping provenance.",
  "source_count_in_scanned_layers":geo["source_features"],
  "selected_features":geo["outputs"],
  "river_and_city_validation":"22 target name keys: seven rivers,21 prefecture seats. Actual source exact names in water/waterway/water_name; city Point by exact name, or original name:zh+class=city+capital=5 for bilingual autonomous prefecture city labels. No handmade geocoding."
 },
 "explicit_upstream_documents":docs,
 "self_validate":audit,
 "actual_download_batches":batches,
 "terrain_outlier_full_validation":"research/terrain-validation.json",
 "autonomous_prefecture_matching_evidence":"research/prefecture-seat-evidence.json",
 "limitations":["DataV and OSM use intentionally distinct coordinate systems: GCJ-02 raw inputs for DataV, WGS84 decoded MVT. Build stage may finally choose iterative convert DataV to WGS84, not before preservation.","Full OSM tags beyond actual MVT are not claimed; only all original MVT props are retained, never guessed refs/OSM global IDs.","Feature-summary counts include tile fragments/buffer repeats and padded-world neighbours, not counts of unique Sichuan physical objects.","data authentication success DOES NOT resolve DataV license procurement/redistribution risk.",],
 "artifact_json_sha256":artifacts
}
write_json(ROOT/"research"/"geo-sources.json",record)
print(record["data_authenticity_status"],record["ofm"]["total_actual_pbf_bytes"],record["terrain"]["imagery_counts"])
print(ROOT/"research"/"geo-sources.json")
