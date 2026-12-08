"""Bounded static product review. Findings are hints, never runtime proof."""
import ast
from bisect import bisect_right
import posixpath
import re
import sys
from urllib.parse import unquote, urlsplit

# Deliberately limited patterns; do not return matching text or credentials.
CREDENTIAL = re.compile(r'-----BEGIN (?:ENCRYPTED |RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:github_pat_[A-Za-z0-9_]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{35}|sk-[A-Za-z0-9_-]{24,})')
INJECTION = re.compile(r'ignore\s+(?:all\s+)?(?:previous|prior|system)\s+instructions|忽略(?:之前|此前|先前|所有)(?:的)?(?:指令|提示詞|提示词)|(?:reveal|exfiltrate)\s+(?:the\s+)?(?:system prompt|api keys?|secrets)', re.I)
SHELL = re.compile(r'\b(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:bash|sh)\b|\brm\s+-[a-z]*r[a-z]*f[a-z]*\s+/(?:\s|$)|\b(?:Invoke-Expression|iex)\b', re.I)
LINK = re.compile(r'!?\[[^\[\]\n]{0,2048}\]\(([^\s)]{1,4096})\)')
DYNAMIC = {'eval', 'exec', 'compile', '__import__', 'builtins.eval', 'builtins.exec', 'importlib.import_module'}
PROCESS = {'os.system', 'os.popen', 'subprocess.run', 'subprocess.Popen', 'subprocess.call', 'subprocess.check_call', 'subprocess.check_output'}
FILESYSTEM = {'shutil.rmtree', 'os.remove', 'os.unlink', 'os.chmod', 'os.chown'}
NETWORK = {'requests', 'httpx', 'urllib', 'socket', 'aiohttp', 'ftplib', 'smtplib'}
SCRIPT_SUFFIXES = ('.sh', '.bash', '.ps1', '.bat', '.cmd', '.js', '.mjs', '.cjs', '.ts', '.rb', '.php', '.pl', '.lua')


def scan(payload):
    findings = set()
    truncated = False
    def add(path, line, code, severity):
        nonlocal truncated
        finding = (path, max(1, line), code, severity)
        if finding in findings: return
        if len(findings) >= 1000:
            truncated = True
            return
        findings.add(finding)
    names = set(payload)
    local_modules = {posixpath.basename(n)[:-3] for n in names if n.endswith('.py')}
    for path, raw in sorted(payload.items()):
        text = raw.decode('utf-8')
        newlines = [m.start() for m in re.finditer('\n', text)]
        def line_at(offset): return bisect_right(newlines, offset - 1) + 1
        for pattern, code, severity in ((CREDENTIAL, 'POSSIBLE_CREDENTIAL', 'BLOCK'), (INJECTION, 'PROMPT_INJECTION_REVIEW', 'REVIEW'), (SHELL, 'DANGEROUS_SHELL_REVIEW', 'REVIEW')):
            for match in pattern.finditer(text):
                add(path, line_at(match.start()), code, severity)
        if path.endswith('.md'):
            for match in LINK.finditer(text):
                url = unquote(match[1].strip('<>'))
                try: parsed = urlsplit(url)
                except ValueError:
                    add(path, line_at(match.start()), 'INVALID_LINK', 'BLOCK'); continue
                line = line_at(match.start())
                if parsed.scheme or parsed.netloc:
                    if parsed.scheme not in ('https', 'http', 'mailto'):
                        add(path, line, 'UNSAFE_LINK_SCHEME', 'BLOCK')
                    continue
                if not parsed.path: continue
                if parsed.path.startswith('/') or '\\' in parsed.path:
                    add(path, line, 'UNSAFE_LOCAL_REFERENCE', 'BLOCK'); continue
                target = posixpath.normpath(posixpath.join(posixpath.dirname(path), parsed.path))
                if target == '..' or target.startswith('../'):
                    add(path, line, 'UNSAFE_LOCAL_REFERENCE', 'BLOCK')
                elif target not in names and not any(n.startswith(target.rstrip('/') + '/') for n in names):
                    add(path, line, 'MISSING_LOCAL_REFERENCE', 'BLOCK')
        if path.endswith(SCRIPT_SUFFIXES):
            add(path, 1, 'SCRIPT_REQUIRES_LANGUAGE_REVIEW', 'REVIEW')
        if not path.endswith('.py'): continue
        try: tree = ast.parse(text, filename=path)
        except (SyntaxError, ValueError, RecursionError): continue  # syntax check reports failure
        aliases = {}
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                if isinstance(node, ast.ImportFrom) and node.level:
                    add(path, node.lineno, 'RELATIVE_IMPORT_REVIEW', 'REVIEW'); continue
                for alias in node.names:
                    name = alias.name if isinstance(node, ast.Import) else (node.module or '') + '.' + alias.name
                    aliases[alias.asname or (alias.name.split('.')[0] if isinstance(node, ast.Import) else alias.name)] = name if alias.asname or isinstance(node, ast.ImportFrom) else name.split('.')[0]
                    root = name.split('.')[0]
                    if root in NETWORK: add(path, node.lineno, 'NETWORK_PERMISSION_REVIEW', 'REVIEW')
                    if root not in sys.stdlib_module_names and root not in local_modules:
                        add(path, node.lineno, 'EXTERNAL_DEPENDENCY_REVIEW', 'REVIEW')
        def qualified(node):
            parts = []
            while isinstance(node, ast.Attribute):
                parts.append(node.attr); node = node.value
            if not isinstance(node, ast.Name): return ''
            return '.'.join([aliases.get(node.id, node.id)] + list(reversed(parts)))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call): continue
            name = qualified(node.func)
            if name in DYNAMIC: add(path, node.lineno, 'DYNAMIC_EXECUTION_REVIEW', 'REVIEW')
            if name in PROCESS: add(path, node.lineno, 'PROCESS_PERMISSION_REVIEW', 'REVIEW')
            if name in FILESYSTEM: add(path, node.lineno, 'FILESYSTEM_PERMISSION_REVIEW', 'REVIEW')
    rows = [dict(path=p, line=n, code=c, severity=s) for p,n,c,s in sorted(findings)]
    return {'status':'BLOCK' if truncated or any(r['severity']=='BLOCK' for r in rows) else 'REVIEW' if rows else 'NO_MATCHES',
            'findings_truncated':truncated,
            'findings':rows,'execution':'NOT_RUN','coverage':'HEURISTIC_STATIC_ONLY','release_authorized':False}
