"""Explicit product mode planning and baseline-bound version checks.

No source script is executed, no automatic copying, publishing or approval.
Batch applies separately to existing queued jobs, stopping on first failure.
"""
import copy
import hashlib
import os
from pathlib import Path
import re

from . import licensing
from .engineering import fields,text,rows
from .intake_service import digest
from .planning_gate import scope_digest
from .product_artifacts import _path,_version,_read_version
from .product_blueprint import prepare
from .security_scan import CREDENTIAL

MODES=('CREATE','BATCH','CONVERT','UPGRADE','REPAIR')
HASH=re.compile(r'[a-f0-9]{64}')
RIGHTS=('ORIGINAL','PERMISSION_RECORDED','PUBLIC_LICENSE')


def sha(value):
    if not isinstance(value,str) or not HASH.fullmatch(value):raise ValueError('invalid baseline hash')
    return value


def validate_lineage(value):
    fields(value,'mode base_version base_manifest_sha256 inventory rights reason targets reason_citations')
    mode=value['mode']
    if mode not in MODES:raise ValueError('invalid production mode')
    text(value['reason'])
    rows(value['reason_citations'],32,1 if mode=='REPAIR' else 0)
    inventory=value['inventory']
    if not isinstance(inventory,dict) or len(inventory)>100:raise ValueError('invalid baseline inventory')
    from .portable import _validate_names
    _validate_names(['source/'+_path(name) for name in inventory])
    for key in inventory:sha(inventory[key])
    targets=rows(value['targets'],100)
    if any(not isinstance(p,str) or _path(p)!=p for p in targets) or len(set(targets))!=len(targets):raise ValueError('invalid change targets')
    if mode in ('CREATE','BATCH'):
        if inventory or targets or any(value[k] is not None for k in ('base_version','base_manifest_sha256','rights')):raise ValueError('creation has no baseline')
    else:
        rights=fields(value['rights'],'basis terms')
        if rights['basis'] not in RIGHTS:raise ValueError('source rights not declared')
        text(rights['terms'])
        if not inventory or not targets:raise ValueError('baseline and change targets required')
        if mode=='CONVERT':
            if value['base_version'] is not None or value['base_manifest_sha256']!=digest(inventory):raise ValueError('conversion baseline digest mismatch')
        else:
            _version(value['base_version']);sha(value['base_manifest_sha256'])
    return value


def external_inventory(folder):
    """Bounded, local, explicitly selected UTF-8 product folder; hash only."""
    folder=Path(folder)
    if folder.is_symlink() or not folder.is_dir():raise ValueError('select existing source folder')
    root=folder.resolve();result={};total=0;visited=0
    for parent,dirs,files in os.walk(root,followlinks=False):
        p=Path(parent);visited+=len(dirs)+len(files)
        if visited>300:raise ValueError('conversion inventory limit')
        if any((p/n).is_symlink() for n in dirs+files):raise ValueError('symlink source')
        for name in files:
            path=p/name;relative=path.relative_to(root).as_posix()
            if not path.is_file():raise ValueError('nonregular source')
            if relative=='manifest.json':continue # untrusted metadata, never authority
            _path(relative)
            with path.open('rb') as stream:raw=stream.read(1048577)
            total+=len(raw)
            if not raw or total>1048576 or len(result)>=100:raise ValueError('conversion source limit')
            value=raw.decode('utf-8')
            if '\x00' in value or CREDENTIAL.search(value):raise ValueError('possibly sensitive source')
            result[relative]=hashlib.sha256(raw).hexdigest()
    if 'SKILL.md' not in result:raise ValueError('source SKILL.md required')
    return result


def _baseline(directory,version):
    manifest,payload=_read_version(directory,version)
    return digest(manifest),{n:hashlib.sha256(raw).hexdigest() for n,raw in payload.items()}


def _jobs(request):
    fields(request,'mode jobs')
    mode=request['mode']
    if mode not in MODES:raise ValueError('unknown mode')
    jobs=rows(request['jobs'],16,1)
    if (mode=='BATCH' and len(jobs)<2) or (mode!='BATCH' and len(jobs)!=1):raise ValueError('mode job count')
    if any(not isinstance(j,dict) or not isinstance(j.get('job'),str) for j in jobs) or len({j['job'] for j in jobs})!=len(jobs):
        raise ValueError('unique jobs required')
    return mode,jobs


def _proposal(service,mode,row):
    fields(row,'job revision blueprint base_version source_directory rights reason targets reason_citations')
    if type(row['revision']) is not int or row['revision']<0:raise ValueError('invalid planning revision')
    directory=service.store.directory(row['job'])
    p=copy.deepcopy(row['blueprint'])
    if not isinstance(p,dict) or not isinstance(p.get('engineering'),dict) or p['engineering'].get('version')!=2 or 'lineage' in p['engineering']:
        raise ValueError('version-2 blueprint without caller-injected lineage required')
    base=row['base_version'];source=row['source_directory'];inventory={};manifest=None
    if mode=='CONVERT':
        if base is not None or not isinstance(source,str):raise ValueError('conversion source folder required')
        inventory=external_inventory(source);manifest=digest(inventory)
    elif mode in ('UPGRADE','REPAIR'):
        if source is not None:raise ValueError('existing version is local baseline')
        with service.store.locked(directory):
            manifest,inventory=_baseline(directory,base)
    elif base is not None or source is not None:
        raise ValueError('creation cannot carry a baseline')
    lineage={'mode':mode,'base_version':base,'base_manifest_sha256':manifest,'inventory':inventory,
             'rights':copy.deepcopy(row['rights']),'reason':row['reason'],'targets':copy.deepcopy(row['targets']),
             'reason_citations':copy.deepcopy(row['reason_citations'])}
    validate_lineage(lineage)
    p['engineering']['lineage']=lineage
    return p


