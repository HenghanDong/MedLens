"""Download frozen public candidates without changing their splits or annotations."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 8 * 1024 * 1024


def acquire(row, directory):
    path = directory / Path(row['image_path']).name
    result = {'case_id': row['case_id']}
    try:
        if path.exists():
            data = path.read_bytes()
        else:
            request = urllib.request.Request(row['download_url'], headers={'User-Agent': 'MedLensResearch/0.3 licensed-image-evaluation'})
            with urllib.request.urlopen(request, timeout=20) as response:
                data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError('Image exceeds size limit')
        if hashlib.sha1(data).hexdigest() != row['sha1']:
            raise ValueError('Original SHA-1 mismatch')
        digest = hashlib.sha256(data).hexdigest()
        if row.get('sha256') and digest != row['sha256']:
            raise ValueError('Original SHA-256 mismatch')
        if not path.exists():
            path.write_bytes(data)
        result.update(status='verified', sha256=digest, bytes=len(data))
    except urllib.error.HTTPError as error:
        result.update(status='failed', reason=f'HTTP {error.code}')
    except Exception as error:
        result.update(status='failed', reason=type(error).__name__)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=int, default=50)
    args = parser.parse_args()
    if not 1 <= args.limit <= 50:
        parser.error('--limit must be between 1 and 50')
    manifest = ROOT / 'datasets/external-v2/manifest.json'
    rows = json.loads(manifest.read_text())['cases'][:args.limit]
    directory = ROOT / 'local-data/external-v2'
    directory.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda row: acquire(row, directory), rows))
    output = {'manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest(), 'cases': results}
    (directory / 'download-report.json').write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps({'requested': len(rows), 'verified': sum(r['status'] == 'verified' for r in results), 'report': 'local-data/external-v2/download-report.json'}))


if __name__ == '__main__':
    main()
