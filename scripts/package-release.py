"""Create the committed source release; never include ignored environment files."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.version import __version__


def main():
    subprocess.run([sys.executable,'scripts/check-public-release.py'],cwd=ROOT,check=True)
    if subprocess.run(['git','diff','--quiet','HEAD','--','.',':!submission'],cwd=ROOT).returncode:
        raise SystemExit('Commit source changes before packaging. The competition archive is excluded.')
    untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=ROOT,text=True).splitlines()
    if any(not name.startswith('submission/') for name in untracked):
        raise SystemExit('Review and commit untracked source candidates before packaging.')
    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    out=ROOT/'artifacts';out.mkdir(exist_ok=True)
    archive=out/f'medlens-{__version__}-source.zip'
    subprocess.run(['git','archive','--format=zip',f'--prefix=medlens-{__version__}/',f'--output={archive}','HEAD'],cwd=ROOT,check=True)
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    (out/f'{archive.name}.sha256').write_text(f'{digest}  {archive.name}\n')
    manifest={'version':__version__,'revision':revision,'archive':archive.name,'sha256':digest,'bytes':archive.stat().st_size,'runtime':'canonical Python service','scope':'source research prototype; no clinical validation; optional image originals are downloaded separately'}
    (out/'v03-release-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest,indent=2))


if __name__=='__main__':main()
