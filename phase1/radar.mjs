import fs from 'node:fs'
import {fromUrl} from 'geotiff'
const get=async u=>{let r=await fetch(u);if(!r.ok)throw Error(String(r.status));return r.json()}
let root='https://planetarycomputer.microsoft.com/api/',f=(await get(root+'stac/v1/search?collections=sentinel-1-rtc&bbox=76.32,9.42,76.42,9.50&datetime=2018-08-21T00:00:00Z/2018-08-21T23:59:59Z')).features.find(x=>x.id.includes('004109'))
let token=(await get(root+'sas/v1/token/sentinel-1-rtc')).token
for(let b of ['vv','vh']){
let t=await fromUrl(f.assets[b].href+'?'+token,{blockSize:262144}),i=await t.getImage(),[x,y]=i.getOrigin(),[dx,dy]=i.getResolution()
console.log(x,y,dx,dy,i.getGeoKeys().ProjectedCSTypeGeoKey)
if(dx!==10||dy!==-10||i.getGeoKeys().ProjectedCSTypeGeoKey!==32643)throw Error('grid')
let w=256,l=Math.round((650500-x)/10)-128,h=Math.round((y-1046000)/10)-128
let [a]=await i.readRasters({window:[l,h,l+w,h+w],samples:[0]})
let v=a.filter(z=>Number.isFinite(z)&&z!==-32768)
if(v.length!==a.length)throw Error('Missing pixels')
let rows=['ncols '+w,'nrows '+w,'xllcorner '+(x+l*10),'yllcorner '+(y-(h+w)*10),'cellsize 10','NODATA_value -32768']
for(let k=0;k<w;k++)rows.push(a.slice(k*w,k*w+w).join(' '))
fs.writeFileSync(b+'.asc',rows.join('\n')+'\n')
fs.writeFileSync(b+'.prj','PROJCS["WGS 84 / UTM zone 43N",GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],PARAMETER["latitude_of_origin",0],PARAMETER["central_meridian",75],PARAMETER["scale_factor",0.9996],PARAMETER["false_easting",500000],PARAMETER["false_northing",0],UNIT["metre",1],AUTHORITY["EPSG","32643"]]')
console.log(b,v.length,Math.min(...v),Math.max(...v))
}
