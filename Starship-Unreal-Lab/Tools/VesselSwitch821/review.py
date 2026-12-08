"""Recalculate the measured scene and disk portions from Gemini's four original runs."""
from statistics import mean
from candidate import GEMINI, OUT, game

def main():
    raw=GEMINI/"raw/part_b"
    names=("A1_base","B1_opt10","B2_opt10","A2_base")
    rows={}
    inputs={}
    for name in names:
        f=raw/("vessel_abba_"+name+".json")
        inputs[f.name]=game.digest(f)
        rows[name]={s["switch"]:s for s in game.read(f)["item10_switches"]}
    summaries={}
    for cycle in (1,2):
        for direction in ("k01_to_c03","c03_to_k01"):
            key=f"cycle{cycle}_{direction}"
            pairs={}
            fields=["confirmToControlMs","sessionPersistDiskMs","clearPrevSceneMs","activateTotalMs"]
            if direction=="k01_to_c03":
                fields+=["totalMs","convex263Ms","lightsPresetActorIterMs"]
            for metric in fields:
                measurements={}
                for variant,group in (("stock",("A1_base","A2_base")),("candidate",("B1_opt10","B2_opt10"))):
                    values=[]
                    for name in group:
                        row=rows[name][key]
                        values.append(row[metric] if metric in row else row["c03SceneBuildBreakdown"][metric])
                    measurements[variant]=dict(samplesMs=[round(x,4) for x in values],meanMs=round(mean(values),4))
                pairs[metric]=measurements
            summaries[key]=pairs
    game.write(OUT/"timings-reviewed.json",dict(sourceSHA256=inputs,perCycle=summaries,
               changesTransactionCode=False, reportedClientTimingsFrom="original four Gemini47 Shipping traces; no new benchmark"))
    for key,block in summaries.items():
        metrics=("totalMs","convex263Ms","lightsPresetActorIterMs") if key.endswith("k01_to_c03") else ("clearPrevSceneMs","activateTotalMs")
        for metric in metrics+("sessionPersistDiskMs",):
            b=block[metric]
            print(key,metric,b["stock"]["samplesMs"],b["candidate"]["samplesMs"])

if __name__=="__main__": main()
