// Sampled once in port space. The height grid, collision and texture coordinates
// are shared with the offline survey. Port locations are resolved by WorldStellar.
struct Catchment {
    static constexpr int N=SCAPE_N;
    static constexpr double Range=SCAPE_EDGE.;
    static void landscape(Metal& Landscape,bool Ore){
        static constexpr int AX[N]={SCAPE_TANGENTS};
        static constexpr double UV[N]={SCAPE_UV};
        static constexpr int Crops[N*N]={PLAINS_CM};
        static constexpr int Cutaway[N*N]={QUARRY_CM};
        const auto* dat=Ore?Cutaway:Crops;
        auto& S=Landscape.Sections[0];
        for(int j=0;j<N;++j)for(int i=0;i<N;++i){
            int k=i+j*N;
            int left=i>0?i-1:i,right=i<N-1?i+1:i;
            int bottom=j>0?j-1:j,top=j<N-1?j+1:j;
            auto T=V3(100.*(AX[right]-AX[left]),0,dat[j*N+right]-dat[j*N+left]).GetSafeNormal();
            auto V=V3(0,100.*(AX[top]-AX[bottom]),dat[top*N+i]-dat[bottom*N+i]).GetSafeNormal();
            S.Vertex.Add(V3(AX[i]*100.,AX[j]*100.,dat[k]));
            S.Normal.Add((T^V).GetSafeNormal());
            S.Tangent.Emplace(T,false);
            S.UV.Emplace(UV[i],UV[j]);
            if(i==N-1||j==N-1)continue;
            if(FMath::Abs(dat[k+1]-dat[k+N])<FMath::Abs(dat[k]-dat[k+N+1])){
                S.Face.Append({k,k+N,k+1});S.Face.Append({k+1,k+N,k+N+1});
            } else {
                S.Face.Append({k,k+N,k+N+1});S.Face.Append({k,k+N+1,k+1});
            }
        }
    }
};
