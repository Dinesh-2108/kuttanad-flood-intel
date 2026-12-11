import fs from 'node:fs'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const read=n=>fs.readFileSync(n,'utf8').trim(),json=n=>JSON.parse(read(n)),rows=n=>read(n).split(/\r?\n/).slice(1)
for(let [n,w,h,x,y,step] of [['terrain',32,32,76.37,9.46-31/3600,1/3600],['window',361,289,76.32,9.42,1/3600],['vv',256,256,649220,1044720,10],['vh',256,256,649220,1044720,10]]){
 const lines=read(n+'.asc').split(/\r?\n/),header=lines.splice(0,6).map(s=>Number(s.split(/\s+/)[1]))
 assert.deepEqual(header.slice(0,2),[w,h])
 for(let [k,v] of [x,y,step].entries())assert(Math.abs(header[k+2]-v)<1e-10)
 assert.equal(lines.length,h)
 let a=lines.flatMap(s=>{let r=s.split(/\s+/).map(Number);assert.equal(r.length,w);return r})
 assert(a.every(v=>Number.isFinite(v)&&v!==header[5]&&(step!==10||v>0)))
 assert(read(n+'.prj').includes(step===10?'32643':'WGS 84'))
 console.log(n,a.length,Math.min(...a),Math.max(...a))
}
for(let [s,m] of [['GPM_3IMERGHH',30],['SPL3SMP',1440]]){
 let a=rows(s+'-coverage.csv').map(x=>Date.parse(x.split(',')[0])).sort((a,b)=>a-b)
 assert.equal(a.length,23*1440/m)
 a.forEach((v,k)=>assert.equal(v,Date.UTC(2018,7,1)+k*m*60000))
 console.log(s,a.length,'catalogue slots')
}
let rain=rows('rainfall.csv')
assert.equal(rain.length,46)
rain.forEach((s,k)=>{let [d,x,y,v,q]=s.split(',');assert.equal(d,new Date(Date.UTC(2018,7,1+Math.floor(k/2))).toISOString().slice(0,10));assert.equal(+x,k%2?76.5:76.25);assert.equal(+y,9.5);assert(v!==''&&Number.isFinite(+v)&&+v>=0&&q==='finite_nonnegative')})
assert.equal(rows('inventory.csv').length,27)
assert.equal(rows('cwc-observations.csv').length,7)
let scenes=rows('scenes.csv')
assert.equal(scenes.length,8)
for(let line of scenes){let [id,date]=line.split(',');assert.equal(json(id+'.json').properties.start_datetime,date);assert(!(date>='2018-08-10'&&date<'2018-08-21'))}
assert.equal(json('footprints.geojson').features.length,9)
let groups=json('catchments.geojson').features.map(f=>f.properties.NEXT_SINK)
assert.deepEqual([4080029720,4080029750,4080029730].map(id=>groups.filter(x=>x===id).length),[9,1,1])
let forecast=json('forecast-selections.json')
for(let key of ['ec13','ec17','glo13','glo17']){
 let {request,matching_constraints:c}=forecast[key]
 for(let [k,v] of Object.entries(request))assert([v].flat().every(x=>c[k].includes(x)))
}
for(let line of read('SHA256SUMS').split(/\r?\n/)){
 let [hash,name]=line.split('  ')
 assert.equal(createHash('sha256').update(fs.readFileSync(name)).digest('hex'),hash,'Snapshot differs: '+name)
}
console.log('PASS: grids, rainfall, scene records, drainage groups, catalogue dates, forecast selections and snapshot hashes. Restricted pixels were not tested.')
