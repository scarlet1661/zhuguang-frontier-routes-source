"""Read the player-facing identity compiled into the title screen."""
import re
from pathlib import Path

HEADER = Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPublicRelease.h')
FIRST_NUMBERED_BUILD = 1001

def identity(root):
    source=(root/HEADER).read_text('utf-8-sig')
    def value(key):
        return re.findall(r'^#define WAYFARER_'+key+r' TEXT\("([^"\r\n]+)"\)$',source,re.M)
    (game,), (version,), (update,) = (value(k) for k in ('GAME_NAME','PUBLIC_VERSION','UPDATE_NAME'))
    if not re.fullmatch(r'(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){2}',version) or re.search(r'\bMAIN\d+',game+' '+update,re.I):
        raise ValueError('Invalid public release name or version')
    return dict(gameName=game,publicVersion=version,updateName=update)

def heading(record):
    return f"{record['gameName']} {record['publicVersion']}"

def label(record):
    return f"{record['publicVersion']} · {record['updateName']}"
