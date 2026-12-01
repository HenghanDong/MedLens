"""Bounded text-layer PDF parser. Invoked in a disposable child, never a renderer."""
import io
import json
import sys

def main():
    if sys.platform == 'linux':
        import resource
        resource.setrlimit(resource.RLIMIT_CPU,(5,5))
        resource.setrlimit(resource.RLIMIT_AS,(512*1024*1024,512*1024*1024))
    from pypdf import PdfReader
    data=sys.stdin.buffer.read(8*1024*1024+1)
    if len(data)>8*1024*1024:raise ValueError('PDF exceeds the supported size.')
    reader=PdfReader(io.BytesIO(data))
    if reader.is_encrypted:raise ValueError('Encrypted documents cannot be read.')
    if len(reader.pages)>10:raise ValueError('Use a document of at most 10 pages.')
    pages=[];total=0
    for page in reader.pages:
        # Limit decompressed content before text interpretation. CPU/memory limits
        # and the parent's wall clock deadline also apply during decompression.
        contents=page.get_contents()
        if contents and len(contents.get_data())>4*1024*1024:raise ValueError('PDF page content is too large.')
        text=page.extract_text() or ''
        total+=len(text)
        if total>20000:raise ValueError('Document text exceeds the supported limit.')
        pages.append(text)
    sys.stdout.write(json.dumps({'pages':pages}))

if __name__=='__main__':
    try:main()
    except Exception:
        # Parser errors can embed uploaded text. Never forward their messages.
        sys.stdout.write(json.dumps({'error':'The PDF could not be safely read within the document limits.'}))
        sys.exit(1)
