// Keep a palette page in a short world-space interval. The original
        // artist's order can alternate sides of a 400 m spoke in every face.
        // A local group lets Unreal reject whole groups behind the observer,
        // outside a spot light or hidden by the quay. Do not approximate, weld,
        // cut, cull, restamp the atlas or change any navigation triangle.
        if(Finish!=Glass && Finish!=Lamp && Finish!=Frost){
            const auto& Verts=Whole.ProcVertexBuffer;
            auto& Idx=Whole.ProcIndexBuffer;
            auto Cell=[](double Centimetres)->uint32{
                // 2 m cells, 2.048 km range for each parent-local axis.
                uint32 x=uint32(FMath::Clamp(FMath::FloorToInt(Centimetres/200.)+512,0,1023));
                x=(x|(x<<16))&0x030000ffu;
                x=(x|(x<<8))&0x0300f00fu;
                x=(x|(x<<4))&0x030c30c3u;
                return (x|(x<<2))&0x09249249u;
            };
            TArray<uint64> Keys;
            Keys.Reserve(Idx.Num()/3);
            for(int I=0;I<Idx.Num();I+=3){
                const FVector Mid=(Verts[Idx[I]].Position+Verts[Idx[I+1]].Position+Verts[Idx[I+2]].Position)/3.;
                const uint32 Group=Cell(Mid.X)|(Cell(Mid.Y)<<1)|(Cell(Mid.Z)<<2);
                Keys.Add((uint64(Group)<<32)|uint32(I));
            }
            Keys.Sort();
            TArray<uint32> Cells;
            Cells.Reserve(Idx.Num());
            for(const uint64 Key:Keys){
                const int32 t=int32(uint32(Key));
                Cells.Add(Idx[t]);Cells.Add(Idx[t+1]);Cells.Add(Idx[t+2]);
            }
            Valid&=(Idx.Num()==Cells.Num());
            Swap(Idx,Cells);
        }
