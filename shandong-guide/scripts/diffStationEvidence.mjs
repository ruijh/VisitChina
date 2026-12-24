import fs from 'node:fs';
const R=new URL('../',import.meta.url).pathname.slice(1);
const stops=JSON.parse(fs.readFileSync(R+'data/stations-20.json','utf8'));
const rep=JSON.parse(fs.readFileSync(R+'verify/failed-history/static-2026-12-23T04-44-32-413Z.json','utf8'));
const re=/<[^>]+>/g;
for (const x of rep.stationChecks||[]) {
 const s=stops.find(y=>y.id===x.id);
 console.log(JSON.stringify({id:x.id,ok:x.ok,ui:x.evidence.author,source:s.photoMeta.artist,stripped:s.photoMeta.artist.replace(re,''),included:x.evidence.author.includes(s.photoMeta.artist.replace(re,''))}));
}
