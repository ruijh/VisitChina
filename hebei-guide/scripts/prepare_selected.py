import glob,json,io,hashlib,html,re,os
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[1];items=[]
commons={}
for p in (root/"research/image-meta").glob("*.json"):
 d=json.loads(p.read_text("utf8"));pages=d["result"].get("query",{}).get("pages",[])
 if not pages:continue
 pg=pages[0];ii=pg.get("imageinfo",[{}])[0];em=ii.get("extmetadata",{});clean=lambda k:html.unescape(re.sub("<[^>]+>"," ",em.get(k,{}).get("value",""))).strip()
 commons[d["id"]]={"title":pg["title"],"artist":clean("Artist"),"license":clean("LicenseShortName") or "未确认开放许可","license_url":clean("LicenseUrl") or clean("UsageTerms") or "#","page":ii.get("descriptionurl"),"url":ii.get("url"),"desc":clean("ImageDescription"),"gps_lat":clean("GPSLatitude"),"gps_lng":clean("GPSLongitude"),"categories":clean("Categories")}
notes={"hebei_01":"水心亭三联亭榭与荷塘，经视觉核实对应避暑山庄湖区实景。", "hebei_02":"金山岭长城山脊与敌楼，Commons分类同名长城段。", "hebei_03":"老龙头长城入海主体实景；非山海关关城中心。", "hebei_04":"鹰角石与浅滩观景栈桥，人民图片水印；视觉确认未见鹰角亭；未取得另行商业授权。", "hebei_05":"河北白洋淀荷塘水景，非浙江同名湖泊。", "hebei_06":"西柏坡纪念馆实体建筑，而非中共中央旧址或游客中心。", "hebei_07":"正定隆兴寺宋式建筑群实拍。", "hebei_08":"赵州桥石拱桥实体，非赵县或景区入口泛图。", "hebei_09":"清东陵园区神道/建筑，非市区或其他王朝陵寝。", "hebei_10":"清西陵园区古建筑与陵园，而非独立设施入口。", "hebei_11":"百里峡景区入口广场、地质公园石碑与题字门额；不是峡谷内部照片。", "hebei_12":"人民网白石山恢复开放报道配图，视觉见峰林和悬崖栈道平台；许可未确认。", "hebei_13":"嶂石岩红色砂岩水平层理赤壁及山脊游线，画面核验已通过。", "hebei_14":"桥楼殿石拱桥与跨崖楼阁，摄影水印是井陉发布；非游客中心。", "hebei_15":"广府古城城墙与水系，CC0；坐标另区分古城和镇中心。", "hebei_16":"涉县娲皇宫崖壁古建实拍。", "hebei_17":"北响堂北洞南壁原石佛龛和洞窟空间，非海外博物馆藏造像。", "hebei_18":"临城崆山白云洞洞内实拍，带汇图网水印和摄影ID；未确认开放许可，不表示商业获权。", "hebei_19":"沧州旧铁狮子原物，非狮城公园里复制的新铁狮。", "hebei_20":"太舞雪道、山脚小镇与游客，新闻实拍；许可未确认。"}
for i in range(1,21):
 id=f"hebei_{i:02d}";ext=root/"photos/external-meta"/(id+".json");e=json.loads(ext.read_text("utf8")) if ext.exists() else {}
 external=root/"photos/external-meta"/(id+".json");c=commons.get(id,{});raw=root/"photos/raw"/(id+".jpg")
 if e.get('sourceType')=='commons': c['page']=e.get('page') or c.get('page'); c['license_url']=e.get('license_url') or c.get('license_url'); c['rights_verified']=bool(c.get('license') and not c['license'].startswith('未确认'))
 if not raw.exists:raise SystemExit("Photo file missing "+id)
 with Image.open(raw) as im:im.load();size=list(im.size)
 row={"id":id,"file":id+".jpg","title":c.get("title") or e.get("desc") or e.get("title") or id+"_实景","artist":c.get("artist") or e.get("artist") or "来源页未列独立摄影作者","license":c.get("license") or e.get("license") or "未确认开放许可", "license_url":c.get("license_url") or e.get("license_url","#"),"page":c.get("page") or e.get("page"),"image_url":e.get("image_url") or c.get("url"),"desc":c.get("desc") or e.get("desc") or "河北景区对应实景","note":notes[id],"checked":bool(c or e.get("sha256")),"visual_review":"此前视觉核验结论" if id not in ('hebei_18','hebei_13') else "待对本次 final 文件重新视觉审核","rights_verified":bool(c and c.get("license") and not c["license"].startswith("未确认")),"checked_scope":"checked表示裁源记录与JPG结构核验；visual_review单独标记是否已视觉核对；二者都不表示商业授权。未确认开放许可的商业图库素材不得当已授权成品。","gps_lat":c.get("gps_lat", e.get("gps_lat","")),"gps_lng":c.get("gps_lng", e.get("gps_lng","")),"sha256":hashlib.sha256(raw.read_bytes()).hexdigest(),"decoded_size":size,"bytes":raw.stat().st_size,"source_evidence":e}
 items.append(row)
out=root/"photos/final";out.mkdir(exist_ok=True)
for row in items:(out/row["file"]).write_bytes((root/"photos/raw"/row["file"]).read_bytes())
(root/"photos/selected.json").write_text(json.dumps({"items":items},ensure_ascii=False,indent=2),"utf8")
print("SELECTED",len(items),sum(x.get("visual_permission_review")!="PASS" for x in items),flush=True)
