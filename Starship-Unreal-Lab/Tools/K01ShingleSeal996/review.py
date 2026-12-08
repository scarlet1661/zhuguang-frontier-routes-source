from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShingleEdge996.review import run
from K01ShingleSeal996.client import out
from Workflow.shared_markdown import replace_section

if __name__=='__main__':
    run(out)
    if '--final-record' in sys.argv:
        doc=here.parents[2]/'Starship-Interior/docs/并行开发.md'
        start='## MAIN996 · 红隼检修护瓦框边与分板缝（隔离）'
        end='## MAIN995 ·'
        note=(start+'\n\n框边样件 2a06d6d87c86 消除了左侧回边与原框相交，五块瓦的分板直缝等宽。'
              '最终版 78f23f447ddd 又将两只扣脚旁的长切线收短，内沿随泵盖圆周过渡。'
              '保留原面 32989 个；护瓦与原框、泵盖及扣件均无交线。'
              '登船侧普通 Shipping 720p、1080p 同机位同曝光实拍直接对照 MAIN995；'
              '两角度灰模和原图见 Starship-Unreal-Lab/Automation/Evidence/K01ShingleSeal996/review。\n\n')
        replace_section(doc,start,end,note)
