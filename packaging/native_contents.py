"""Inventory actual PyInstaller CArchive/PYZ entries without executing the binary."""
import argparse
import hashlib
import json
from pathlib import Path

def inventory(binary):
    from PyInstaller.archive.readers import CArchiveReader
    binary=Path(binary)
    if binary.is_symlink() or not binary.is_file():
        raise ValueError('regular native executable required')
    archive=CArchiveReader(str(binary))
    rows=[]
    for name,entry in sorted(archive.toc.items()):
        raw=archive.extract(name)
        if not isinstance(raw,bytes):
            raise ValueError('unexpected CArchive entry')
        row={'name':name,'type':entry[-1],'bytes':len(raw),
             'sha256':hashlib.sha256(raw).hexdigest()}
        if entry[-1]=='z':
            inner=archive.open_embedded_archive(name)
            row['python_modules']=sorted(inner.toc)
        rows.append(row)
    if not rows: raise ValueError('empty native archive')
    return {'protocol':'SRF-NATIVE-CONTENTS/1','binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),
            'scope':'PyInstaller embedded CArchive entries and PYZ module names; not transitive OS libraries or vulnerability certification',
            'entries':rows}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('binary',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args()
    result=inventory(a.binary)
    with a.output.open('x',encoding='utf-8') as out:
        json.dump(result,out,sort_keys=True,indent=2);out.write('\n')
