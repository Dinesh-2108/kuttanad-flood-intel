import fs from 'node:fs'
import * as t from '@turf/turf'
const read=n=>JSON.parse(fs.readFileSync(n)),save=(n,v)=>fs.writeFileSync(n,JSON.stringify(v,null,2)+'\n')
let a=read('study-area.geojson'),features=[],rows=['id,UTC_start,UTC_end,track,direction,window_percent,CDSE']
for(let [name,start,end] of [['cdry','02-22','02-22'],['july','07-28','07-28'],['cdse','08-01','08-31']]){
 let url='https://stac.dataspace.copernicus.eu/v1/search?collections=sentinel-1-grd&bbox=76.32,9.42,76.42,9.50&datetime=2018-'+start+'T00:00:00Z/2018-'+end+'T23:59:59Z&limit=100'
 let data=process.argv[2]?read(process.argv[2]+'/'+name):await (await fetch(url)).json()
 if(data.links.some(l=>l.rel==='next'))throw Error('More pages returned')
 for(let f of data.features.sort((x,y)=>x.id.localeCompare(y.id))){
  let p=f.properties,link=f.links.find(l=>l.rel==='self').href,frac=t.area(t.intersect(t.featureCollection([a,f])))/t.area(a)
  rows.push([f.id,p.start_datetime,p.end_datetime,p['sat:relative_orbit'],p['sat:orbit_state'],(100*frac).toFixed(4),link].join(','))
  features.push(t.feature(f.geometry,{id:f.id,source:link}))
  save(f.id+'.json',f)
 }
}
features.push(t.feature(read('S2B_43PFL_20180822_1_L2A.json').geometry,{id:'S2B_43PFL_20180822_1_L2A'}))
save('footprints.geojson',t.featureCollection(features))
fs.writeFileSync('scenes.csv',rows.join('\n')+'\n')
