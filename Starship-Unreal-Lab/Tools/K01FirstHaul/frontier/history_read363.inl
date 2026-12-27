bool Valid(const Map& D){return Reconcile363(D,nullptr);}
bool Statement363(const Map& D,ZGHistory363::Archive& out363){
    const auto e=M(D,"economy");
    const auto src=Make({{"rules",FVerifiedLedger::key(D,e)},{"rows",Get(e,"ledger")},
        {"book",Get(e,"charter")},{"wallet",I(D,"credits")},{"paid",Get(D,"paid")}});
    if(out363.Source&&Equal(V(out363.Source).Data,V(src).Data))return true;
    ZGHistory363::Archive fresh363;
    if(!Reconcile363(D,&fresh363)||!fresh363.reconciled(Partner::read(e))){
        out363={};
        return false;
    }
    fresh363.Source=Clone(src);
    out363=MoveTemp(fresh363);
    return true;
}