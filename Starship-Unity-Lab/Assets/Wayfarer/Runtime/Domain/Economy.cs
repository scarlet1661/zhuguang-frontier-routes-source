using System;
using System.Collections.Generic;
using System.Globalization;
using Map = System.Collections.Generic.Dictionary<string, object>;
namespace Wayfarer.Game
{
    // src/economy.gd: preserve per-unit inventory-edge pricing and replay rules.
    public static class Economy
    {
        public const int BaseCapacity = 24;
        public static readonly string[] BaseGoods = { "water", "food", "medicine", "ore" };
        public static readonly string[] AllGoods = { "water", "food", "medicine", "ore", "parts" };
        public static readonly Dictionary<string, string> PortNames = new Dictionary<string, string> { { "haven", "启明港" }, { "relay", "远望站" }, { "meadow", "麦穗站" } };
        public static readonly Dictionary<string, string> Names = new Dictionary<string, string> { { "water", "净水" }, { "food", "食品" }, { "medicine", "药品" }, { "ore", "矿料" }, { "parts", "工程配件" } };
        public static readonly Map Upgrades = D.M("hold", D.M("name", "模块货架", "prices", D.A(900, 1800)), "insulation", D.M("name", "冷藏隔热", "prices", D.A(700, 1400)), "reliability", D.M("name", "冗余控制", "prices", D.A(800, 1600)));
        public static readonly Map Orders = D.M(
            "greenhouse", D.M("name", "温室循环泵补给", "batches", D.A("循环泵组件", "配套管路与备件"), "gross", 1100, "note", "送往麦穗站 · 8U 常温配件 · 一键交付，由站员安装"),
            "relief", D.M("name", "边境补给", "batches", D.A("净水补给", "营养食品", "常温医疗包"), "gross", 1200, "note", "常温委托 · 12 单位 · 留出一半货舱做贸易"),
            "medical", D.M("name", "医疗专送", "batches", D.A("密封医疗箱"), "gross", 900, "note", "冷藏委托 · 4 单位 · 要求 2–8°C"),
            "bulk", D.M("name", "工程物资", "batches", D.A("结构件", "维修组件", "管路组件", "线缆盘", "工程耗材"), "gross", 1700, "note", "重载委托 · 20 单位 · 无需本金，固定收入最高"));
        public static readonly Dictionary<string, Dictionary<string, int[]>> Market = new Dictionary<string, Dictionary<string, int[]>> {
            { "haven", new Dictionary<string, int[]> { {"water",new[]{38,30,48}},{"food",new[]{60,48,40}},{"medicine",new[]{180,145,12}},{"ore",new[]{130,110,12}},{"parts",new[]{95,75,32}} } },
            { "relay", new Dictionary<string, int[]> { {"water",new[]{110,90,12}},{"food",new[]{165,135,16}},{"medicine",new[]{330,270,8}},{"ore",new[]{45,35,60}},{"parts",new[]{115,90,24}} } },
            { "meadow",new Dictionary<string, int[]> { {"water",new[]{65,50,24}},{"food",new[]{38,30,48}},{"medicine",new[]{250,200,10}},{"ore",new[]{85,65,20}},{"parts",new[]{150,120,12}} } }
        };
        public static int Level(Map e, string key)
        {
            int value = 0; foreach (Map entry in D.List(e, "ledger")) if (D.S(entry, "kind") == "upgrade" && Equals(D.Get(entry, "key"), key)) value = D.I(entry, "level"); return value;
        }
        public static int Capacity(Map e) { return BaseCapacity + 4 * Level(e, "hold"); }
        public static Map UpgradeQuote(Map d, string key)
        {
            if (!Upgrades.ContainsKey(key)) return D.Error("未知改装。"); string port = D.S(D.Map(d, "flight"), "dock");
            if (port == "") return D.Error("停靠后才能改装。");
            if (!D.In(D.S(d, "stage"), "available", "settled")) return D.Error("当前委托结算后才能改装；已接单请先完成运输与结算。");
            int current = Level(D.Map(d, "economy"), key); if (current >= 2) return D.Error("已安装最高等级。");
            int price = D.I(D.List(D.Map(Upgrades, key), "prices")[current]);
            if (D.I(d, "credits") < price) return D.Error("需要 " + price + " CR，还差 " + (price - D.I(d, "credits")) + " CR。");
            return D.M("ok", true, "key", key, "level", current + 1, "price", price, "port", port, "revision", D.List(D.Map(d, "economy"), "ledger").Count);
        }
        public static string UpgradeGain(string key, int current)
        {
            if (current == 2) { if (key == "hold") return "已装备 32 U · 比出厂多 8 单位\n工程委托后仍余 12U · 原装仅余 4U"; if (key == "insulation") return "已装备 0.08°C/s 隔热 · 原装 0.18°C/s\n4→8°C 缓冲约 50 秒 · 原装约 22 秒"; if (key == "reliability") return "已装备 10% 冷链可触发航次故障率 · 原装 40%\n下次接单／自由起航生效；事故后下一航次仍无事故"; }
            int next = Math.Min(2, current + 1); double[] rates = { .18, .12, .08 }; int[] faults = { 40, 25, 10 };
            if (key == "hold") return string.Format(CultureInfo.InvariantCulture, "{0} → {1} U · 多装 {2} 单位\n工程委托占 20U，余舱 {3} → {4}U 可做贸易",24+4*current,24+4*next,4*(next-current),4+4*current,4+4*next);
            if (key == "insulation") return string.Format(CultureInfo.InvariantCulture,"故障升温 {0:F2} → {1:F2}°C/s\n4→8°C 缓冲约 {2} → {3} 秒 · 不恢复已损品质",rates[current],rates[next],(int)(4/rates[current]),(int)(4/rates[next]));
            return key == "reliability" ? "冷链可触发航次故障率 " + faults[current] + "% → " + faults[next] + "%\n下次接单／自由起航生效；事故后下一航次仍无事故" : "";
        }
        public static Map Initial(int balance = 0, List<object> paid = null, bool dynamic = true)
        {
            var e = D.M("opening", balance, "legacy_paid", paid == null ? D.A() : new List<object>(paid), "hold", D.M(), "stocks", D.M(), "ledger", D.A());
            foreach (string good in BaseGoods) D.Map(e, "hold")[good] = D.M("units", 0, "cost", 0);
            D.Map(D.Map(e, "hold"), "medicine")["quality"] = 100.0;
            foreach (string port in new[] { "haven", "relay" }) { var stock = D.M(); foreach (string good in BaseGoods) stock[good] = Market[port][good][2]; D.Map(e, "stocks")[port] = stock; }
            if (dynamic) { EnableMarket(e, "haven"); EnableFrontier(e); } return e;
        }
        public static string[] Goods(Map e) { return e.ContainsKey("frontier") ? AllGoods : BaseGoods; }
        public static string[] Stations(Map e) { return e.ContainsKey("frontier") ? new[] { "haven", "relay", "meadow" } : new[] { "haven", "relay" }; }
        public static void EnableFrontier(Map e)
        {
            if (e.ContainsKey("frontier")) return; e["frontier"] = Greenhouse.Initial(D.I(D.Map(e, "market"), "cycle")); D.Map(e, "hold")["parts"] = D.M("units", 0, "cost", 0);
            foreach (string port in new[] { "haven", "relay" }) D.Map(D.Map(e, "stocks"), port)["parts"] = Market[port]["parts"][2];
            var meadow = D.M(); foreach (string good in AllGoods) meadow[good] = Market["meadow"][good][2]; meadow["food"] = 8; meadow["parts"] = 0; D.Map(e, "stocks")["meadow"] = meadow;
            D.List(e, "ledger").Add(D.M("kind", "frontier_open", "delta", 0, "cycle", D.Map(e, "market")["cycle"]));
        }
        public static string Destination(Map d) { string destination = D.S(d, "destination"), dock = D.S(D.Map(d, "flight"), "dock"); return Market.ContainsKey(destination) && destination != dock ? destination : Other(dock); }
        public static void EnableMarket(Map e, string port)
        { if (e.ContainsKey("market")) return; e["market"] = D.M("cycle", 0, "last_port", port); D.List(e, "ledger").Add(D.M("kind", "market_open", "delta", 0, "port", port)); }
        public static string Focus(Map e, string port, int ahead = 0)
        { if (port == "meadow" && Greenhouse.Unreserved(e) > 0) return "parts"; return BaseGoods[((e.ContainsKey("market") ? D.I(D.Map(e, "market"), "cycle") : 0) + ahead + (port == "haven" ? 3 : 0)) % 4]; }
        public static string MarketNote(Map e, string port) { return e.ContainsKey("market") ? "第 " + (D.I(D.Map(e, "market"), "cycle") + 1) + " 轮 · " + Names[Focus(e, port)] + "需求上升" : "旧版固定行情"; }
        public static string Availability(Map e, string port, string good) { double ratio = D.N(D.Map(D.Map(e, "stocks"), port), good) / Market[port][good][2]; return ratio < .6 ? "紧缺" : ratio > 1.3 ? "富余" : "平稳"; }
        public static int UnitPrice(Map e, string port, string good, bool buying, int stock = -1, int supplied = 0)
        {
            int basis = Market[port][good][buying ? 0 : 1]; if (!e.ContainsKey("market")) return basis;
            if (stock < 0) stock = D.I(D.Map(D.Map(e, "stocks"), port), good); int edge = Math.Max(0, stock - (buying ? 1 : 0)), normal = Market[port][good][2];
            double demand = Focus(e, port) == good ? .35 : 0; if (port == "meadow" && good == "parts") demand = Greenhouse.Unreserved(e) > supplied ? .4 : 0;
            double factor = D.Clamp(1 + .45 * (normal - edge) / Math.Max(24.0, normal) + demand, .65, 1.65);
            return Math.Max(1, (int)(buying ? Math.Ceiling(basis * factor) : Math.Floor(basis * factor)));
        }
        public static int TradeTotal(Map e, string port, string good, int qty, bool buying, double quality = 100)
        {
            if (!e.ContainsKey("market")) return (int)Math.Floor(Market[port][good][buying ? 0 : 1] * qty * quality / 100);
            int total = 0; for (int i = 0; i < qty; i++) { int stock = D.I(D.Map(D.Map(e, "stocks"), port), good) + (buying ? -i : i); if (!buying && port == "meadow" && good == "parts") stock -= Math.Min(i, Greenhouse.Unreserved(e)); total += (int)Math.Floor(UnitPrice(e, port, good, buying, stock, buying ? 0 : i) * quality / 100); } return total;
        }
        public static int SaleTotal(Map d, string port, string good) { var e = D.Map(d, "economy"); return TradeTotal(e, port, good, D.I(D.Map(D.Map(e, "hold"), good), "units"), false, good == "medicine" ? D.N(D.Map(D.Map(e, "hold"), "medicine"), "quality") : 100); }
        public static Map ProjectedMarket(Map e, string port)
        {
            if (!e.ContainsKey("market") || D.S(D.Map(e, "market"), "last_port") == port) return e;
            var p = D.M("market", GameJson.Clone(D.Map(e, "market")), "stocks", GameJson.Clone(D.Map(e, "stocks")), "ledger", D.A()); if (e.ContainsKey("frontier")) p["frontier"] = GameJson.Clone(D.Map(e, "frontier")); AdvanceMarket(p, port); return p;
        }
        public static int ProjectedSaleTotal(Map d, string port, string good) { var e = D.Map(d, "economy"); return TradeTotal(ProjectedMarket(e, port), port, good, D.I(D.Map(D.Map(e, "hold"), good), "units"), false, good == "medicine" ? D.N(D.Map(D.Map(e, "hold"), "medicine"), "quality") : 100); }
        public static double BreakEven(Map e, string port, int qty, int cost)
        { if (TradeTotal(e, port, "medicine", qty, false) < cost) return -1; int low = 0, high = 1000; while (low < high) { int mid = (low + high) / 2; if (TradeTotal(e, port, "medicine", qty, false, mid / 10.0) >= cost) high = mid; else low = mid + 1; } return low / 10.0; }
        public static bool AdvanceMarket(Map e, string port)
        {
            if (!e.ContainsKey("market") || D.S(D.Map(e, "market"), "last_port") == port) return false;
            var market = D.Map(e, "market"); market["cycle"] = D.I(market, "cycle") + 1; market["last_port"] = port; Greenhouse.Advance(e); Restock(e);
            foreach (string station in Stations(e)) { string good = Focus(e, station); var stock = D.Map(D.Map(e, "stocks"), station); stock[good] = Math.Max(0, D.I(stock, good) - 6); }
            D.List(e, "ledger").Add(D.M("kind", "market_tick", "delta", 0, "port", port, "cycle", market["cycle"])); return true;
        }
        public static bool Integer(object value) { return D.Number(value) && D.N(value) == Math.Floor(D.N(value)) && Math.Abs(D.N(value)) < 1000000000; }
        public static int Units(Map e) { int result = 0; foreach (string good in Goods(e)) result += D.I(D.Map(D.Map(e, "hold"), good), "units"); return result; }
        public static int Basis(Map e) { int result = 0; foreach (string good in Goods(e)) result += D.I(D.Map(D.Map(e, "hold"), good), "cost"); return result; }
        public static int Reserved(Map d) { return D.In(D.S(d, "stage"), "loading", "checks", "fault", "ready", "rendezvous", "handover") ? D.List(D.Map(Orders, D.S(d, "order_key")), "batches").Count * 4 : 0; }
        public static int Net(string key) { return D.I(D.Map(Orders, key), "gross") - 70; }
        public static Map Offer(string key, int ownUnits = 0, int limit = BaseCapacity) { int count = D.List(D.Map(Orders, key), "batches").Count * 4, maximum = Net(key), loss = key == "medical" ? D.I(D.Map(Orders, key), "gross") / 2 : 0; return D.M("units", count, "free", Math.Max(0, limit - count - ownUnits), "shortfall", Math.Max(0, count + ownUnits - limit), "maximum", maximum, "minimum", maximum - loss, "cold", key == "medical"); }
        public static string RouteMargins(string port, Map e = null, string target = "")
        {
            if (e == null || e.Count == 0) e = Initial(0, null, false); if (target == "") target = Other(port); var projected = ProjectedMarket(e, target); var parts = new List<string>();
            foreach (string good in Goods(e)) { int margin = UnitPrice(projected, target, good, false) - UnitPrice(e, port, good, true); parts.Add(Names[good] + " " + (margin >= 0 ? "+" : "") + margin + (good == "medicine" ? " 冷藏" : "")); } return string.Join(" / ", parts);
        }
        public static Map Invoice(Map d)
        { var v = D.Map(d, "voyage"); string order = D.S(d, "order_key"); bool legacy = D.B(v, "legacy"); int quality = legacy || order != "medical" ? 100 : (int)Math.Floor(D.N(v, "quality")), gross = D.I(D.Map(Orders, order), "gross"), parts = legacy ? 120 : D.I(v, "parts"), loss = (int)Math.Floor(gross * (100 - quality) / 200.0); return D.M("gross", gross, "service", 70, "parts", parts, "fuel", 0, "loss", loss, "quality", quality, "net", gross - 70 - parts - loss); }
        public static double SellPrice(Map d, string port, string good) { var e = D.Map(d, "economy"); return UnitPrice(e, port, good, false) * (good == "medicine" ? D.N(D.Map(D.Map(e, "hold"), "medicine"), "quality") / 100 : 1); }
        public static string Other(string port) { return port == "haven" ? "relay" : "haven"; }
        public static Map Quote(Map d, string good, int qty, bool buying)
        {
            var e = D.Map(d, "economy"); string port = D.S(D.Map(d, "flight"), "dock");
            if (Array.IndexOf(Stations(e), port) < 0) return D.Error("航行中只能查看行情；停靠后才能交易。");
            if (Array.IndexOf(Goods(e), good) < 0 || qty < 1 || qty > Capacity(e)) return D.Error("数量须为 1–" + Capacity(e) + " 单位。");
            var held = D.Map(D.Map(e, "hold"), good); double quality = buying || good != "medicine" ? 100 : D.N(held, "quality"); int total = TradeTotal(e, port, good, qty, buying, quality);
            if (buying)
            {
                if (qty > D.I(D.Map(D.Map(e, "stocks"), port), good)) return D.Error("本站库存不足，请减少购买数量。");
                if (Units(e) + Reserved(d) + qty > Capacity(e)) return D.Error("货位不足：已为整单委托预留空间，请减少数量。");
                if (total > D.I(d, "credits")) return D.Error("余额不足。先完成无需本金的运输委托可赚取本金。");
            }
            else if (qty > D.I(held, "units")) return D.Error("自营货物不足；委托货物不能出售。");
            int cost = buying ? total : qty == D.I(held, "units") ? D.I(held, "cost") : (int)Math.Floor(D.N(held, "cost") * qty / Math.Max(1, D.I(held, "units")));
            int profit = buying ? TradeTotal(ProjectedMarket(e, Destination(d)), Destination(d), good, qty, false) - total : total - cost;
            return D.M("ok", true, "port", port, "good", good, "qty", qty, "buying", buying, "total", total, "cost", cost, "profit", profit, "quality", quality, "revision", D.List(e, "ledger").Count, "cycle", e.ContainsKey("market") ? D.I(D.Map(e, "market"), "cycle") : -1, "message", "报价有效");
        }
        public static void ApplyTrade(Map d, Map q)
        {
            var e = D.Map(d, "economy"); bool buying = D.B(q, "buying"); string good = D.S(q, "good"), port = D.S(q, "port"); int sign = buying ? 1 : -1, qty = D.I(q, "qty"), total = D.I(q, "total"), cost = D.I(q, "cost"); var held = D.Map(D.Map(e, "hold"), good);
            if (good == "medicine" && buying) held["quality"] = (D.N(held, "quality") * D.I(held, "units") + 100.0 * qty) / (D.I(held, "units") + qty);
            d["credits"] = D.I(d, "credits") - sign * total; held["units"] = D.I(held, "units") + sign * qty; held["cost"] = D.I(held, "cost") + sign * cost;
            var stock = D.Map(D.Map(e, "stocks"), port); stock[good] = D.I(stock, good) - sign * qty;
            if (D.I(D.Map(D.Map(e, "hold"), "medicine"), "units") == 0) D.Map(D.Map(e, "hold"), "medicine")["quality"] = 100.0;
            var entry = D.M("kind", buying ? "buy" : "sell", "port", port, "good", good, "qty", qty, "delta", -sign * total, "cost", cost, "profit", buying ? 0 : D.I(q, "profit"), "quality", q["quality"]);
            D.List(e, "ledger").Add(entry); if (e.ContainsKey("market")) { entry["rules"] = 3; entry["cycle"] = D.Map(e, "market")["cycle"]; }
            if (!buying && port == "meadow" && good == "parts") { int used = Math.Min(qty, Greenhouse.Unreserved(e)); stock["parts"] = D.I(stock, "parts") - used; Greenhouse.Supply(e, used); }
        }
        public static void Settle(Map d, string id)
        {
            var bill = Invoice(d); d["credits"] = D.I(d, "credits") + D.I(bill, "net"); D.List(d, "paid").Add(id);
            var entry = D.M("kind", "contract", "id", id, "order", d["order_key"], "delta", bill["net"]);
            if (!D.B(D.Map(d, "voyage"), "legacy")) { entry["rules"] = 2; entry["parts"] = bill["parts"]; entry["loss"] = bill["loss"]; entry["quality"] = bill["quality"]; }
            D.List(D.Map(d, "economy"), "ledger").Add(entry);
            if (D.S(d, "order_key") == "greenhouse") Greenhouse.Supply(D.Map(d, "economy"), 8);
            if (!D.Map(d, "economy").ContainsKey("market")) Restock(D.Map(d, "economy"));
        }
        public static void Restock(Map e)
        {
            foreach (string port in Stations(e)) foreach (string good in Goods(e))
            {
                int normal = Market[port][good][2]; if (port == "meadow" && good == "food" && D.S(D.Map(e, "frontier"), "phase") != "recovered") normal = 8;
                if (port == "meadow" && good == "parts" && D.S(D.Map(e, "frontier"), "phase") == "shortage") normal = 0;
                var stock = D.Map(D.Map(e, "stocks"), port); stock[good] = (int)D.Move(D.N(stock, good), normal, 8);
            }
        }
        public static bool Valid(Map d)
        { try { return ValidCore(d); } catch (InvalidCastException) { return false; } catch (KeyNotFoundException) { return false; } catch (NullReferenceException) { return false; } catch (OverflowException) { return false; } catch (ArgumentOutOfRangeException) { return false; } }
        private static bool ValidCore(Map d)
        {
            if (d == null || !(D.Get(d, "order_key") is string) || !Orders.ContainsKey((string)d["order_key"]) || !(D.Get(d, "economy") is Map)) return false;
            var e = D.Map(d, "economy"); if (!D.Has(e, "opening", "legacy_paid", "hold", "stocks", "ledger") || !Integer(e["opening"]) || D.I(e, "opening") < 0 || !(e["legacy_paid"] is List<object>) || !(e["ledger"] is List<object>)) return false;
            if (D.I(e, "opening") != D.List(e, "legacy_paid").Count * 1010) return false;
            var paid = D.A(); foreach (object id in D.List(e, "legacy_paid")) { if (!(id is string) || paid.Contains(id)) return false; paid.Add(id); }
            var replay = Initial(D.I(e, "opening"), paid, false); int balance = D.I(e, "opening");
            foreach (object item in D.List(e, "ledger"))
            {
                var entry = item as Map; if (entry == null || !D.Has(entry, "kind", "delta") || !Integer(entry["delta"]) || !(entry["kind"] is string)) return false;
                string kind = D.S(entry, "kind");
                if (kind == "market_open") { if (replay.ContainsKey("market") || D.I(entry, "delta") != 0 || !(D.Get(entry, "port") is string) || Array.IndexOf(Stations(replay), (string)entry["port"]) < 0) return false; EnableMarket(replay, D.S(entry, "port")); }
                else if (kind == "frontier_open") { if (replay.ContainsKey("frontier") || !replay.ContainsKey("market") || D.I(entry, "delta") != 0 || !D.Equal(D.Get(entry, "cycle"), D.Map(replay, "market")["cycle"])) return false; EnableFrontier(replay); }
                else if (kind == "greenhouse_accept") { if (!replay.ContainsKey("frontier") || Greenhouse.Remaining(replay) == 0 || D.S(D.Map(replay, "frontier"), "booked") != "" || D.I(entry, "delta") != 0 || !(D.Get(entry, "id") is string) || paid.Contains(entry["id"])) return false; D.Map(replay, "frontier")["booked"] = entry["id"]; }
                else if (kind == "market_tick") { if (!replay.ContainsKey("market") || D.I(entry, "delta") != 0 || !(D.Get(entry, "port") is string) || Array.IndexOf(Stations(replay), D.S(entry, "port")) < 0 || !D.Equal(D.Get(entry, "cycle"), D.I(D.Map(replay, "market"), "cycle") + 1)) return false; if (!AdvanceMarket(replay, D.S(entry, "port"))) return false; }
                else if (kind == "contract")
                {
                    if (!D.Has(entry, "id", "order") || !(entry["id"] is string) || paid.Contains(entry["id"]) || !(entry["order"] is string) || !Orders.ContainsKey((string)entry["order"])) return false;
                    string order = D.S(entry, "order"); int expected = D.I(D.Map(Orders, order), "gross") - 190;
                    if (entry.ContainsKey("rules"))
                    {
                        if (!D.Equal(entry["rules"], 2) || !D.Has(entry, "parts", "loss", "quality") || (!D.Equal(entry["parts"], 0) && !D.Equal(entry["parts"], 120)) || !Integer(entry["quality"]) || D.I(entry, "quality") < 0 || D.I(entry, "quality") > 100) return false;
                        if (order != "medical" && !D.Equal(entry["quality"], 100)) return false;
                        if (!D.Equal(entry["loss"], (int)Math.Floor(D.I(D.Map(Orders, order), "gross") * (100 - D.I(entry, "quality")) / 200.0))) return false;
                        expected = Net(order) - D.I(entry, "parts") - D.I(entry, "loss");
                    }
                    if (!D.Equal(entry["delta"], expected)) return false;
                    if (order == "greenhouse") { if (!replay.ContainsKey("frontier") || !D.Equal(D.Map(replay, "frontier")["booked"], entry["id"])) return false; Greenhouse.Supply(replay, 8); }
                    paid.Add(entry["id"]); if (!replay.ContainsKey("market")) Restock(replay);
                }
                else if (kind == "upgrade")
                {
                    if (!D.Has(entry, "key", "level", "port") || !(entry["key"] is string) || !Upgrades.ContainsKey((string)entry["key"]) || !(entry["port"] is string) || Array.IndexOf(Stations(replay), (string)entry["port"]) < 0) return false;
                    int prior = Level(replay, D.S(entry, "key")); if (!Integer(entry["level"]) || prior >= 2 || D.I(entry, "level") != prior + 1 || !D.Equal(entry["delta"], -D.I(D.List(D.Map(Upgrades, D.S(entry, "key")), "prices")[prior]))) return false;
                    D.List(replay, "ledger").Add(GameJson.Clone(entry));
                }
                else if (kind == "maintenance") { if (!Equals(D.Get(entry, "part"), "coolant_pump") || !D.Equal(entry["delta"], -120)) return false; }
                else if (kind == "buy" || kind == "sell")
                {
                    if (!D.Has(entry, "port", "good", "qty", "cost", "profit") || !(entry["port"] is string) || Array.IndexOf(Stations(replay), (string)entry["port"]) < 0 || !(entry["good"] is string) || Array.IndexOf(Goods(replay), (string)entry["good"]) < 0) return false;
                    if (!Integer(entry["qty"]) || D.I(entry, "qty") < 1 || D.I(entry, "qty") > Capacity(replay) || !Integer(entry["cost"]) || !Integer(entry["profit"])) return false;
                    bool buying = kind == "buy"; int sign = buying ? 1 : -1; string port = D.S(entry, "port"), good = D.S(entry, "good"); double quality = D.N(D.Get(entry, "quality", 100.0));
                    if (quality < 0 || quality > 100 || ((buying || good != "medicine") && quality != 100)) return false;
                    if (replay.ContainsKey("market")) { if (!D.Equal(D.Get(entry, "rules"), 3) || !D.Equal(D.Get(entry, "cycle"), D.Map(replay, "market")["cycle"])) return false; } else if (entry.ContainsKey("rules")) return false;
                    int total = TradeTotal(replay, port, good, D.I(entry, "qty"), buying, quality); var held = D.Map(D.Map(replay, "hold"), good);
                    int cost = buying ? total : D.I(entry, "qty") == D.I(held, "units") ? D.I(held, "cost") : (int)Math.Floor(D.N(held, "cost") * D.I(entry, "qty") / Math.Max(1, D.I(held, "units")));
                    if (!D.Equal(entry["delta"], -sign * total) || !D.Equal(entry["cost"], cost) || !D.Equal(entry["profit"], buying ? 0 : total - cost)) return false;
                    held["units"] = D.I(held, "units") + sign * D.I(entry, "qty"); held["cost"] = D.I(held, "cost") + sign * cost;
                    var stock = D.Map(D.Map(replay, "stocks"), port); stock[good] = D.I(stock, good) - sign * D.I(entry, "qty");
                    if (!buying && port == "meadow" && good == "parts") { int used = Math.Min(D.I(entry, "qty"), Greenhouse.Unreserved(replay)); stock["parts"] = D.I(stock, "parts") - used; Greenhouse.Supply(replay, used); }
                    if (D.I(held, "units") < 0 || D.I(held, "cost") < 0 || D.I(stock, good) < 0 || Units(replay) > Capacity(replay)) return false;
                }
                else return false;
                balance += D.I(entry, "delta"); if (balance < 0) return false;
            }
            if (!D.Equal(balance, d["credits"]) || !D.Equal(paid, d["paid"]) || e.ContainsKey("frontier") != replay.ContainsKey("frontier") || e.ContainsKey("market") != replay.ContainsKey("market")) return false;
            if (replay.ContainsKey("frontier") && !D.Equal(D.Map(e, "frontier"), D.Map(replay, "frontier"))) return false;
            if (replay.ContainsKey("market") && (!D.Equal(D.Get(D.Map(e, "market"), "cycle"), D.Map(replay, "market")["cycle"]) || !D.Equal(D.Get(D.Map(e, "market"), "last_port"), D.Map(replay, "market")["last_port"]))) return false;
            var medicine = D.Map(D.Map(e, "hold"), "medicine"); if (!D.Number(D.Get(medicine, "quality")) || D.N(medicine, "quality") < 0 || D.N(medicine, "quality") > 100) return false;
            foreach (string good in Goods(replay)) { var held = D.Map(D.Map(e, "hold"), good); var expected = D.Map(D.Map(replay, "hold"), good); if (!D.Equal(D.Get(held, "units"), expected["units"]) || !D.Equal(D.Get(held, "cost"), expected["cost"])) return false; }
            foreach (string port in Stations(replay)) foreach (string good in Goods(replay)) if (!D.Equal(D.Get(D.Map(D.Map(e, "stocks"), port), good, -1), D.Map(D.Map(replay, "stocks"), port)[good])) return false;
            return Units(e) + Reserved(d) <= Capacity(e);
        }
    }
}
