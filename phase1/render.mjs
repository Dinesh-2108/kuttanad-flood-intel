import fs from 'node:fs'
const read=n=>fs.readFileSync(n,'utf8').trim()
const data=n=>read(n+'.asc').split('\n').slice(6).join(' ').split(/\s+/).map(Number)
function panel(n){
 let a=data(n),paths=Array(64).fill('')
 for(let k=0;k<a.length;k++){
  let v=Math.max(0,Math.min(63,Math.round((10*Math.log10(a[k])+32)*63/32)))
  paths[v]+='M'+k%256+' '+Math.floor(k/256)+'h1v1h-1z'
 }
 return '<div><b>'+n.toUpperCase()+' polarization</b><svg viewBox="0 0 256 256" shape-rendering="crispEdges">'+paths.map((p,i)=>'<path fill="hsl(0,0%,'+i*100/63+'%)" d="'+p+'"/>').join('')+'</svg></div>'
}
let r=read('rainfall.csv').split('\n').slice(1).map(s=>s.split(','))
let chart='<svg viewBox="0 0 650 215">'
for(let y of [0,40,80,120])chart+='<path stroke="#cad8df" d="M42 '+(175-y*1.25)+'h600"/><text x="5" y="'+(179-y*1.25)+'">'+y+'</text>'
r.forEach(([date,x,y,v],k)=>{
 let d=+date.slice(-2),left=47+(d-1)*26+(k%2)*10
 chart+='<rect x="'+left+'" y="'+(175-v*1.25)+'" width="9" height="'+v*1.25+'" fill="'+(k%2?'#a85820':'#08667a')+'"><title>'+date+' · '+x+'° E · '+Number(v).toFixed(2)+' mm</title></rect>'
 if(!(k%2))chart+='<text x="'+left+'" y="198">'+d+'</text>'
})
let polygons=JSON.parse(read('catchments.geojson')).features
let xy=([x,y])=>[(x-76.2)*485+15,(10-y)*485+5].join(',')
let map='<svg viewBox="0 0 570 500">'+polygons.map(f=>'<path fill="'+({4080029720:'#86c5bf',4080029750:'#a5b7d9',4080029730:'#e5c58a'})[f.properties.NEXT_SINK]+'" stroke="#344e60" stroke-width=".65" fill-rule="evenodd" d="'+(f.geometry.type==='Polygon'?[f.geometry.coordinates]:f.geometry.coordinates).flat().map(r=>'M'+r.map(xy).join('L')+'Z').join('')+'"><title>HydroBASINS '+f.properties.HYBAS_ID+'</title></path>').join('')+'<path d="M'+JSON.parse(read('study-area.geojson')).geometry.coordinates[0].map(xy).join('L')+'Z" fill="none" stroke="#ae1440" stroke-width="4"/></svg>'
fs.writeFileSync('index.html',`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Kuttanad | Phase 1 evidence</title><style>body{max-width:890px;margin:auto;padding:4vw;font:17px/1.55 system-ui;color:#173549;background:#fafcfb}h1{font-size:clamp(30px,5vw,52px);line-height:1.1}h2{margin-top:42px;border-top:1px solid #afc6ca;padding-top:22px}a{color:#006077}svg{display:block;width:100%;font:13px system-ui}.pair{display:grid;grid-template-columns:1fr 1fr;gap:15px}small{letter-spacing:.1em;color:#08667a}strong{color:#08667a}em{color:#a85820}@media(max-width:580px){.pair{display:block}}</style><small>KERALA / PHASE 1 / DATA READINESS</small><h1>Kuttanad during the August 2018 floods</h1><p>Observed data and study boundaries. No flood classification or prediction has been made.</p><a href="README.md">Study notes</a> · <a href="inventory.csv">Inventory</a> · <a href="REVIEW.md">Validation responses</a>
<h2>21 August · Sentinel-1A radar</h2><div class="pair">${panel('vv')}${panel('vh')}</div><p>North is up. Each image spans 2.56 km. Both use the same brightness scale from −32 dB (black) to 0 dB (white), clipped for display. Dark returns may include permanent water. The peak-period acquisition gap runs from 10 through 20 August.</p>
<h2>1–23 August · IMD rainfall in millimetres</h2><strong>76.25° E</strong> &nbsp; <em>76.50° E</em> &nbsp; Both grid centres lie at 9.50° N. Hover for daily values.${chart}</svg>Day of August, as labelled by IMD. These are historical gauge-based grid estimates.
<h2>Regional drainage and local mapping window</h2><div class="pair">${map}<div>The red rectangle marks the study window. North is up. The three colours separate HydroBASINS drainage groups. Hover for polygon IDs.<p>Teal covers the southern group, blue the northern group and ochre the coastal group. The boundaries approximate drainage and omit gate operations.</p><a href="preview.html">Inspect the original terrain patch</a></div></div><p>Contains modified Copernicus Sentinel data (2018), processed by Microsoft Planetary Computer. Rainfall from IMD. Drainage from HydroSHEDS, Lehner and Grill (2013). See the study notes for attribution and limitations.</p></html>`)
