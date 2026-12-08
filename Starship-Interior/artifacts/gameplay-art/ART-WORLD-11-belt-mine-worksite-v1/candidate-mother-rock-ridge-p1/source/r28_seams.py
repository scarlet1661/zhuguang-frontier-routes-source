import json, numpy as np
B=json.load(open(r"C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\rock3\q11.json"))["blocks"]
F=[b for b in B if b["name"].endswith(" face")]
def z(pl,x,y): n=pl[:3]; d=pl[3]; return (d-n[0]*x-n[1]*y)/n[2]
for b in F:
    pl=b["planes"][0]; bx=b["planes"][1:]; x0=-bx[0][3]; x1=bx[1][3]
    print(b["name"], "x %.0f..%.0f"%(x0,x1), "z at y=0/100/200/300:", [round(z(pl,xx,yy),1) for xx in (x0,x1) for yy in (0,100,200,300)])
