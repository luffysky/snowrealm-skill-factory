"""Inventory of installed build-environment Python distributions; not binary analysis."""
import argparse
import importlib.metadata as md
import json
from pathlib import Path
import platform
import re
import sys

def inventory(distributions=None):
    components={}
    for dist in md.distributions() if distributions is None else distributions:
        name=dist.metadata['Name']
        version=dist.version
        if not name or not version: raise ValueError('missing distribution identity')
        key=re.sub(r'[-_.]+','-',name).lower()
        item={'type':'library','name':key,'version':version,
              'purl':'pkg:pypi/'+key+'@'+version}
        if key in components and components[key]!=item:
            raise ValueError('ambiguous installed distribution')
        components[key]=item
    return {'bomFormat':'CycloneDX','specVersion':'1.5','version':1,
            'metadata':{'component':{'type':'application','name':'snowrealm-skill-factory','version':'0.2.0-development'},
                        'properties':[{'name':'srf:scope','value':'installed-build-environment-not-binary-contents'},
                                      {'name':'srf:platform','value':platform.system()+'-'+platform.machine()},
                                      {'name':'srf:python','value':platform.python_version()}]},
            'components':[components[k] for k in sorted(components)]}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path)
    a=p.parse_args()
    with a.output.open('x',encoding='utf-8',newline='\n') as out:
        json.dump(inventory(),out,sort_keys=True,indent=2);out.write('\n')
