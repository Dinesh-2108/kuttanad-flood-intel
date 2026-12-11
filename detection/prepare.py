"""Prepare compact aligned analysis inputs from Planetary Computer range reads."""
from pathlib import Path
import json
import numpy as np
from scipy import ndimage as ndi
import rasterio as rio
from rasterio.transform import Affine
from rasterio.warp import reproject, transform_geom
from rasterio.features import geometry_mask

T=Affine(10,0,644500,0,-10,1051000)
CRS='EPSG:32643'
shape=(990,1200)
radar=['20180222','20180330','20180423','20180728','20180809','20180821']
optical=['20180223','20180330','20180424','20180822']
def write(path,a,names,nd,scale=1,palette=None):
    a=np.asarray(a)
    if a.ndim==2: a=a[None]
    factor=shape[1]//a.shape[-1]
    assert a.shape[1:]==tuple(n//factor for n in shape)
    with rio.open(path,'w',driver='GTiff',width=a.shape[2],height=a.shape[1],
                  count=len(a),dtype=a.dtype,crs=CRS,transform=T*Affine.scale(factor),
                  nodata=nd,compress='deflate',tiled=True,predictor=1 if palette else 2) as ds:
        ds.write(a)
        ds.descriptions=tuple(names)
        ds.scales=[scale]*len(a)
        if palette: ds.write_colormap(1,palette)

def read(path):
    with rio.open(path) as ds: return ds.read()

def raw(date,band):
    p=Path('raw')/(date+'_'+band)
    m=json.loads(p.with_suffix('.json').read_text())
    a=np.fromfile(p.with_suffix('.bin'),{'Float32Array':'<f4','Uint16Array':'<u2','Uint8Array':'u1'}[m['dtype']]).reshape(m['height'],m['width'])
    tr=Affine(*m['transform'])
    if date!='history':
        factor=shape[1]//a.shape[1]
        assert tr==T*Affine.scale(factor) and m['epsg']==32643
    return a,tr

def half(a):
    return a.reshape(495,2,600,2).mean((1,3))

def prepare():
    Path('inputs').mkdir(exist_ok=True)
    geom=json.loads(Path('study-area.geojson').read_text())['geometry']
    aoi=geometry_mask([transform_geom(4326,CRS,geom)],shape,T,invert=True)
    write('inputs/area.tif',aoi.astype('uint8'),['Study window, pixel centre rule'],0)
    bands=[]
    for d in radar:
        for b in ['vv','vh']:
            a,_=raw(d,b)
            valid=np.isfinite(a)&(a>0)
            # Require complete support for the 5 x 5 linear power mean.
            ok=ndi.minimum_filter(valid,5,mode='constant',cval=0)
            z=ndi.uniform_filter(np.where(valid,a,0).astype(float),5)
            db=np.rint(1000*np.log10(np.maximum(z,1e-12)))
            assert np.all(abs(db[ok])<32767)
            bands.append(np.where(ok&aoi,db,-32768).astype('int16'))
    write('inputs/radar.tif',bands,[d+' '+b+' gamma0 dB (stored x100)' for d in radar for b in ['VV','VH']],-32768,.01)
    # Combine the two consecutive descending slices before smoothing.
    post=[]
    for b in ['vv','vh']:
        pair=np.stack([raw('20180827T'+t,b)[0] for t in ['004000','004029']])
        good=np.isfinite(pair)&(pair>0)
        count=good.sum(0)
        power=np.where(good,pair,0).sum(0)/np.maximum(count,1)
        ok=ndi.minimum_filter(count>0,5,mode='constant',cval=0)
        db=np.rint(1000*np.log10(np.maximum(ndi.uniform_filter(power,5),1e-12)))
        post.append(np.where(ok&aoi,db,-32768).astype('int16'))
    write('inputs/post.tif',post,['27 Aug VV dB stored x100','27 Aug VH dB stored x100'],-32768,.01)
    occ,tr=raw('history','occurrence')
    j=np.full(shape,255,'uint8')
    reproject(occ,j,src_transform=tr,src_crs=4326,dst_transform=T,dst_crs=CRS,src_nodata=255,dst_nodata=255)
    j[~aoi]=255
    write('inputs/occurrence.tif',j,['JRC v1.3 occurrence percent, nearest neighbour'],255)
    with rio.open('window.asc') as src:
        dem=np.full(shape,-9999,'float32')
        reproject(src.read(1),dem,src_transform=src.transform,src_crs=4326,dst_transform=T,dst_crs=CRS,src_nodata=-9999,dst_nodata=-9999)
        dem[~aoi]=-9999
        write('inputs/elevation.tif',dem,['GLO-30 surface height m EGM2008, nearest neighbour'],-9999)
    for d in optical:
        out=[]
        for b in ['B02','B03','B04','B08','B11','SCL']:
            a,_=raw(d,b)
            if a.shape==shape:
                a=np.where(half(a==0)>0,0,np.rint(half(a)))
            out.append(a.astype('uint16'))
        write('inputs/'+d+'.tif',out,['Blue','Green','Red','NIR','SWIR1','SCL'],None)
    print('Prepared',aoi.sum(),'study pixels')
if __name__=='__main__': prepare()
