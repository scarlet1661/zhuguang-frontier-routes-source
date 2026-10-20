using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace Wayfarer.Game
{
    // Standalone JSON codec: Unity JsonUtility cannot represent the source's
    // dictionary/ledger structure. Parsing has no IO, migration or engine state.
    public static class GameJson
    {
        public static string Serialize(object value) { var b = new StringBuilder(); Write(b, value, 0); return b.ToString(); }
        public static object Parse(string text)
        {
            if (text == null) return null;
            try { return new Reader(text).ReadDocument(); }
            catch (FormatException) { return null; }
            catch (OverflowException) { return null; }
        }
        public static Dictionary<string, object> Clone(Dictionary<string, object> value)
        { return (Dictionary<string, object>)Copy(value, 0); }
        private static object Copy(object value, int depth)
        {
            if (depth > 128) throw new ArgumentException("JSON nesting exceeds 128 levels.");
            if (value == null || value is string || value is bool) return value;
            if (D.Number(value)) return value;
            var map = value as Dictionary<string, object>;
            if (map != null) { var result = D.M(); foreach (var e in map) result.Add(e.Key, Copy(e.Value, depth + 1)); return result; }
            var array = value as IList;
            if (array != null) { var result = D.A(); foreach (var e in array) result.Add(Copy(e, depth + 1)); return result; }
            throw new ArgumentException("Only finite JSON values are supported.");
        }
        private static void Write(StringBuilder b, object value, int depth)
        {
            if (depth > 128) throw new ArgumentException("JSON nesting exceeds 128 levels.");
            if (value == null) { b.Append("null"); return; }
            if (value is string) { Quote(b, (string)value); return; }
            if (value is bool) { b.Append((bool)value ? "true" : "false"); return; }
            if (D.Number(value)) { b.Append(Convert.ToDouble(value, CultureInfo.InvariantCulture).ToString("R", CultureInfo.InvariantCulture)); return; }
            var map = value as Dictionary<string, object>;
            if (map != null)
            {
                b.Append('{'); bool first = true;
                foreach (var e in map) { if (!first) b.Append(','); first = false; Quote(b, e.Key); b.Append(':'); Write(b, e.Value, depth + 1); }
                b.Append('}'); return;
            }
            var array = value as IList;
            if (array != null)
            {
                b.Append('['); for (int i = 0; i < array.Count; i++) { if (i > 0) b.Append(','); Write(b, array[i], depth + 1); } b.Append(']'); return;
            }
            throw new ArgumentException("Only finite JSON values are supported.");
        }
        private static void Quote(StringBuilder b, string value)
        {
            b.Append('"');
            foreach (char c in value)
            {
                switch (c)
                {
                    case '"': b.Append("\\\""); break; case '\\': b.Append("\\\\"); break;
                    case '\b': b.Append("\\b"); break; case '\f': b.Append("\\f"); break;
                    case '\n': b.Append("\\n"); break; case '\r': b.Append("\\r"); break; case '\t': b.Append("\\t"); break;
                    default: if (c < 32) b.Append("\\u" + ((int)c).ToString("x4")); else b.Append(c); break;
                }
            }
            b.Append('"');
        }
        private sealed class Reader
        {
            private readonly string text; private int at;
            public Reader(string text) { this.text = text; }
            private void White() { while (at < text.Length && (text[at] == ' ' || text[at] == '\n' || text[at] == '\r' || text[at] == '\t')) at++; }
            private char Take() { if (at >= text.Length) throw new FormatException(); return text[at++]; }
            private void Need(char c) { White(); if (Take() != c) throw new FormatException(); }
            public object ReadDocument() { var value = Read(0); White(); if (at != text.Length) throw new FormatException(); return value; }
            private object Read(int depth)
            {
                if (depth > 128) throw new FormatException(); White(); if (at >= text.Length) throw new FormatException();
                char c = text[at];
                if (c == '"') return String();
                if (c == '{')
                {
                    at++; var map = D.M(); White(); if (at < text.Length && text[at] == '}') { at++; return map; }
                    while (true)
                    {
                        White(); if (at >= text.Length || text[at] != '"') throw new FormatException(); var key = String(); Need(':');
                        if (map.ContainsKey(key)) throw new FormatException(); map.Add(key, Read(depth + 1)); White(); c = Take();
                        if (c == '}') return map; if (c != ',') throw new FormatException();
                    }
                }
                if (c == '[')
                {
                    at++; var array = D.A(); White(); if (at < text.Length && text[at] == ']') { at++; return array; }
                    while (true) { array.Add(Read(depth + 1)); White(); c = Take(); if (c == ']') return array; if (c != ',') throw new FormatException(); }
                }
                if (c == 't') { Literal("true"); return true; } if (c == 'f') { Literal("false"); return false; } if (c == 'n') { Literal("null"); return null; }
                return Number();
            }
            private void Literal(string value) { foreach (char c in value) if (Take() != c) throw new FormatException(); }
            private string String()
            {
                if (Take() != '"') throw new FormatException(); var b = new StringBuilder();
                while (true)
                {
                    char c = Take(); if (c == '"') return b.ToString(); if (c < 32) throw new FormatException();
                    if (c != '\\') { b.Append(c); continue; }
                    switch (Take())
                    {
                        case '"': b.Append('"'); break; case '\\': b.Append('\\'); break; case '/': b.Append('/'); break;
                        case 'b': b.Append('\b'); break; case 'f': b.Append('\f'); break; case 'n': b.Append('\n'); break;
                        case 'r': b.Append('\r'); break; case 't': b.Append('\t'); break;
                        case 'u':
                            int code = 0; for (int i = 0; i < 4; i++) { char h = Take(); int digit = h >= '0' && h <= '9' ? h - '0' : h >= 'a' && h <= 'f' ? h - 'a' + 10 : h >= 'A' && h <= 'F' ? h - 'A' + 10 : -1; if (digit < 0) throw new FormatException(); code = code * 16 + digit; } b.Append((char)code); break;
                        default: throw new FormatException();
                    }
                }
            }
            private double Number()
            {
                int start = at; if (at < text.Length && text[at] == '-') at++;
                if (at >= text.Length) throw new FormatException();
                if (text[at] == '0') at++;
                else { if (text[at] < '1' || text[at] > '9') throw new FormatException(); while (at < text.Length && char.IsDigit(text[at])) at++; }
                if (at < text.Length && text[at] == '.') { at++; int digits = at; while (at < text.Length && char.IsDigit(text[at])) at++; if (digits == at) throw new FormatException(); }
                if (at < text.Length && (text[at] == 'e' || text[at] == 'E')) { at++; if (at < text.Length && (text[at] == '+' || text[at] == '-')) at++; int digits = at; while (at < text.Length && char.IsDigit(text[at])) at++; if (digits == at) throw new FormatException(); }
                double value; if (!double.TryParse(text.Substring(start, at - start), NumberStyles.Float, CultureInfo.InvariantCulture, out value) || double.IsNaN(value) || double.IsInfinity(value)) throw new FormatException(); return value;
            }
        }
    }
}
