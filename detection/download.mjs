import fs from 'node:fs'
import {fromUrl} from 'geotiff'
const base='https://planetarycomputer.microsoft.com/api/'
const get=async url=>{let r=await fetch(url);if(!r.ok)throw Error('HTTP '+r.status);return r.json()}
fs.mkdirSync('raw',{recursive:true})
let records=[]
for(let [collection,dates,bands] of [['sentinel-1-rtc',['20180222','20180330','20180423','20180728','20180809','20180821','20180827T004000','20180827T004029'],['vv','vh']],['sentinel-2-l2a',['20180223','20180330','20180424','20180822'],['SCL','B03','B08','B11','B04','B02']],['jrc-gsw',['history'],['occurrence']]]){
 const hist=collection==='jrc-gsw'
 const url=base+'stac/v1/search?collections='+collection+'&bbox=76.32,9.42,76.42,9.50&limit=100'+(hist?'':'&datetime=2018-02-01T00:00:00Z/2018-08-28T23:59:59Z')
 const items=(await get(url)).features,token=(await get(base+'sas/v1/token/'+collection)).token
 for(let date of dates){
  let f=items.find(x=>hist||x.id.includes(date.length===8?date+'T':date)&&(collection==='sentinel-2-l2a'||x.properties['sat:relative_orbit']===165))
  if(!f)throw Error('Missing '+date)
  for(let band of bands){
   let path='raw/'+date+'_'+band
   if(!fs.existsSync(path+'.json')){
    let t=await fromUrl(f.assets[band].href+'?'+token,{blockSize:262144}),i=await t.getImage(),g=i.getGeoKeys(),epsg=g.ProjectedCSTypeGeoKey||g.GeographicTypeGeoKey
    if(epsg!==(hist?4326:32643)||g.GTRasterTypeGeoKey===2)throw Error('Unexpected grid '+epsg)
    let [x,y]=i.getOrigin(),[dx,dy]=i.getResolution(),[w,s,e,n]=hist?[76.31,9.41,76.43,9.51]:[644500,1041100,656500,1051000]
    let l=Math.floor((w-x)/dx),h=Math.floor((n-y)/dy),r=Math.ceil((e-x)/dx),b=Math.ceil((s-y)/dy)
    let [a]=await i.readRasters({window:[l,h,r,b],samples:[0]})
    fs.writeFileSync(path+'.bin',new Uint8Array(a.buffer,a.byteOffset,a.byteLength))
    let m={date,band,collection,id:f.id,acquired:f.properties.datetime,start:f.properties.start_datetime,end:f.properties.end_datetime,source:f.links.find(l=>l.rel==='self')?.href,asset:f.assets[band].href,cloud:f.properties['eo:cloud_cover'],baseline:f.properties['s2:processing_baseline'],epsg,width:r-l,height:b-h,transform:[dx,0,x+l*dx,0,dy,y+h*dy],dtype:a.constructor.name,nodata:i.getGDALNoData()}
    fs.writeFileSync(path+'.json',JSON.stringify(m,null,2))
   }
   records.push(JSON.parse(fs.readFileSync(path+'.json')))
   console.log(date,band,records.at(-1).dtype)
  }
 }
}
fs.writeFileSync('sources.json',JSON.stringify(records,null,2)+'\n')


