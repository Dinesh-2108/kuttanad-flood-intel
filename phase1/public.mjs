import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
import {NetCDFReader} from 'netcdfjs'
import shapefile from 'shapefile'
import * as turf from '@turf/turf'
const save=(n,d)=>fs.writeFileSync(n,JSON.stringify(d,null,2)+'\n')
const cache=process.argv[2]||'cache'
fs.mkdirSync(cache,{recursive:true})
async function file(n,url,options){
 const path=cache+'/'+n
 if(!fs.existsSync(path)){
  const response=await fetch(url,options)
  if(!response.ok)throw Error(n+' HTTP '+response.status)
  fs.writeFileSync(path,new Uint8Array(await response.arrayBuffer()))
 }
 return path
}
const json=async(...args)=>JSON.parse(fs.readFileSync(await file(...args)))
const im=new NetCDFReader(fs.readFileSync(await file('imdnc','https://imdpune.gov.in/cmpg/Griddata/RF25.php',{method:'POST',body:new URLSearchParams({RF25:'2018'})})))
const [xs,ys,days,rain]=['LONGITUDE','LATITUDE','TIME','RAINFALL'].map(n=>im.getDataVariable(n))
let lines=['IMD_date,longitude_E,latitude_N,rain_mm,quality']
for(let [k,t] of days.entries()){
 let date=new Date(Date.UTC(1900,11,31)+t*86400000).toISOString().slice(0,10)
 if(date<'2018-08-01'||date>'2018-08-23')continue
 for(let [j,y] of ys.entries())for(let [i,x] of xs.entries()){
  if(![76.25,76.5].includes(x)||y!==9.5)continue
  let v=rain[k][j*xs.length+i],ok=Number.isFinite(v)&&v>=0
  lines.push([date,x,y,ok?v:'',ok?'finite_nonnegative':'missing_or_invalid'].join(','))
 }
}
if(lines.length!==47)throw Error('IMD grid or date mismatch')
fs.writeFileSync('rainfall.csv',lines.join('\n')+'\n')
for(let [s,version,minutes] of [['GPM_3IMERGHH','07',30],['SPL3SMP','009',1440]]){
 let url='https://cmr.earthdata.nasa.gov/search/granules.json?short_name='+s+'&version='+version+'&temporal=2018-08-01T00:00:00Z,2018-08-23T23:59:59Z&bounding_box=76.32,9.42,76.42,9.50&page_size=1500'
 let g=(await json(s+'all',url)).feed.entry,slots=new Set(g.map(x=>Date.parse(x.time_start)))
 if(slots.size!==g.length||g.length!==23*1440/minutes)throw Error('Unexpected granule count')
 for(let k=0;k<g.length;k++)if(!slots.has(Date.UTC(2018,7,1)+k*minutes*60000))throw Error('Gap')
 fs.writeFileSync(s+'-coverage.csv',['start_UTC,end_UTC,concept_id,title',...g.map(x=>[x.time_start,x.time_end,x.id,x.title].join(','))].join('\n')+'\n')
}
const zip=await file('hy8','https://data.hydrosheds.org/file/hydrobasins/standard/hybas_as_lev08_v1c.zip')
execFileSync('tar',['-xf',zip,'-C',cache])
const d=await shapefile.read(cache+'/hybas_as_lev08_v1c.shp')
const sinks=[4080029720,4080029750,4080029730]
const parts=d.features.filter(f=>sinks.includes(f.properties.NEXT_SINK))
save('catchments.geojson',turf.featureCollection(parts))
for(let id of sinks)console.log(id,parts.filter(f=>f.properties.NEXT_SINK===id).length,turf.bbox(turf.featureCollection(parts.filter(f=>f.properties.NEXT_SINK===id))))
let evidence={}
for(let [key,host,set] of [['ec','ecds','tigge-forecasts'],['glo','ewds','cems-glofas-reforecast']]){
 let endpoint='https://'+(key==='ec'?'ecds.ecmwf.int':'ewds.climate.copernicus.eu')+'/api/catalogue/v1/collections/'+set
 let link=(await json(key,endpoint)).links.find(l=>l.href.includes('/constraints_')).href
 let choices=await json(key+'C',link)
 for(let day of ['13','17']){
  let request=key==='ec'?{origin:'ecmwf',year:'2018',month:'08',day,time:'00:00',level_type:'single_level',variable:['total_precipitation','2_m_temperature'],forecast_type:'control_forecast',leadtime_hour:['24','48','72']}:{system_version:'version_4_0',product_type:'control_reforecast',timespan:'time_mean',variable:'average_river_discharge_in_the_last_24_hours',year:'2025',month:'08',day,hyear:'2018',hmonth:'08',hday:day,leadtime_hour:['24','48','72']}
  let match=choices.find(c=>Object.entries(request).every(([k,v])=>[v].flat().every(z=>c[k]?.includes(z))))
  if(!match)throw Error('Check catalogue '+key+day)
  evidence[key+day]={endpoint,link,request,area_NWSE:[11,75,8,78],matching_constraints:match}
 }
}
save('forecast-selections.json',evidence)

