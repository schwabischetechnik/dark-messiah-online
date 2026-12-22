"""Check tracked files and relative Markdown links in the public tree."""
from pathlib import Path
import re
import subprocess

files = set(subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0')[:-1])
failures = []
for name in sorted(files):
    path = Path(name)
    if (path.parts[0] in ('privat', 'ghidra') or path.is_symlink() or
            path.name.startswith('.env') or path.suffix.lower() in {
                '.key', '.conf', '.pem', '.p12', '.pfx', '.sav', '.log', '.zip',
                '.dmo', '.exe', '.dll', '.mdmp', '.dmp', '.vpk', '.vdf'}):
        failures.append(f'Unexpected file: {name}')
        continue
    if path.suffix in {'.png', '.webp', '.jpg', '.ico'}:
        continue
    data = path.read_text(encoding='utf-8')
    if re.search(r'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|^\s*PrivateKey\s*=\s*[A-Za-z0-9+/]{43}=', data, re.M):
        failures.append(f'Key material: {name}')
    if path.suffix == '.md':
        for ref in re.findall(r'\]\(([^)#\s]+)', data):
            if '://' in ref or ref.startswith('mailto:'):
                continue
            target = (path.parent / ref).resolve()
            if not target.is_relative_to(Path.cwd()):
                failures.append(f'Outside repository: {name}')
                continue
            dest = target.relative_to(Path.cwd()).as_posix()
            if dest not in files and not any(f.startswith(dest + '/') for f in files):
                failures.append(f'Missing target: {name} -> {ref}')
if failures:
    raise SystemExit('\n'.join(failures))
print(f'Checked {len(files)} tracked paths and local Markdown links.')
