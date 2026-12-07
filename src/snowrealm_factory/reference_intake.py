"""Bounded Markdown intake; source documents are data, not executable instructions."""
import hashlib
from pathlib import Path
import re

MAX_BYTES = 1024 * 1024
MAX_FILES = 32

def ingest(root, paths):
    root = Path(root).resolve()
    if not isinstance(paths, (list, tuple)) or not 1 <= len(paths) <= MAX_FILES:
        raise ValueError("select 1 to 32 Markdown files")
    records = []
    seen = set()
    total = 0
    for name in paths:
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or rel.suffix.lower() != '.md':
            raise ValueError("invalid Markdown path")
        p = (root / rel).resolve()
        if not p.is_relative_to(root) or not p.is_file():
            raise ValueError("source missing or outside workspace")
        if p in seen:
            continue
        seen.add(p)
        with p.open('rb') as f:
            raw = f.read(MAX_BYTES + 1)
        total += len(raw)
        if total > MAX_BYTES:
            raise ValueError("Markdown intake exceeds size limit")
        text = raw.decode('utf-8-sig')
        if not text.strip() or '\x00' in text:
            raise ValueError("empty or invalid Markdown")
        records.append({"source_id":f"D{len(records)+1:03}",
                        "path":rel.as_posix(),"sha256":hashlib.sha256(raw).hexdigest(),
                        "line_count":len(text.splitlines()),"content":text})
    return {"schema_version":1,"mode":"REFERENCE_INTAKE","documents":records,
            "status":"REVIEW_REQUIRED","production_authorized":False}

def validate_review(intake, review):
    """Validate traceability of agent-authored interpretation; not semantic truth."""
    docs = {d['source_id']:d for d in intake['documents']}
    if not isinstance(review, list) or not review:
        raise ValueError("review items required")
    ids = set()
    for item in review:
        if not isinstance(item,dict) or not re.fullmatch(r'R[0-9]{3,}',item.get('id','')) or item['id'] in ids:
            raise ValueError("invalid review id")
        ids.add(item['id'])
        if item.get('kind') not in {'requirement','constraint','idea','conflict','question','assumption'}:
            raise ValueError("invalid review category")
        if not isinstance(item.get('text'),str) or not item['text'].strip():
            raise ValueError("review text required")
        refs = item.get('sources',[])
        if not isinstance(refs,list) or (not refs and item['kind'] not in {'question','assumption'}):
            raise ValueError("source citation required")
        for ref in refs:
            d=docs.get(ref.get('source_id'))
            a,b=ref.get('start_line'),ref.get('end_line')
            if not d or type(a) is not int or type(b) is not int or not 1<=a<=b<=d['line_count']:
                raise ValueError("invalid source citation")
    return {"schema_version":1,"items":review,"status":"REVIEW_REQUIRED","production_authorized":False}
