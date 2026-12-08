STATES=['map-selection','map-refused','map-task']
def metrics(p):
    assert p.get('navigation580') is True and p['passed'] and p['normalEntry']
    assert p['transactionRecovery'] and p['flightHandoff']
    expected={'previewDoesNotWrite','cancelRestores','refusalKeepsRouteAndPreview','pointerConfirm',
              'doubleConfirmDoesNotDepart','heldCDoesNotDepart','diskReopen','taskTargetsPickupOnly',
              'localTaskOpensDetailsOnly','multiOriginOpensRemoteDetails','separateSystem','readOnlyViewOnly','manualHandoff','inFlightViewOnly','chartLayout'}
    assert set(p['checks'])==expected and all(v is True for v in p['checks'].values())
    assert [x['file'] for x in p['samples']]==[s+'.png' for s in STATES]
    selected,failed,task=(x['view'] for x in p['samples'])
    assert selected['previewDestinationId']==failed['previewDestinationId']=='belt_mine'
    assert failed['feedback'] and selected['committedDestinationId']==failed['committedDestinationId']
    assert task['previewDestinationId']=='mine_surface' and task['committedDestinationId']=='belt_mine'
