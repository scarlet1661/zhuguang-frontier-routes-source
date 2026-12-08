STATES=['star-overview','star-region-orbit','star-task-focus']
def metrics(p):
    assert p.get('starMap581') is True and p['passed'] and p['normalEntry']
    required={'ordinaryMapEntry','expandRealRegion','actualPointerOrbit','projectionChangesInThreeAxes','wheelZoom','selectionAfterOrbit','cameraSurvivesRebuild','viewOperationsDoNotWrite','taskFocus','resetAndOverview','separateSystems','cancelLeavesRoute','layout'}
    assert set(p['checks'])==required and all(p['checks'].values())
    assert [s['file'] for s in p['samples']]==[s+'.png' for s in STATES]
    overview,region,task=[s['view']['chart'] for s in p['samples']]
    assert overview['focus']=='' and overview['nodeCount']==8
    assert region['focus']=='haven' and region['visibleCount']==3 and region['zoom']>1
    assert task['focus']=='mine_surface' and task['visibleCount']==1
