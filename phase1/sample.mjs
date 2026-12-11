import fs from 'node:fs'
import {fromFile} from 'geotiff'
const tile='Copernicus_DSM_COG_10_N09_00_E076_00_DEM'
const url='https://copernicus-dem-30m.s3.amazonaws.com/'+tile+'/'+tile+'.tif'
const file=process.argv[2]||'terrain-source.tif'
if(!fs.existsSync(file)){let r=await fetch(url);if(!r.ok)throw Error(r.status);fs.writeFileSync(file,new Uint8Array(await r.arrayBuffer()))}
const t=await fromFile(file),i=await t.getImage(),[x,y]=i.getOrigin(),[dx,dy]=i.getResolution()
if(i.getGeoKeys().GeographicTypeGeoKey!==4326||i.getGeoKeys().GTRasterTypeGeoKey!==2||x!==76||y!==10||Math.abs(dx-1/3600)>1e-12||dy!==-dx)throw Error('Unexpected grid')
const [a]=await i.readRasters({window:[1332,1944,1364,1976],samples:[0]})
if(a.length!==1024||a.some(v=>!Number.isFinite(v)||v===i.getGDALNoData()))throw Error('Invalid sample')
let lines=['ncols 32','nrows 32','xllcenter '+(x+1332*dx),'yllcenter '+(y+1975*dy),'cellsize '+dx,'NODATA_value -9999']
for(let j=0;j<32;j++)lines.push(a.slice(j*32,j*32+32).join(' '))
fs.writeFileSync('terrain.asc',lines.join('\n')+'\n')
fs.writeFileSync('terrain.prj','GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433]]')
const values=fs.readFileSync('terrain.asc','utf8').trim().split('\n').slice(6).join(' ').split(' ').map(Number)
if(values.length!==a.length||values.some((v,k)=>v!==a[k]))throw Error('Round trip failed')
console.log('EPSG:4326, 1024 cells, min/max metres',Math.min(...a),Math.max(...a),'NW centre',x+1332*dx,y+1944*dy)
await t.close()
