"""Build the publication map, dated image plates and offline viewer layers."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from prepare import read,radar,half
from scipy import ndimage as ndi
p=Path('results')
v=Path('views')
v.mkdir(exist_ok=True)
s=json.loads((p/'summary.json').read_text())
ink='#142f42'
muted='#476274'
colors=['#e7eae5','#d65815','#174b80','#63b9be']
def font(n,b=False):
    for path in (['C:/Windows/Fonts/arialbd.ttf','DejaVuSans-Bold.ttf','/System/Library/Fonts/Supplemental/Arial Bold.ttf'] if b else ['C:/Windows/Fonts/arial.ttf','DejaVuSans.ttf','/System/Library/Fonts/Supplemental/Arial.ttf']):
        try:return ImageFont.truetype(path,n)
        except OSError:pass
    return ImageFont.load_default(size=n)
def text(x,y,t,n=24,b=False,c=ink):
    d.text((x,y),t,font=font(n,b),fill=c)
def key(x,y,c,t):
    d.rectangle((x,y+2,x+24,y+26),fill=c,outline='#86959b')
    text(x+39,y,t,23)
def bar(x,y,length):
    d.rectangle((x,y,x+length,y+6),fill=ink)
    text(x+length+12,y-11,'2 km',21)
def rgb(c):return tuple(bytes.fromhex(c[1:]))
def categorical(a,cs):
    z=np.full((*a.shape,3),255,'uint8')
    for k,c in enumerate(cs):z[a==k]=rgb(c)
    return Image.fromarray(z)
def panel(path,im):im.save(v/(path+'.png'))
mask=read(p/'flood-extent.tif')[0]
area=read('inputs/area.tif')[0]>0
m=categorical(mask,colors)
coast=read(p/'coastal-context.tif')[0]==1
marine=coast&(mask==2)
a=np.array(m);a[marine]=rgb('#7d94b2');m=Image.fromarray(a)
panel('extent',m)
x=read('inputs/radar.tif').reshape(6,2,*area.shape)
def gray(a):
    z=np.clip((a.astype(float)/100+25)/25*255,0,255).astype('uint8')
    z[~area|(a==-32768)]=255
    return Image.fromarray(z).convert('RGB')
panel('post',gray(read('inputs/post.tif')[0]))
for date,a in zip(radar,x):panel(date,gray(a[0]))
base=gray(np.median(x[:3,0],axis=0))
panel('baseline',base)
recent=read(p/'recent-change.tif')[0]
panel('recent',categorical(recent,['#e7eae5','#d65815']))
panel('first',categorical(read(p/'first-observed.tif')[0],['#e7eae5','#d65815']))
panel('follow',categorical(read(p/'follow-up.tif')[0],['#d49e37','#087b79']))
cmp=read(p/'optical-comparison.tif')[0]
compare=categorical(cmp,['#e5e7e4','#d06e15','#70509e','#00706f'])
panel('comparison',compare)
def optical(d):
    b,g,r,n,s,c=read('inputs/'+d+'.tif').astype(float)
    z=np.clip(np.stack([r,g,b],axis=-1)/2900,0,1)**.72
    z[half(area)<1]=1
    return Image.fromarray((255*z).astype('uint8'))
for date in ['20180223','20180330','20180424','20180822']:panel(date+'rgb',optical(date))
im=Image.new('RGB',(1760,1290),'white')
d=ImageDraw.Draw(im)
text(50,34,'KERALA     /     KUTTANAD                                     SENTINEL-1A     /     21 AUGUST 2018     /     00:41 UTC',22,True,muted)
text(48,79,'Potential inundation in the Kuttanad lowlands',52,True)
im.paste(m,(12,150))
text(64,158,'76.32° E',20);text(1050,158,'76.42° E',20)
text(1169,199,'9.50° N',18);text(1169,1061,'9.42° N',18)
text(1308,192,'DRY-SEASON COMPARISON',22,True,muted)
text(1304,240,f"{s['classes'][1]['km2']:.2f} km²",63,True,'#b44410')
text(1308,331,'Potential inundation on 21 August',23)
text(1308,369,f"{s['classes'][1]['percent_valid']:.2f}% of assessed land and water",22)
for i,(k,t) in enumerate([(1,'Potential inundation'),(2,'Likely persistent or frequent water'),(3,'Other water, change uncertain'),(0,'No dual-band water signal')]):
    y=459+i*98
    key(1308,y,colors[k],t)
    text(1347,y+34,format(s['classes'][k]['km2'],'.2f')+' km²',23,True)
key(1308,850,'#7d94b2','Coastal share of blue class (5.22 km²)')
key(1308,894,'#ffffff','Outside window or unassessed')
text(1308,953,f"{s['recent_subset_km2']:.2f} km² also shows a marked",24,True)
text(1308,986,'change since 9 August.',24,True)
text(1308,1034,'The satellite missed the peak period.',22)
text(1308,1067,'Seasonal water can resemble flooding.',22)
bar(68,1148,200)
text(823,1130,'Grid north ↑     WGS 84 / UTM 43N     10 m spacing',21)
d.line((50,1190,1708,1190),fill='#c4ced0',width=2)
text(50,1209,'Baseline: median of 22 February, 30 March and 23 April 2018. Areas use valid pixel counts. Historical screening only.',22)
text(50,1244,'Modified Copernicus Sentinel data (2018) processed by Microsoft Planetary Computer. Water context: EC JRC / Google Global Surface Water v1.3.',19,False,muted)
im.save(p/'flood-map.png')
im=Image.new('RGB',(1580,1480),'white');d=ImageDraw.Draw(im)
text(36,28,'How the radar signal changed',47,True)
text(38,96,'Sentinel-1A   /   descending track 165   /   VV gamma-zero   /   2018',25,False,muted)
for k,date in enumerate(radar):
    col,row=k%3,k//3
    xx,yy=30+col*510,166+row*450
    label=['22 February','30 March','23 April','28 July','9 August','21 August'][k]
    text(xx+16,yy,label,28,True)
    im.paste(gray(x[k,0]).resize((480,396)),(xx,yy+34))
text(45,1072,'All panels share the same scale. Black indicates −25 dB or below and white indicates 0 dB or above.',24)
text(45,1113,'Dark areas may be smooth water, wet fields or radar shadow. Both VV and VH enter the detection rule.',24)
bar(47,1196,80);text(235,1181,'Grid north ↑      76.32–76.42° E, 9.42–9.50° N',22)
text(45,1250,'The February–April observations form the baseline. Flooding had already been reported by July.',25,True)
text(45,1300,'There is no local Sentinel-1 observation from 10 through 20 August. The final panel shows later conditions.',24)
text(45,1390,'Contains modified Copernicus Sentinel data (2018), processed by Microsoft Planetary Computer.',21,False,muted)
im.save(p/'radar-dates.png')
im=Image.new('RGB',(1560,1320),'white');d=ImageDraw.Draw(im)
text(38,28,'Where the optical and radar changes agree',45,True)
text(40,94,'Sentinel-2 surface reflectance and a comparison on the 20 m grid   /   Kuttanad, 2018',23,False,muted)
for i,(title,pic) in enumerate([('23 February  ·  baseline example',optical('20180223')),('22 August  ·  clouds retained for context',optical('20180822')),('Water expansion  ·  paired clear cells',compare)]):
    xx,yy=38+(i%2)*752,153+(i//2)*569
    text(xx+12,yy,title,26,True)
    im.paste(pic.resize((620,512),Image.Resampling.NEAREST),(xx+34,yy+31))
text(804,766,'36.51 km² could be compared',32,True)
for i,(c,t) in enumerate([('#00706f','Both sensors show expansion'),('#d06e15','Radar only'),('#70509e','Optical only'),('#e5e7e4','Neither shows expansion'),('#ffffff','No paired comparison')]):key(805,834+i*48,c,t)
text(805,1100,'Optical change uses at least two clear dry-season dates.',23)
text(805,1140,'The event images are about 28 hours apart.',23)
text(805,1180,'Agreement measures consistency between sensors.',23)
text(40,1270,'Grid north ↑     Same footprint in every panel. Contains modified Copernicus Sentinel data (2018).',21,False,muted)
im.save(p/'optical-check.png')

