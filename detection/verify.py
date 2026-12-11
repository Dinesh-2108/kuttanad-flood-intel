"""Independent file, area, chronology and cross-sensor consistency checks."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import csv,json,hashlib
import numpy as np
import rasterio as rio
from rasterio.warp import transform
from scipy import ndimage as ndi
from prepare import read,T,shape,half
from detect import sieve,scores
P=Path('results')
def check(ok,message):
    if not ok: raise ValueError(message)
def main():
    s=json.loads((P/'summary.json').read_text())
    for f in [*P.glob('*.tif'),*Path('inputs').glob('*.tif')]:
        with rio.open(f) as ds:
            k=2 if ds.width==600 else 1
            check(ds.crs.to_epsg()==32643 and ds.transform==T*T.scale(k) and ds.shape==(990//k,1200//k),str(f))
            if f.parent==P:check(ds.nodata==(-9999 if f.name=='optical-index.tif' else 255),'nodata')
    aoi=read('inputs/area.tif')[0]>0
    raw=read('inputs/radar.tif').reshape(6,2,*shape)
    valid=aoi&(raw!=-32768).all((0,1))
    codes=read(P/'flood-extent.tif')[0]
    check(np.array_equal(codes!=255,valid),'coverage')
    check(set(np.unique(codes))=={0,1,2,3,255},'codes')
    for row in s['classes']:
        n=int((codes==row['code']).sum())
        check(n==row['pixels'] and n/10000==row['km2'],'class area')
    mask=codes==1
    check(np.array_equal(read(P/'potential-inundation.tif')[0],np.where(valid,mask,255)),'binary mask')
    cuts=np.rint(np.array(s['VV_VH_thresholds_dB'])*100).astype(int)[:,None,None]
    dark=(raw<cuts).all(1)&valid
    check(np.array_equal((codes>=1)&(codes<=3),dark[-1]),'water partition')
    base=np.median(raw[:3],axis=0)
    occ=read('inputs/occurrence.tif')[0]
    frequent=((occ>=90)&(occ<=100))|dark[:4].all(0)
    check(np.array_equal(codes==2,frequent&dark[-1]),'persistent')
    changed=dark[-1]&~frequent&~(base<cuts).all(0)&((base-raw[-1])>=300).all(0)
    check(np.array_equal(mask,sieve(changed,25)),'reconstructed candidate')
    check(not np.any(mask&(read(P/'coastal-context.tif')[0]==1)),'coast')
    first=mask&~dark[:5].any(0)
    recent=mask&~dark[4]&((raw[4].astype(int)-raw[5])>=300).all(0)
    for name,m in [('first-observed',first),('recent-change',recent)]:
        check(np.array_equal(read(P/(name+'.tif'))[0],np.where(valid,m,255)),name)
    post=read('inputs/post.tif')
    follow=read(P/'follow-up.tif')[0]
    check(np.array_equal(follow,np.where(mask&(post!=-32768).all(0),(post<cuts).all(0),255)),'follow-up')
    comp=read(P/'optical-comparison.tif')[0]
    pre,late=read(P/'optical-index.tif')
    ok=comp!=255
    check(np.array_equal(ok,(pre!=-9999)&(late!=-9999)),'paired support')
    check(np.all(half(valid)[ok]==1),'complete support')
    pred=half(mask)>=.5
    ref=(pre<=0)&(late>0)
    check(np.array_equal(comp[ok],(pred+2*ref)[ok]),'optical classes')
    row=s['optical']['agreement'][0]
    check(scores(ref,pred,ok,row['comparison'])==row,'agreement')
    # Interior examples are intentionally selected for inspection, not random validation.
    examples=[]
    for k,label in enumerate(['Neither','Radar only','Optical only','Both']):
        y,x=np.unravel_index(ndi.distance_transform_edt(comp==k).argmax(),comp.shape)
        east,north=T*(2*x+1,2*y+1)
        lon,lat=transform(32643,4326,[east],[north])
        examples.append([label,round(lon[0],6),round(lat[0],6),east,north,round(float(pre[y,x]),4),round(float(late[y,x]),4),int(mask[2*y:2*y+2,2*x:2*x+2].sum())])
    with (P/'inspection-points.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['comparison','longitude','latitude','east_43N','north_43N','dry_MNDWI','event_MNDWI','candidate_pixels_of_4']);w.writerows(examples)
    toy=np.eye(5,dtype=bool)
    check(sieve(toy,5).sum()==5 and sieve(toy,6).sum()==0,'8-neighbour cutoff')
    check(scores(toy,toy,np.ones_like(toy),'test')['IoU']==1,'perfect agreement')
    check(scores(~toy,toy,np.ones_like(toy),'test')['F1']==0,'disjoint agreement')
    check(scores(toy,toy,np.zeros_like(toy),'test')['IoU'] is None,'empty support')
    if '--snapshot' in sys.argv:
        for line in Path('SHA256SUMS').read_text().splitlines():
            expected,name=line.split('  ',1)
            check(hashlib.sha256(Path(name).read_bytes()).hexdigest()==expected,'snapshot '+name)
    print('PASS | grids, masks, areas, persistence, timing, follow-up, optical support, agreement and synthetic cases')
    print('Valid',valid.sum(),'Candidate',mask.sum(),'Recent',recent.sum(),'First observed',first.sum(),'Paired',ok.sum())
if __name__=='__main__':main()
