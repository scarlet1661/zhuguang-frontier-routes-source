"""Classify captured camera directions before spending renders on the new mother rock.

This tests view suitability, not candidate geometry, occlusion, or gameplay.
"""
import hashlib
import itertools
import json
import math
import re
from pathlib import Path
import numpy as np

L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/Foundation574'
def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d): p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def xyz(s): return np.array([float(x) for x in re.findall(r'[-+]?\d+(?:\.\d+)?',s)])

def ue_basis(angles):
    pitch,yaw,roll=np.deg2rad(angles)
    sp,cp=math.sin(pitch),math.cos(pitch)
    sy,cy=math.sin(yaw),math.cos(yaw)
    sr,cr=math.sin(roll),math.cos(roll)
    return np.array([[cp*cy,cp*sy,sp],
        [sr*sp*cy-cr*sy,sr*sp*sy+cr*cy,-sr*cp],
        [-(cr*sp*cy+sr*sy),cy*sr-cr*sp*sy,cr*cp]])

def main():
    src=E/'actual-views.json';contract=L/'Docs/ArtContracts/ART-WORLD-14-mother-rock-main574.json'
    scope=read(contract)['main']['designEnvelopeMetres']
    corners=np.array(list(itertools.product(*zip(scope['min'],scope['max']))))*100
    rows=[]
    for c in read(src)['cameras']:
        assert sha(Path(c['receipt']['path']))==c['receipt']['sha256']
        assert sha(Path(c['image']['path']))==c['image']['sha256']
        parts=c['siteRoot'].split('|');root_position=xyz(parts[0]);root_basis=ue_basis(xyz(parts[1]))
        assert np.max(np.abs(xyz(parts[2])-1))<1e-8
        eye=(xyz(c['camera'])-root_position)@root_basis.T
        error=float(np.max(np.abs(eye-xyz(c['siteCameraCm']))))
        assert error<.005,('root/camera conversion contradicts independent native recorded site camera',error)
        world_view_basis=ue_basis(xyz(c['rotation']));site_view_basis=world_view_basis@root_basis.T
        assert np.max(np.abs(site_view_basis@site_view_basis.T-np.eye(3)))<1e-9
        q=(corners-eye)@site_view_basis.T
        direction=-eye/np.linalg.norm(eye)
        angle=math.degrees(math.acos(np.clip(direction@site_view_basis[0],-1,1)))
        behind=bool(q[:,0].max()<0)
        rows.append(dict(height=c['height'],image=c['image'],siteEyeCm=eye.tolist(),
            siteForward=site_view_basis[0].tolist(),nativeCameraConversionErrorCm=error,
            angleToSiteCentreDeg=angle,envelopeCameraDepthRangeMetres=(np.array([q[:,0].min(),q[:,0].max()])*.01).tolist(),
            entireAuthorizedEnvelopeBehindCamera=behind,
            use='orientation evidence only; not a mother-rock benefit view' if behind else 'front-facing candidate view; actual occlusion and normal framing still require review'))
    assert len(rows)==6
    # A camera looking away from the entire permitted build region cannot be
    # improved by changing geometry inside that region. This is a full convex
    # envelope proof, not a handful of ray samples through a proposed mesh.
    assert all(r['entireAuthorizedEnvelopeBehindCamera']==('approach-cockpit' in r['image']['path']) for r in rows)
    result=dict(task='MAIN574',passed=True,source=dict(path=str(src),sha256=sha(src)),
        contract=dict(path=str(contract),sha256=sha(contract)),views=rows,
        scope='Actual existing native cameras plus a convex search envelope. No new geometry or light simulated.',
        consequence='Keep original cockpit screenshots as orientation evidence. Capture cockpit after target enters the actual forward field of view; do not rotate world/rock/ship or prescribe a fake frontal camera to pass.',
        upcomingCapture=dict(route='same ordinary hub to belt_mine',
            required=['near actual +X approach, ordinary exterior with declared player orbit',
                      'seated view only at an actual route/head-look state where the site is in the viewport; record a visibility limitation if none exists, never force a different ship/world attitude',
                      'berth-side reachable view of rock/platform connection, if ordinary berth camera is occluded'],
            maximumPairedImages=12, resolutions=[720,1080],
            conditions='same binary and pose before/after, unchanged lighting/exposure, synthetic save; do not count a fully occluded image as benefit'),
        installed=False,gpuVerified=False)
    write(E/'camera-suitability.json',result)
    print([(r['height'],Path(r['image']['path']).name,round(r['angleToSiteCentreDeg'],2),r['entireAuthorizedEnvelopeBehindCamera']) for r in rows])

if __name__=='__main__':main()
