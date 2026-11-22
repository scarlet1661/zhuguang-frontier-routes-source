# topology of the case sample mesh: every directed edge must pair with its reverse (closed, consistently oriented), no T-junctions, no degenerate tris
import sys, json, collections
import numpy as np
g = np.load(sys.argv[1]); V, F = g['V'], g['F']
de = collections.Counter()
for t in F:
    for i in range(3): de[(int(t[i]), int(t[(i + 1) % 3]))] += 1
bad = [(a, b) for (a, b), c in de.items() if c != 1 or de.get((b, a), 0) != 1]
und = {(min(a, b), max(a, b)) for a, b in de}
tj = []
for a, b in und:
    d = V[b] - V[a]; L2 = d @ d; w = (V - V[a]) @ d / L2; perp = np.linalg.norm(V - V[a] - np.outer(w, d), axis=1)
    hit = np.nonzero((w > 1e-6) & (w < 1 - 1e-6) & (perp < 1e-5))[0]
    if len(hit): tj.append([V[a].round(3).tolist(), V[b].round(3).tolist(), [V[h].round(3).tolist() for h in hit[:3]]])
cr = [float(np.sum(np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]]) ** 2)) for t in F]
rep = {'triangles': len(F), 'unpairedOrFlippedEdges': len(bad), 'examples': [[V[a].round(3).tolist(), V[b].round(3).tolist()] for a, b in bad[:6]], 'tJunctions': len(tj), 'tjExamples': tj[:4], 'minCross2': round(min(cr), 6)}
print(json.dumps(rep, indent=1))
