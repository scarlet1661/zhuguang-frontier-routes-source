"""MAIN409 runner facade; reuse the verified MAIN408 port-material boundary."""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('_port408_adapter',LAB/'Tools/Exterior408/material_adapter.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
for name in ['HOST','PACKAGE','FOLDER','SLOTS','SOURCE_MATERIALS','require','validate_spec','create_materials','bind_imported_mesh','binding_paths']:
 globals()[name]=getattr(a,name)
def source_file(name): return a.package_file(PACKAGE,name)
CHANNELS={'bc':('BaseColor',True,'TC_DEFAULT','SAMPLERTYPE_COLOR'),
          'n':('Normal',False,'TC_NORMALMAP','SAMPLERTYPE_NORMAL'),
          'orm':('ORM',False,'TC_MASKS','SAMPLERTYPE_MASKS')}
