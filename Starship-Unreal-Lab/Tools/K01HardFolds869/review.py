"""Player-camera before/after, plus unpainted two-sided bevels."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01FoldLines868.review import plate,shipping
def main():
    case=plate.EVIDENCE/HERE.name
    labels=['MAIN868 细黑线','MAIN869 加宽折脊']
    shipping(plate.EVIDENCE/'K01FoldLines868',case,labels)
    grey=[]
    for name,caption in [('shoulder','动力肩'),('roof','前顶盖'),('aft','尾盖')]:
        for key,label in [('before','改前'),('after','改后')]:
            image=plate.original(case/'review'/key/f'clay-{name}.png')
            grey.append((caption+' · 单灰 '+label,image))
    plate.board('grey-comparison.jpg',grey,(550,329),2)
if __name__=='__main__':main()
