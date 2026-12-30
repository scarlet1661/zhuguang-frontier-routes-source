"""Reuse the certified 5.9 cook for native-only changes. Fail closed on any content drift."""
from pathlib import Path
import sys,hashlib,re
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from runtime59 import (EXE,OUT,REL,APP,acceptance_session,materialize,location,inventory,
                       certified,resources,reserve,TemporaryDirectory,digest,load,store,require,proven)
import author59
def stage(v,base='crossing182'):
    if int(v[8:])>=193 and base=='crossing182':base='crossing192'
    elif int(v[8:])==192 and base=='crossing182':base='crossing191'
    with acceptance_session(),reserve('cook',timeout=600):
        player=OUT/(v+'-play')
        cert=proven(v,False)
        binary=player/Path(EXE).name
        ref=load(OUT/(base+'-play/inputs.json'))
        root,listing=certified(base,ref)
        src=REL/(base+'-staged.json')
        old=load(src)
        require(cert['version']==v and not cert['observer'] and digest(binary)==cert['exe'],'invalid binary')
        require(cert['inputs']==cert['playerInputs'] and set(cert['inputs'])==set(ref['inputs']),'different modules')
        for k in ['engine','template','targetEngine','returnLight','zones']:
            require(ref[k]==cert[k],'different '+k)
        changed=[k for k in cert['inputs'] if cert['inputs'][k]!=ref['inputs'][k]]
        require(bool(changed),'unchanged binary inputs')
        for k in changed:
            path=player/'selection'/Path(k).name
            require(path.suffix in {'.cpp','.h','.inl'} and digest(path)==cert['inputs'][k],k)
            # These headers carry plain C++ only; any reflection change demands a new cook.
            if path.suffix=='.h':
                headers={'WayfarerCatalog','WayfarerEconomy','WayfarerSaveStore','WayfarerSession'}
                if path.stem=='WayfarerNpcHaul':
                    decl='bool CharterReady(const Map& E,const FString& Target);\n'
                    text=path.read_text('utf-8-sig')
                    require(text.count(decl)==1 and hashlib.sha256(text.replace(decl,'').encode()).hexdigest()==ref['inputs'][k],
                            'unexpected dispatch contract')
                    headers.add(path.stem)
                if path.stem=='WayfarerFlight':
                    original=OUT/(base+'-play')/'selection'/path.name
                    decl='    float ManualImpulse=1.f;\n'
                    text=path.read_text('utf-8-sig')
                    require(digest(original)==ref['inputs'][k] and text.count(decl)==1 and
                            text.replace(decl,'')==original.read_text('utf-8-sig'),'unexpected drive binding')
                    headers.add(path.stem)
                if path.stem=='WayfarerCargo' and int(v[8:])>=209:
                    decl='    int FreightSpace(int Slot,int Total) const;\n'
                    if int(v[8:])>=219:decl+='    FString VisibleGood(int Slot) const;\n'
                    if int(v[8:])>=221:decl+='    float ParkingSecondsLeft() const;\n    FString SingleLoad() const;\n'
                    text=path.read_text('utf-8-sig')
                    if int(v[8:])>=223:
                        # FWayfarerCargo is plain C++ with no UHT or save schema.
                        # Only this in-memory interlock sits beside Revision.
                        step=('    enum class EWatchHold : uint8 { Free, Sync, AwaitRelease, Paused };\n'
                              '    EWatchHold DeskHold=EWatchHold::Free;\n')
                        if int(v[8:])>=229:
                            gauge="    int32 OnTruckUnits() const {\n        if(!HasCarrier()||!CarrierVisible)return 0;\n        if(TransferOutbound()&&UnloadPhase()!=EUnloadPhase::LoadedTrip)return 0;\n        return Carrier.Units;\n    }\n"
                            pre_cart=cert['inputs'][k]
                            if int(v[8:])>=269:
                                from frontier.duty_header import PUBLIC,PRIVATE
                                # Non-reflected methods only. Restore the prior exact bytes
                                # before the existing order, rack and cook checks.
                                for sign in (PUBLIC,PRIVATE):
                                    require(text.count(sign)==1,'unexpected cargo watch member')
                                    text=text.replace(sign,'')
                                pre_cart=hashlib.sha256(text.encode()).hexdigest()
                            if int(v[8:])>=244:
                                # The invoice reads the installed ship's immutable bay order.
                                # No asset, reflected type, save field or cargo layout changed.
                                order='    const TArray<int32>& FreightOrder() const{return (CustomRig?Vessel:WFVessel::Kestrel()).LoadOrder;}\n'
                                require(pre_cart=='2c2e1d5fc3ae0ed49b95a45ea2d794cffa9a442b749979c4e671b4d2b9d8fab0'
                                        and text.count(order)==1,'unexpected bay order accessor')
                                text=text.replace(order,'')
                                pre_cart=hashlib.sha256(text.encode()).hexdigest()
                            if int(v[8:])>=235:
                                signatures=('    bool PublicStroke(const WFData::Map&,int32&,int32&,int32&,int32&)const;\n'
                                            '    bool SetWatchTracks(const TArray<FWayfarerCargoTrack>&);\n'
                                            '    bool WatchStone(int32,int32,int32,float);\n')
                                require(pre_cart=='3809745a8b1f25f940c27772880827f697217c7ce9a6fbabfec01db0c4d23a11'
                                        and text.count(signatures)==1,'unknown peer cargo phase methods')
                                text=text.replace(signatures,'')
                                pre_cart=hashlib.sha256(text.encode()).hexdigest()
                            require(pre_cart=='3142b68af9a725ec2a91d04ec965353e816fa7bc82b938da3ee98d5ec32cac59' and
                                    text.count(gauge)==1,'unknown truck readout')
                            text=text.replace(gauge,'')
                        previous=(hashlib.sha256(text.encode()).hexdigest() if int(v[8:])>=229 else cert['inputs'][k])
                        require(previous=='93e4a260c5620d5c9a88343c92bf0717b5bb63fb80fdcee5bd71856fbb2cfbd0'
                                and text.count(step+'    int32 Revision=0;')==1,'unknown cargo hold state')
                        text=text.replace(step,'')
                    require(text.count(decl)==1 and hashlib.sha256(text.replace(decl,'').encode()).hexdigest()==ref['inputs'][k],
                            'unexpected fitted rack binding')
                    headers.add(path.stem)
                if path.stem=='WayfarerHoldPlan298' and int(v[8:])>=209:
                    # Reviewed 192 -> 209 pure Slate paint changes only: capacity in load order,
                    # four equal bays for C03 and conditional carrier text. Pin both sides.
                    require(ref['inputs'][k]=='905e0f6b8e5f14bb8c556f02313e0b15ec3a5660ac2f9b9ef4d36fa5c0839f53'
                            and digest(path)==('b822d678ab934835866e5c1a6f4839a46a64ef611bd1638e2002b96e80315650' if int(v[8:])>=247
                            else '6a56c2fdd6a13e4511fdb0c8e624cc13c1156d1e5a25f9874d3cf773b8747ded' if int(v[8:])>=221
                            else 'aa8e3998ef140fff571effb3326377e814a796089ba0787cb7c695478aaf1a5a' if int(v[8:])>=219
                                               else '7226f59e784a6c012cd9f6ebaa88f248ac30dc348740e24f294c761b11d001de'),
                            'unexpected fitted bay diagram change')
                    headers.add(path.stem)
                elif path.stem=='WayfarerHoldPlan298' and int(v[8:])>=208:
                    original=OUT/(base+'-play')/'selection'/path.name
                    text=path.read_text('utf-8-sig')
                    marker='else if(Due&&Transit)Message=WFLane::StationBrake()||WFLane::AwaitingCrew()?TEXT("待入位"):TEXT("转运中");'
                    require(digest(original)==ref['inputs'][k] and text.count(marker)==1 and
                            text.replace(marker,'else if(Due&&Transit)Message=TEXT("转运中");')==original.read_text('utf-8-sig'),
                            'unexpected bay diagram change')
                    headers.add(path.stem)
                if path.stem=='WayfarerGameplay':
                    original=OUT/(base+'-play')/'selection'/path.name
                    decl=('    void PresentTransfer(const FString& Action,const FString& Completion);\n'
                          if int(v[8:])>=208 and base=='crossing192' else
                          '    bool Prospect(int Op,int Site,int Shift,int Batch);\n')
                    text=path.read_text('utf-8-sig')
                    if int(v[8:])>=280:
                        # Plain non-virtual helper. No reflected fields or layout change.
                        travel='    bool RequestTravel280(bool Manual);\n'
                        require(text.count(travel)==1 and
                                hashlib.sha256(text.encode()).hexdigest()=='b0d6b816232501c5772976f66244e9bd706bbe833b5114c40bcc54a504dc20c8',
                                'unexpected launch control method')
                        text=text.replace(travel,'')
                        require(hashlib.sha256(text.encode()).hexdigest()=='c67d03bee1bd7d12cd0eb8c4f7fb62258bf3a424e8b84b5f84fddf215e60f807',
                                'launch control changed gameplay layout')
                    require(digest(original)==ref['inputs'][k] and text.count(decl)==1 and
                            text.replace(decl,'')==original.read_text('utf-8-sig'),'unexpected gameplay binding')
                    headers.add(path.stem)
                if path.stem=='WayfarerInterface225' and int(v[8:])>=213:
                    decl='    bool Unbooked=false;\n'
                    if int(v[8:])>=219:decl+='    FString Carried;\n'
                    text=path.read_text('utf-8-sig')
                    if int(v[8:])>=229:
                        if int(v[8:])>=278:
                            field='    FString PadReadout;\n'
                            reviewed='76c62df6ca29e439e908d052e72b1012ab30ec2bf001cefd1204056f4bd72b33'
                            if int(v[8:])>=283:
                                reviewed='501ffdfc57514d094dee4d0d72869ae7c76e6b3a712756272d9017dd799dee80'
                                if int(v[8:])>=287:
                                    reviewed='ae144aaf0d45d0577f8de71ab443ef9948232c9f6efa824fb9cb21a4ec642190'
                                    field='    FString PadReadout,PortSignal287,Departure287;\n'
                                counter='    int WaitingUnits=0;\n'
                                due='struct FBay {int Units=0,Capacity=0,Awaiting=0;'
                                require(text.count(counter)==text.count(due)==1,'signed waybill counters')
                                text=text.replace(counter,'').replace(due,'struct FBay {int Units=0,Capacity=0;')
                            require(cert['inputs'][k]==reviewed
                                    and text.count(field)==1,'pad instrument text')
                            text=text.replace(field,'')
                        require(hashlib.sha256(text.encode()).hexdigest()=='080ea21b72f5dd149016aea72c225418c58368cc678cab85b235e1dd85ff73a5' and
                                text.count('Remaining=0,OnTruck=0;')==1,'unknown carrier count')
                        text=text.replace('Remaining=0,OnTruck=0;','Remaining=0;')
                    require(text.count(decl)==1 and hashlib.sha256(text.replace(decl,'').encode()).hexdigest()==ref['inputs'][k],
                            'unexpected berth glass snapshot change')
                    headers.add(path.stem)
                if path.stem=='WayfarerInstrument225':
                    # Reviewed Slate paint + cache invalidation. Pin each actual
                    # version, never accept one version's header on another.
                    # Landing hold indication, same physical screen and layout.
                    # 293 adds the reverse reference on the same non-reflected bezel.
                    # 295 shares one correction and signed-axis paint key between two panels.
                    expected=('5d23f0e883833a897323d409f46685ebbf3a05ea057d5a560721eaaccfed3b05' if int(v[8:])>=295
                              else 'f3e18afbe287578cc4fd21923bc5326394f729e36d852da9a1ab43d64e3926c1' if int(v[8:])>=293
                              else 'b9c083b55259d4988087230e24a8d87cd1e384c4fe8fb9b7f259392c2dd9fae5' if int(v[8:])>=288
                              else 'eb789961681b9998c1d0389da1ba54e95f016e4d5908d9788a037d94812be913' if int(v[8:])>=287
                              else '7be9b5a2d1e0c4d11c74227ff27606c64d17ce05b9abf33b2c2b9646a576dca3' if int(v[8:])>=283
                              else '74b83aa22c4f271cce8cd9527060ab20cfdb28037f1769d2edfc9f78a63d4607' if int(v[8:])>=278
                              else '36fa72d844b10d0d66f8d7ffd36adfc704c331ddb4a140c0b841b35cf9603d8a' if int(v[8:])>=269
                              else '0ae753c2a35fc3cc94312874aad0027fb63adda78941f5f8efda197f0f18bdcc' if int(v[8:])>=268
                      else 'eb871a2b459c4dbecf903c1fdbe51821afb31f674d97e508600db6987d5d59db' if int(v[8:])>=230
                      else 'eb4372144b02c2839c47ab499bebda30b0b4b59054d27a96af047e50f5ab6154' if int(v[8:])>=229
                              else '636c6994be252521b749525bc3103298ae8d588ee39fd05fcc41a4a78440bcb0' if int(v[8:])>=219
                              else '81229343edeb856bfebb024c9a0dfcf78f73290b1317e1633d72fc47708614cc' if int(v[8:])>=217
                              else '37c79686d5c601a978a641c8b025812d8e26c2bc8e4765a1501c8187abd6ec8c' if int(v[8:])>=216
                      else '36ccbc977496854d7a4b3e7db9528bb0aac38136e2123171d1136f2ab3b3399a' if int(v[8:])>=215
                      else 'bdefafc0229f6a55ed593666e22626767918ac6734ed14b3d23d22faa8c94bf8' if int(v[8:])>=213
                              else 'f6e6b288ad444ef997bbd87eb2bfa06e9c828ceb19cc1e3d8e0fcb5e1b4c396c')
                    require(ref['inputs'][k]=='fee1b09b5f8737c7d01df282daed5e199800c5dea2312c282fc11a81a54cde76'
                            and cert['inputs'][k]==expected,
                            'unexpected physical instrument change')
                    headers.add(path.stem)
                if int(v[8:])>=226 and path.stem in ('WayfarerVesselBinding','WayfarerVesselInterior'):
                    # Both are ordinary, non-reflected C++ classes. Accept just
                    # the two pose accessors and the render-only scene argument.
                    from frontier.mixed import BINDING_READOUT,SCENE_SIG
                    text=path.read_text('utf-8-sig')
                    if path.stem=='WayfarerVesselBinding':
                        if int(v[8:])>=235:
                            method='    TArray<FWayfarerCargoTrack> DeliveryTracks() const;\n'
                            require(text.count(method)==1,'missing observer track accessor')
                            text=text.replace(method,'')
                        require(text.count(BINDING_READOUT)==1,'mismatched vessel pose accessors')
                        original=text.replace(BINDING_READOUT,'').replace('\n','\r\n')
                    else:
                        mode=SCENE_SIG+',bool ExteriorOnly=false);'
                        require(text.count(mode)==1,'mismatched exterior-only signature')
                        original=text.replace(mode,SCENE_SIG+');')
                    require(hashlib.sha256(original.encode()).hexdigest()==ref['inputs'][k],
                            'unexpected peer vessel header change')
                    headers.add(path.stem)
                if int(v[8:])>=250 and path.stem=='WayfarerWorkbenchColors':
                    # Palette, button fill and corner radius only. No UObject layout or assets.
                    require(ref['inputs'][k]=='150330224a61b8e41d510d7c1cf39743304d2e225e91f66130b29065e88d93e6' and
                            digest(path)=='9f8007d961638ab40f5f76f81a656bea3784087a2ef5cf0592e2375eba88cc90',
                            'unexpected workbench theme change')
                    headers.add(path.stem)
                if int(v[8:])>=285 and path.stem=='WayfarerEntry':
                    # WFMill forward declarations only. No layout or reflection change.
                    require(ref['inputs'][k]=='f38b0d8563e10b9100fbacf749eb784a69cfeab61a61e00d3d65f66ffa9f8d43' and
                            digest(path)=='9a4dabde22750fbd1b1c39282bd7614f7bdb330d2cd9bc6feed496449f6e72c5',
                            'unexpected berth entry declarations')
                    headers.add(path.stem)
                if int(v[8:])>=273 and path.stem in ('WayfarerQuantumNavigation','WayfarerStellarTransit'):
                    # Pure C++ generated headers, no reflected type. Only the
                    # arrival fix in the route value and its factory change.
                    before,after={
                        'WayfarerQuantumNavigation':('c2277f4312aa951ac1d1b774f5ec2334ef3023deb6f965917aa739c3486f514b',
                                                     'c219b986f8ab129e357d1422c0988093a04d1bd707918138bc9286b0d814d656'),
                        'WayfarerStellarTransit':('d28b7c6ac245d5deccad1ae444932116df46927d8ebf8d90a3e0d078d6079cc7',
                                                  '1f6d303a1bf116bb9dabcb654a338cf375abee8055ddd4c5a7b7e93079ae0da6')
                    }[path.stem]
                    require(ref['inputs'][k]==before and digest(path)==after,'unexpected stellar plan header change')
                    headers.add(path.stem)
                if int(v[8:])>=227 and path.stem=='WayfarerMining':
                    # Only the non-reflected Reserve declaration can differ.
                    from frontier.shared_booking import BEFORE,AFTER
                    text=path.read_text('utf-8-sig')
                    require(text.count(AFTER)==1,'shared freight reserve declaration')
                    original=text.replace(AFTER,BEFORE)
                    require(hashlib.sha256(original.encode()).hexdigest()==ref['inputs'][k],
                            'unexpected mining header change')
                    headers.add(path.stem)
                require(path.stem in headers and
                        not re.search(r'\bU(CLASS|STRUCT|FUNCTION|PROPERTY|ENUM|INTERFACE)\b',path.read_text('utf-8-sig')),k)
        require(inventory(root)==listing,'base cook bytes changed')
        native=load(REL/'native.json')
        # Validate the *existing* immutable art generation by its true name.
        # There is deliberately no 183 art recipe or 183 cook in a code-only build.
        jobs,source=author59.authoring('crossing182' if int(base[8:])>=191 else base)
        require(native['engine']==cert['engine'] and native['recipes']==author59.sig(source),'asset set changed')
        require(author59.hashes(author59.mounted())==native['assets'],'uncertified native content')
        raw=author59.data_files()
        require(author59.hashes(raw)==raw==old['raw'],'loose content changed')
        baked=resources(cert['returnLight'])
        dep=dict(native=digest(REL/'native.json'),recipe=author59.sig({j['task']:j['signature']for j in jobs}),
                 loose={k:hashlib.sha256(b).hexdigest() for k,b in baked.items()})
        require(all(old['inputs'][k]==q for k,q in dep.items()),'different source inputs')
        dst=location(v)
        record=REL/(v+'-staged.json')
        fresh=dict(old,version=v,root=str(dst),source=cert['gameSourceHash'],
                   inputs=dict(dep,player=digest(player/'inputs.json')),hashes={**listing,EXE:cert['exe']},
                   bytes=old['bytes']-int((root/EXE).stat().st_size)+int(binary.stat().st_size),
                   inheritedCook=dict(version=base,receipt=digest(src),codeChanges=changed))
        if dst.exists():
            require(load(record)==fresh and inventory(dst)==fresh['hashes'],'new iteration required')
        else:
            require(dst.resolve()==dst and not record.exists(),'target conflict')
            dst.parent.mkdir(exist_ok=True,parents=True)
            with TemporaryDirectory(dir=dst.parent,prefix='code-')as tmp:
                single=Path(tmp)/'Windows';single.mkdir()
                require(materialize(root,listing,single,binary,cert['exe'])==fresh['hashes'],'incorrect assets')
                single.rename(dst)
            store(record,fresh)
        certified(v,cert)
        print('Same 5.9 cook',base,'=>',v,len(changed),'code-only changes',digest(record))
if __name__=='__main__':stage(*sys.argv[1:])
