"""MAIN578: pin the source/Unreal UV and tangent-normal conversion before import.

This is an analytic porting check, not shader compilation or visual acceptance.
"""
import hashlib
import json
import math
from pathlib import Path

L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/RockMaterial578'
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')

def ref(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}

def rotated_sample_uv(ue_uv,tiling,angle_degrees,offset):
    # Reverse the FBX importer's V flip, apply the author's mapping, then return
    # to UE texture coordinates. Keeping the 1 matters for noninteger tilings.
    x,y=ue_uv[0]*tiling,(1-ue_uv[1])*tiling
    c,s=math.cos(math.radians(angle_degrees)),math.sin(math.radians(angle_degrees))
    return [c*x-s*y+offset[0],1-(s*x+c*y+offset[1])]

def secondary_normal_xy_ue(sample_dx_xy,angle_degrees):
    # D R(-theta) D = R(+theta). UE Normal texture samples are already signed.
    c,s=math.cos(math.radians(angle_degrees)),math.sin(math.radians(angle_degrees))
    x,y=sample_dx_xy
    return [c*x-s*y,s*x+c*y]

def close(a,b):return max(abs(x-y) for x,y in zip(a,b))<1e-12

def main():
    importer=ENGINE/'Source/Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp'
    shader=ENGINE/'Shaders/Private/Common.ush'
    it=importer.read_text('utf8');st=shader.read_text('utf8')
    assert 'FinalUVVector.Y = 1.f - static_cast<float>(UVVector[1]);' in it
    fragment=st[st.index('MaterialFloat4 UnpackNormalMap('):st.index('MaterialFloat4 UnpackNormalMapVT(')]
    assert 'NormalXY = TextureSample.rg;' in fragment
    assert 'NormalXY = NormalXY * MaterialFloat2(2.0f,2.0f) - MaterialFloat2(1.0f,1.0f);' in fragment
    # Hand-solvable orientation cases catch the two actual porting mistakes.
    assert close(rotated_sample_uv([.25,.25],1,90,[0,0]),[-.75,.75])
    assert close(secondary_normal_xy_ue([1,0],90),[0,1])
    assert close(secondary_normal_xy_ue([0,.3],0),[0,.3])
    report=dict(task='MAIN578',passed=True,kind='Analytic coordinate port only',
        evidence=[ref(importer),ref(shader)],tool=ref(Path(__file__)),
        importer='FBX source UV(u,v) becomes Unreal(u,1-v). No texture FlipGreenChannel requested.',
        normalSampler='UE Normal samples already decode RG from [0,1] to [-1,1] and reconstruct Z; do not decode them a second time.',
        macroSampler='Macro is a linear color/mask sample, so its encoded RG still needs 2*RG-1.',
        uvMapping='baseB=(UE.u,1-UE.v); uvSecondaryB=R(theta)*(baseB*SecondTiling)+SecondOffset; sampleUE=(uvSecondaryB.x,1-uvSecondaryB.y). Macro samples at original UE UV0.',
        normalMapping='Keep primary and macro XY in DirectX/UE orientation. Rotate decoded secondary XY by +theta (equivalent to Blender green-flip, -theta rotation, then final output green-flip). Normalize float3(weighted sum XY,1).',
        equivalentExplicitMapping='If implementing the author Blender equation literally: DX->GL at all inputs, rotate -theta there, then GL->DX once on FINAL output. Do not omit that last conversion.',
        knownCases=[dict(case='UV90',input=[.25,.25],expected=[-.75,.75]),
                    dict(case='normal90',input=[1,0],expected=[0,1]),
                    dict(case='noRotation',input=[0,.3],expected=[0,.3])],
        runtime='No native material has been built; verify final frozen recipe and imported tangent basis before use.',
        compression='For the optional 1K RGBA macro map prefer BC7 linear with alpha retained, within the 12MiB texture budget; uncompressed RGBA8 would exceed that total budget. Inspect native banding before choosing any exception.',
        installed=False,unrealVerified=False,gpuVerified=False)
    (E/'normal-convention.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print('UV/normal port convention pinned against UE source; native/GPU verification outstanding.')

if __name__=='__main__':main()
