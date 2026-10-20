using System;
using System.Collections.Generic;
using Map = System.Collections.Generic.Dictionary<string, object>;
namespace Wayfarer.Game
{
    // Faithful source: src/greenhouse.gd. Advances only on committed arrivals.
    public static class Greenhouse
    {
        public const int Required = 8;
        public static Map Initial(int cycle) { return D.M("phase", "shortage", "delivered", 0, "player_units", 0, "opened", cycle, "repair_cycle", -1, "booked", ""); }
        public static int Remaining(Map e) { return e.ContainsKey("frontier") ? Math.Max(0, Required - D.I(D.Map(e, "frontier"), "delivered")) : 0; }
        public static int Unreserved(Map e) { return e.ContainsKey("frontier") && D.S(D.Map(e, "frontier"), "booked") == "" ? Remaining(e) : 0; }
        public static void Supply(Map e, int units, bool player = true)
        {
            if (!e.ContainsKey("frontier")) return;
            var f = D.Map(e, "frontier"); if (D.S(f, "phase") != "shortage") return;
            int used = Math.Min(Remaining(e), units); f["delivered"] = D.I(f, "delivered") + used;
            if (player) f["player_units"] = D.I(f, "player_units") + used;
            if (Remaining(e) == 0) { f["phase"] = "restoring"; f["repair_cycle"] = D.Map(e, "market")["cycle"]; }
        }
        public static void Advance(Map e)
        {
            if (!e.ContainsKey("frontier")) return;
            var f = D.Map(e, "frontier"); int cycle = D.I(D.Map(e, "market"), "cycle");
            if (D.S(f, "phase") == "restoring" && cycle > D.I(f, "repair_cycle")) f["phase"] = "recovered";
            else if (D.S(f, "phase") == "shortage" && D.S(f, "booked") == "" && cycle >= D.I(f, "opened") + 6) Supply(e, Required, false);
        }
        public static bool Offer(Map d)
        {
            var e = D.Map(d, "economy"); return e.ContainsKey("frontier") && Remaining(e) > 0 && D.S(D.Map(e, "frontier"), "booked") == "" && D.In(D.S(D.Map(d, "flight"), "dock"), "haven", "relay");
        }
        public static string Note(Map e)
        {
            if (!e.ContainsKey("frontier")) return ""; var f = D.Map(e, "frontier");
            switch (D.S(f, "phase"))
            {
                case "shortage": return D.S(f, "booked") != "" ? "麦穗站 · 三号温室减产\n补给委托已安排，站员等候交付。缺口已预留，自营配件按常规收购。" : "麦穗站 · 三号温室减产\n尚缺 " + Remaining(e) + "U 工程配件 · 食品出口减少。送达配件投入维修，超额部分常规收购；没有倒计时。";
                case "restoring": return "麦穗站 · 配件到齐，正在恢复\n林禾：站员已接手安装。完成下一段跨站航程后恢复生产，无需驻站等待。";
                case "recovered": return "麦穗站 · 三号温室恢复生产\n" + (D.I(f, "player_units") > 0 ? "林禾：谢谢你送来的配件。" : "港务承运商已送达配件。") + "食品出口库存将随正常航次逐步回升。";
                default: return "";
            }
        }
    }
}
