"""K01. UE 5.9 initializes CachedNumIndices to -1; request retention after allocating storage."""
def install(change, read, unit):
    write='    Made.IndexBuffer.SetIndices(Index,Total>MAX_uint16?EIndexBufferStride::Force32Bit:EIndexBufferStride::Force16Bit);'
    change('CabinPresentation.cpp',(
        '    if(!Made.IndexBuffer.TrySetAllowCPUAccess(true))return nullptr;\n'+write,
        '''    // Preserve a CPU mirror for the trade cutaway and traffic detail levels.
    // A just-constructed buffer reports -1 cached indices and has no storage.
    if(Index.IsEmpty()||Index.Num()%3!=0||Total<=0)return nullptr;
'''+write+'''
    if(!Made.IndexBuffer.TrySetAllowCPUAccess(true) ||
       !Made.IndexBuffer.GetAllowCPUAccess() || Made.IndexBuffer.GetNumIndices()!=Index.Num())return nullptr;
    const auto Stored=Made.IndexBuffer.GetArrayView();
    if(Stored.Num()!=Index.Num()||Stored[0]!=Index[0]||Stored[Stored.Num()-1]!=Index.Last())return nullptr;'''))
