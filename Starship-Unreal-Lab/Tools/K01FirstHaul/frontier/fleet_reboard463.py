"""Reboard a hull without a core locker. Adapted from ZG-DESK-125 / reboard125 only."""


def install(change):
    header = '#include "WayfarerColdChain.h"'
    before = '    if(!Equal(V(Condition(D)).Data,Get(Entry,"condition"))||!Replay(E,Entry))return false;'
    after = '    if(Has(C,"ship_drive"))Set(D,"ship_drive",Get(C,"ship_drive"));else D->RemoveField(TEXT("ship_drive"));'
    change('Fleet.cpp',
           (header, header + '\n#include "WayfarerPumpStock.h"'),
           (before, '''    // Validate the outgoing voyage while its own locker is still selected.
    if(WFCold::Broken(D)||!WFPumpStock::Valid(D))return false;
''' + before),
           (after, after + '''
    if(WFPumpStock::Active(D)&&!WFPumpStock::Owned(D)){
        const auto Trip=M(D,"voyage");
        // This is the *closed* trip. Its pump issue/install stay in the ledger
        // under the outgoing ship. They cannot name the new ship's locker.
        // The legacy no-locker reader encodes a completed repair as parts=120.
        // This marker is not a charge: settled invoices read the signed row;
        // accepting a contract or departing starts a fresh voyage.
        if(I(Trip,"pump_install")>0)Set(Trip,"parts",120);
        Trip->RemoveField(TEXT("pump_inventory"));
        Trip->RemoveField(TEXT("pump_install"));
    }'''))
