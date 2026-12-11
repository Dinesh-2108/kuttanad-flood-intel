"""Retrospective open-water change mapping. Run from the project directory."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from prepare import read,write,half,radar,optical,shape
import numpy as np
import scipy.ndimage as ndi
import json,csv,warnings
P=Path('results')
P.mkdir(exist_ok=True)
def table(name,rows):
    with (P/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def km(m): return round(int(m.sum())*.0001,4)
def otsu(x):
    # Find the split maximizing between-class variance in the event histogram.
    edges=np.arange(-450,151)*10
    h=np.histogram(np.clip(x,edges[0],edges[-1]),edges)[0]
    p=h/h.sum()
    w=p.cumsum()[:-1]
    s=(p*(edges[1:]+edges[:-1])/2).cumsum()
    score=np.where((w>0)&(w<1),(s[-1]*w-s[:-1])**2/np.maximum(w*(1-w),1e-20),-1)
    return float(edges[1+np.argmax(score)])/100
def sieve(m,n):
    labels,_=ndi.label(m,np.ones((3,3)))
    return m&(np.bincount(labels.ravel())[labels]>=n)
def scores(ref,pred,ok,label):
    tp,fp,fn,tn=[int((ok&m).sum()) for m in [ref&pred,~ref&pred,ref&~pred,~ref&~pred]]
    def div(a,b):return round(a/b,5) if b else None
    return dict(comparison=label,cells=tp+fp+fn+tn,both_positive=tp,SAR_only=fp,optical_only=fn,both_negative=tn,
                precision=div(tp,tp+fp),recall=div(tp,tp+fn),F1=div(2*tp,2*tp+fp+fn),IoU=div(tp,tp+fp+fn))
def optical_check(mask,event,valid):
    full=half(valid)==1
    candidate=half(mask)>=.5
    water=half(event)>=.5
    observations=[]
    for d in optical:
        b,g,r,n,s,c=read('inputs/'+d+'.tif').astype(float)
        good=np.isin(c,[4,5,6])&(g>0)&(s>0)&(n>0)
        good=ndi.binary_erosion(good,np.ones((3,3)))
        index=(g-s)/np.maximum(g+s,1)
        observations.append(np.where(good,index,np.nan))
    stack=np.stack(observations)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',RuntimeWarning)
        pre=np.nanmedian(stack[:3],axis=0)
    late=stack[3]
    paired=full&np.isfinite(late)&(np.isfinite(stack[:3]).sum(0)>=2)
    checks=[]
    for cut in [0,.1,-.1]:
        change=(pre<=cut)&(late>cut)
        checks.append(scores(change,candidate,paired,'Expansion vs optical MNDWI '+str(cut)))
    checks.append(scores(late>0,water,full&np.isfinite(late),'Event water only vs optical MNDWI 0'))
    table('optical-agreement.csv',checks)
    change=(pre<=0)&(late>0)
    compare=np.where(paired,candidate.astype(int)+2*change.astype(int),255).astype('uint8')
    write(P/'optical-comparison.tif',compare,['0 neither, 1 SAR only, 2 optical only, 3 both, 255 unassessed'],255,palette={0:(229,231,228),1:(208,110,21),2:(112,80,158),3:(0,112,111),255:(255,255,255,0)})
    layers=np.stack([np.where(paired,pre,np.nan),np.where(paired,late,np.nan)])
    write(P/'optical-index.tif',np.nan_to_num(layers,nan=-9999).astype('float32'),['Dry median MNDWI','22 August MNDWI'],-9999)
    return dict(complete_20m_cells=int(full.sum()),clear_counts=dict(zip(optical,[int((full&np.isfinite(x)).sum()) for x in stack])),paired_cells=int(paired.sum()),paired_km2=round(int(paired.sum())*.0004,4),paired_candidate_cells=int((paired&candidate).sum()),total_candidate_cells=int(candidate.sum()),agreement=checks)
def main():
    aoi=read('inputs/area.tif')[0]==1
    raw=read('inputs/radar.tif').reshape(6,2,*shape)
    valid=aoi&(raw!=-32768).all((0,1))
    x=raw.astype('int32')  # Exact centi-dB comparisons at threshold boundaries.
    base=np.median(x[:3],axis=0)
    ev=x[-1]
    occ=read('inputs/occurrence.tif')[0]
    dem=read('inputs/elevation.tif')[0]
    cuts=np.array([otsu(z[valid]) for z in ev])
    def classify(offset=0,drop=3,limit=90,size=25,history=True):
        def wet(v):return valid&(v<np.rint(100*(cuts+offset))[:,None,None]).all(0)
        water=wet(ev)
        recurrent=wet(x[0])&wet(x[1])&wet(x[2])&wet(x[3])
        frequent=(occ>=limit)&(occ<=100)&history
        persistent=water&(frequent|recurrent)
        changed=water&~persistent&~wet(base)&((base-ev)>=100*drop).all(0)
        mapped=sieve(changed,size)
        return mapped,water,persistent,changed,wet
    mapped,water,persistent,changed,wet=classify()
    codes=np.full(shape,255,'uint8')
    codes[valid]=0
    codes[water]=3
    codes[persistent]=2
    codes[mapped]=1
    names=['No dual-band event water signal','Potential inundation relative to dry season','Likely persistent or frequent water','Other event water, change uncertain']
    palette={0:(231,234,229),1:(214,88,21),2:(23,75,128),3:(99,185,190),255:(255,255,255,0)}
    write(P/'flood-extent.tif',codes,['21 August 2018 classes, see classes.csv'],255,palette=palette)
    write(P/'potential-inundation.tif',np.where(valid,mapped,255).astype('uint8'),['1 candidate, 0 outside candidate class, 255 unassessed'],255,palette={0:(238,240,237),1:palette[1],255:palette[255]})
    recent=mapped&~wet(x[4])&((x[4]-ev)>=300).all(0)
    write(P/'recent-change.tif',np.where(valid,recent,255).astype('uint8'),['Subset also showing change since 9 August'],255)
    classes=[dict(code=k,label=n,pixels=int((codes==k).sum()),km2=km(codes==k),percent_valid=round(100*(codes==k).sum()/valid.sum(),3)) for k,n in enumerate(names)]
    table('classes.csv',classes)
    sensitivity=[]
    for name,opts in [('Primary',{}),('Darker event and baseline cutoffs',dict(offset=-1)),('Brighter event and baseline cutoffs',dict(offset=1)),('Smaller required decrease',dict(drop=2)),('Larger required decrease',dict(drop=4)),('No patch filter',dict(size=1)),('Larger patches',dict(size=50)),('Frequent water at 80 percent',dict(limit=80)),('Radar only without JRC',dict(history=False))]:
        m=classify(**opts)[0]
        sensitivity.append(dict(test=name,km2=km(m),difference_km2=round(km(m)-km(mapped),4)))
    table('sensitivity.csv',sensitivity)
    dates=[dict(date=d,water_like_km2=km(wet(v)),overlap_with_final_candidates_km2=km(wet(v)&mapped)) for d,v in zip(radar,x)]
    table('radar-dates.csv',dates)
    report=dict(aoi_km2=km(aoi),valid_km2=km(valid),unknown_inside_km2=km(aoi&~valid),VV_VH_thresholds_dB=cuts.tolist(),classes=classes,event_water_km2=km(water),dry_composite_water_km2=km(wet(base)),recent_subset_km2=km(recent),removed_small_km2=km(changed&~mapped),JRC_unknown_km2=km(valid&(occ>100)),candidate_JRC_unknown_km2=km(mapped&(occ>100)),candidate_elevation_percentiles_10_50_90_m=np.percentile(dem[mapped&(dem!=-9999)],[10,50,90]).round(2).tolist(),dates=dates,sensitivity=sensitivity,optical=optical_check(mapped,water,valid))
    # Report timing evidence separately. A previous dark return may be seasonal.
    past=np.stack([wet(v) for v in x[:5]])
    never=mapped&~past.any(0)
    write(P/'first-observed.tif',np.where(valid,never,255).astype('uint8'),['Candidates with no dual-dark signal on five earlier dates'],255)
    timing=np.where(valid,0,255).astype('uint8')
    timing[mapped]=1
    timing[recent]=2
    timing[never]=3
    timing[never&recent]=4
    write(P/'timing.tif',timing,['0 outside candidates, 1 neither stricter test, 2 recent only, 3 first observed only, 4 both'],255)
    # Separate the large frequent-water component touching the western boundary.
    lab,_=ndi.label(aoi&(occ>=90)&(occ<=100),np.ones((3,3)))
    ids=lab[aoi&~np.roll(aoi,1,axis=1)]
    coast=lab==np.bincount(ids)[1:].argmax()+1
    write(P/'coastal-context.tif',np.where(valid,coast,255).astype('uint8'),['Western connected frequent water proxy'],255)
    post=read('inputs/post.tif')
    covered=valid&(post!=-32768).all(0)
    still=covered&wet(post)
    follow=np.full(shape,255,'uint8')
    follow[covered&mapped]=0
    follow[still&mapped]=1
    write(P/'follow-up.tif',follow,['21 Aug candidates on 27 Aug: 1 still water-like, 0 no longer dual-dark, 255 outside comparison'],255)
    report['timing']=dict(no_earlier_water_km2=km(never),both_stricter_tests_km2=km(never&recent),any_dry_date_water_km2=km(mapped&past[:3].any(0)),no_July_or_9_Aug_water_km2=km(mapped&~past[3:].any(0)))
    report['coast']=dict(proxy_valid_km2=km(coast&valid),persistent_overlap_km2=km(coast&persistent),candidate_overlap_km2=km(coast&mapped))
    report['follow_up']=dict(comparable_window_km2=km(covered),water_like_km2=km(still),candidate_observed_km2=km(covered&mapped),still_water_like_km2=km(still&mapped),lost_signal_km2=km(covered&mapped&~still),candidate_unknown_km2=km(mapped&~covered))
    (P/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()


