using System;
using System.Collections.Generic;
using System.Linq;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.Game
{
    public sealed class CargoCase
    {
        public double X,Y,Z,Width,Height,Depth;public string Kind,Role,Good,Code;public int Units;
    }
    public sealed class CargoBay
    {
        public int Index,Units;public bool Upper;public List<CargoCase> Cases=new List<CargoCase>();
        public List<Map> Contents=new List<Map>();
    }
    public static class CargoStandard
    {
        public static readonly int[] BayOrder={0,1,3,2,4},BayCapacity={8,8,4,8,4};
        public static List<CargoBay> Plan(Map d)
        {
            var bins=new List<List<Map>>();for(int i=0;i<5;i++)bins.Add(Enumerable.Range(0,BayCapacity[i]).Select(j=>new Map()).ToList());
            var addresses=new List<Tuple<int,int>>();foreach(int bay in BayOrder)for(int i=0;i<BayCapacity[bay];i++)addresses.Add(Tuple.Create(bay,i));
            int contract=D.In(D.S(d,"stage"),"available","delivered","settled")?0:D.I(d,"loaded")*4;
            for(int i=0;i<contract;i++){var at=addresses[i];string order=D.S(d,"order_key");bins[at.Item1][at.Item2]=D.M("kind",order=="bulk"||(order=="greenhouse"&&i<4)?"equipment":order=="medical"?"medical":"supplies","role","contract");}
            // Anchor private cargo at the end of the installed hold. Contracts grow from
            // the opposite end. Releasing a reservation must only expose empty addresses,
            // never move private goods from upgraded racks into the unloading queue.
            var trade=new List<Tuple<int,int>>();for(int i=Economy.Capacity(D.Map(d,"economy"))-1;i>=Math.Max(contract,Economy.Reserved(d));i--)trade.Add(addresses[i]);
            var cells=TradeCells(D.Map(d,"economy"),trade.Count);for(int i=0;i<cells.Count;i++)if(cells[i]!=""){var at=trade[i];bins[at.Item1][at.Item2]=D.M("kind",cells[i]=="medicine"?"medical":"trade","role","trade","good",cells[i]);}
            var result=new List<CargoBay>();for(int i=0;i<5;i++)result.Add(Profile(bins[i],i));return result;
        }
        static List<string> TradeCells(Map e,int count)
        {
            var slots=Enumerable.Repeat("",count).ToList();foreach(Map entry in D.List(e,"ledger")){string kind=D.S(entry,"kind");if(kind!="buy"&&kind!="sell")continue;string good=D.S(entry,"good");for(int u=0;u<D.I(entry,"qty");u++)if(kind=="buy"){int empty=slots.IndexOf("");if(empty<0)slots.Add(good);else slots[empty]=good;}else{int last=slots.LastIndexOf(good);if(last>=0)slots[last]="";}for(int i=count;i<slots.Count;i++)if(slots[i]!=""){int empty=slots.IndexOf("");if(empty>=0&&empty<count){slots[empty]=slots[i];slots[i]="";}}}
            bool exact=Economy.Goods(e).All(g=>slots.Count(s=>s==g)==D.I(D.Map(D.Map(e,"hold"),g),"units"));if(!exact){slots=Enumerable.Repeat("",count).ToList();int cursor=0;foreach(string good in Economy.Goods(e))for(int u=0;u<D.I(D.Map(D.Map(e,"hold"),good),"units")&&cursor<count;u++)slots[cursor++]=good;}
            while(slots.Count<count)slots.Add("");return slots.Take(count).ToList();
        }
        public static CargoBay Profile(List<Map> cells,int index)
        {
            var bay=new CargoBay{Index=index,Upper=index==2||index==4,Contents=cells};var packed=cells.Where(c=>c.Count>0).ToList();for(int i=0;i<packed.Count;){var item=packed[i];bool large=!bay.Upper&&i%4==0&&D.S(item,"kind")=="equipment"&&i+4<=packed.Count&&packed.Skip(i).Take(4).All(p=>D.Equal(p,item));int n=large?4:1,col=i%2,level=bay.Upper?0:(i/2)%2,row=bay.Upper?i/2:i/4;
                bay.Cases.Add(new CargoCase{X=large?0:(col-.5)*.575,Y=.18+level*.535,Z=(row-.5)*.525,Width=large?1.115:.54,Height=large?1.035:.50,Depth=.50,Kind=D.S(item,"kind"),Role=D.S(item,"role"),Good=(string)D.Get(item,"good",""),Code=large?"L-4":"S-1",Units=n});bay.Units+=n;i+=n;
            }return bay;
        }
    }
}
