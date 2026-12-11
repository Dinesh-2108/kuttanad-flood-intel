import fs from 'node:fs'
import {fromFile} from 'geotiff'
let t=await fromFile(process.argv[2]||'terrain-source.tif'),i=await t.getImage()
if(i.getGeoKeys().GeographicTypeGeoKey!==4326||i.getGeoKeys().GTRasterTypeGeoKey!==2||i.getOrigin()[0]!==76||i.getOrigin()[1]!==10||Math.abs(i.getResolution()[0]-1/3600)>1e-12||Math.abs(i.getResolution()[1]+1/3600)>1e-12)throw Error('Unexpected tile')
let [a]=await i.readRasters({window:[1152,1800,1513,2089],samples:[0]})
if(a.some(v=>!Number.isFinite(v)||v===i.getGDALNoData()))throw Error('Invalid elevation')
let rows=['ncols 361','nrows 289','xllcenter 76.32','yllcenter 9.42','cellsize '+1/3600,'NODATA_value -9999']
for(let k=0;k<289;k++)rows.push(a.slice(k*361,k*361+361).join(' '))
fs.writeFileSync('window.asc',rows.join('\n')+'\n')
fs.copyFileSync('terrain.prj','window.prj')
await t.close()
