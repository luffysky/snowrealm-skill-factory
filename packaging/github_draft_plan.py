"""Offline GitHub draft-release plan for an exact, verified development archive.

Never executes gh, creates a tag, uploads assets or grants release authorization.
The owner may execute the generated argv after reviewing the exact artifact.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
from release_assets import verify

def plan(archive,commit,repository):
    archive=Path(archive)
    if archive.is_symlink() or not archive.is_file():
        raise ValueError('regular archive required')
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repository):
        raise ValueError('explicit owner/repository required')
    if not re.fullmatch(r'[0-9a-f]{40}',commit):
        raise ValueError('exact source commit required')
    manifest=verify(archive,commit)
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    tag='dev-0.2.0-'+commit[:12]
    notes='Development candidate only. Not sale-ready. Source: '+commit+'. SHA-256: '+digest
    return {'protocol':'SRF-GITHUB-DRAFT-PLAN/1','repository':repository,
            'commit':commit,'tag':tag,'archive_sha256':digest,
            'asset_manifest':manifest,'release_authorized':False,
            'published':False,'owner_action_required':True,
            'argv':['gh','release','create',tag,str(archive.resolve()),'--repo',repository,
                    '--target',commit,'--draft','--prerelease','--title',tag,'--notes',notes]}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path);p.add_argument('--commit',required=True)
    p.add_argument('--repository',required=True)
    a=p.parse_args();print(json.dumps(plan(a.archive,a.commit,a.repository),sort_keys=True,indent=2))