def preview(service,request,*,license_path=None):
    mode,jobs=_jobs(request)
    licensing.require('batch' if mode=='BATCH' else 'scaffold',license_path)
    results=[]
    for row in jobs:
        p=_proposal(service,mode,row)
        report=prepare(service,row['job'],p,expected_revision=row['revision'],amend=mode in ('UPGRADE','REPAIR'))
        results.append({'job':row['job'],'lineage':p['engineering']['lineage'],'plan':report})
    return {'mode':mode,'jobs':results,'sha256':digest({'request':request,'reports':results}),
            'status':'REVIEW_REQUIRED','production_authorized':False,'release_authorized':False}


def apply(service,request,*,expected_sha256,confirm,license_path=None):
    mode,jobs=_jobs(request)
    feature='batch' if mode=='BATCH' else 'scaffold'
    licensing.require(feature,license_path)
    before=preview(service,request,license_path=license_path)
    if before['sha256']!=expected_sha256:raise ValueError('stale mode preview')
    if not callable(confirm) or confirm(copy.deepcopy(before)) is not True:raise PermissionError('explicit mode confirmation required')
    licensing.require(feature,license_path)
    if preview(service,request,license_path=license_path)!=before:raise ValueError('mode changed during confirmation')
    results=[]
    for row,expected in zip(jobs,before['jobs']):
        try:
            licensing.require(feature,license_path)
            p=_proposal(service,mode,row)
            if p['engineering']['lineage']!=expected['lineage']:raise ValueError('baseline changed')
            r=prepare(service,row['job'],p,expected_revision=row['revision'],amend=mode in ('UPGRADE','REPAIR'),
                      apply=True,expected_sha256=expected['plan']['proposal_sha256'],license_path=license_path)
            results.append({'job':row['job'],'status':'PLANNED','plan':r})
        except (PermissionError,ValueError,OSError,TypeError,KeyError):
            results.append({'job':row['job'],'status':'FAILED','error':'INVALID_OR_CONFLICT_OR_PERMISSION'})
            break
    return {'mode':mode,'results':results,'not_run':len(jobs)-len(results),
            'ok':all(r['status']=='PLANNED' for r in results),'production_authorized':False,'release_authorized':False}


def verify_base(directory,plan):
    c=(plan.get('review') or {}).get('product_blueprint',{}).get('engineering',{})
    if c.get('version')!=2:return
    lineage=validate_lineage(c['lineage'])
    if lineage['mode'] in ('UPGRADE','REPAIR'):
        actual,inventory=_baseline(directory,lineage['base_version'])
        if actual!=lineage['base_manifest_sha256'] or inventory!=lineage['inventory']:raise ValueError('approved baseline changed')


def verify_delta(directory,plan,version,entries):
    c=(plan.get('review') or {}).get('product_blueprint',{}).get('engineering',{})
    if c.get('version')!=2:return
    lineage=c['lineage'];verify_base(directory,plan)
    if lineage['mode'] in ('UPGRADE','REPAIR'):
        def core(v):return tuple(int(x) for x in _version(v).split('-')[0].split('.'))
        if core(version)<=core(lineage['base_version']):raise ValueError('new numeric version must exceed baseline')
    if lineage['mode'] not in ('CREATE','BATCH'):
        from .product_locales import generated_paths
        old=lineage['inventory'];new={n:r['sha256'] for n,r in entries.items()}
        changed={n for n in old.keys()|new.keys() if old.get(n)!=new.get(n)}
        targets=set(lineage['targets'])
        if not targets<=changed or changed-generated_paths(c)-targets:
            raise ValueError('change differs from approved targets')


def originality(service,job,version):
    """Exact hash comparison and declared provenance, never semantic originality."""
    directory=service.store.directory(job)
    with service.store.locked(directory):
        plan=service._read(directory);manifest,payload=_read_version(directory,version)
        if manifest['scope_sha256']!=scope_digest(plan):raise ValueError('originality report requires current scope')
        c=plan['review']['product_blueprint']['engineering']
        if c['version']!=2:raise ValueError('version-2 provenance required')
        verify_delta(directory,plan,version,manifest['files'])
        old=c['lineage']['inventory'];old_hashes=set(old.values())
        provenance=c['provenance']
        result=[]
        for name,raw in sorted(payload.items()):
            value=hashlib.sha256(raw).hexdigest()
            result.append({'path':name,'sha256':value,'exact_baseline_match':value in old_hashes,
                'origin':provenance.get(name,{'origin':'GENERATED_FROM_SCOPE'})})
        return {'version':version,'manifest_sha256':digest(manifest),'files':result,
            'comparison':'EXACT_HASH_ONLY','independent_originality':'NOT_RUN','rights_verification':'NOT_RUN',
            'production_authorized':False,'release_authorized':False}
