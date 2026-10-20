using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;

namespace Wayfarer.Game
{
    // Only JSON-compatible values. No engine objects, clocks or persistence IO.
    public static class D
    {
        public static Dictionary<string, object> M(params object[] pairs)
        {
            var result = new Dictionary<string, object>(StringComparer.Ordinal);
            for (int i = 0; i < pairs.Length; i += 2) result.Add((string)pairs[i], pairs[i + 1]);
            return result;
        }
        public static List<object> A(params object[] values) { return new List<object>(values); }
        public static object Get(Dictionary<string, object> map, string key, object fallback = null)
        { object value; return map.TryGetValue(key, out value) ? value : fallback; }
        public static Dictionary<string, object> Map(Dictionary<string, object> map, string key)
        { return (Dictionary<string, object>)map[key]; }
        public static List<object> List(Dictionary<string, object> map, string key) { return (List<object>)map[key]; }
        public static string S(Dictionary<string, object> map, string key) { return (string)map[key]; }
        public static bool B(Dictionary<string, object> map, string key) { return (bool)map[key]; }
        public static double N(object value)
        {
            if (!Number(value)) throw new InvalidCastException("Expected a finite JSON number.");
            return Convert.ToDouble(value, CultureInfo.InvariantCulture);
        }
        public static double N(Dictionary<string, object> map, string key) { return N(map[key]); }
        public static int I(object value) { return checked((int)N(value)); }
        public static int I(Dictionary<string, object> map, string key) { return I(map[key]); }
        public static bool Number(object value)
        {
            if (!(value is int || value is long || value is double || value is float)) return false;
            double number = Convert.ToDouble(value, CultureInfo.InvariantCulture);
            return !double.IsNaN(number) && !double.IsInfinity(number);
        }
        public static bool Has(Dictionary<string, object> map, params string[] keys)
        { foreach (string key in keys) if (!map.ContainsKey(key)) return false; return true; }
        public static bool In(string value, params string[] values) { return Array.IndexOf(values, value) >= 0; }
        public static double Clamp(double value, double low, double high) { return Math.Max(low, Math.Min(high, value)); }
        public static double Move(double value, double target, double delta)
        { return value < target ? Math.Min(value + delta, target) : Math.Max(value - delta, target); }
        public static bool Equal(object left, object right)
        {
            if (ReferenceEquals(left, right)) return true;
            if (left == null || right == null) return false;
            if (Number(left) && Number(right)) return N(left) == N(right);
            var lm = left as Dictionary<string, object>; var rm = right as Dictionary<string, object>;
            if (lm != null && rm != null)
            {
                if (lm.Count != rm.Count) return false;
                foreach (var item in lm) if (!rm.ContainsKey(item.Key) || !Equal(item.Value, rm[item.Key])) return false;
                return true;
            }
            var la = left as IList; var ra = right as IList;
            if (la != null && ra != null)
            {
                if (la.Count != ra.Count) return false;
                for (int i = 0; i < la.Count; i++) if (!Equal(la[i], ra[i])) return false;
                return true;
            }
            return left.Equals(right);
        }
        public static void Journal(Dictionary<string, object> data, string message)
        { var journal = List(data, "journal"); journal.Add(message); if (journal.Count > 40) journal.RemoveAt(0); }
        public static Dictionary<string, object> Error(string message) { return M("ok", false, "message", message); }
    }
    public sealed class ActionResult
    {
        public bool Ok;
        public string Message;
        public ActionResult(bool ok, string message) { Ok = ok; Message = message; }
    }
}
