"""Main study: EMS polarisation label per AOI (RULES.md: VV, VH or "unknown" if not stated; used in Q4).

For every main-study AOI the script reads everything EMS delivered in its vector package
(01_raw/<event>/<aoi>/EMS/): the attribute tables (.dbf), the metadata and layer files (.xml, .json, .sld)
and the text of the map PDFs (Maps/*.pdf). It looks for a stated polarisation (VV, VH, HH, HV, "dual-pol",
"polarisation"/"polarization") and records what it finds, with the file and the text around it, so every
label can be checked by hand. Nothing found -> "unknown". The post-event image listed in the EMS source
table is recorded as well.

Needs pypdf for the map PDFs:  pip install pypdf
Usage:  python Scripts/18_ems_polarisation.py
Output: Results/main_ems_polarisation.csv
"""
import glob, logging, os, re, struct, sys
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aoi_paths
import provenance

try:
    import pypdf
    from pypdf import PdfReader
except ImportError:
    sys.exit('ERROR: pypdf is missing. Install it with:  pip install pypdf')

# The EMS map PDFs are detailed vector drawings. With pypdf's default parsing limit (2 million tokens per
# stream) part of a page is skipped ("Impossible to decode XFormObject ... maximum number of tokens"), and on
# some maps that part holds the "Data sources and analysis" notes. The limit is raised so the whole page is
# read, and every skipped part is counted (pdf_parts_skipped) so an incomplete read cannot pass unnoticed.
if hasattr(pypdf, 'overwrite_configuration'):
    pypdf.overwrite_configuration(stream_parsing_work_maximum_count=200_000_000)


class _SkipCounter(logging.Handler):
    def __init__(self):
        super().__init__(); self.n = 0
    def emit(self, record):
        if 'Impossible to decode' in record.getMessage():
            self.n += 1


SKIPPED = _SkipCounter()
logging.getLogger('pypdf').addHandler(SKIPPED)

STAMP = provenance.stamp()
PATTERN = re.compile(r'\b(VV|VH|HH|HV|dual[- ]?pol\w*|polari[sz]ation\w*)\b', re.IGNORECASE)
TEXT_EXT = ('.json', '.xml', '.sld')


def read_dbf(path):
    b = open(path, 'rb').read()
    n, hl, rl = struct.unpack('<I', b[4:8])[0], struct.unpack('<H', b[8:10])[0], struct.unpack('<H', b[10:12])[0]
    fields, i = [], 32
    while b[i] != 0x0D:
        fields.append((b[i:i + 11].split(b'\0')[0].decode('latin1'), b[i + 16])); i += 32
    rows = []
    for r in range(n):
        o, row = hl + r * rl + 1, {}
        for name, ln in fields:
            row[name] = b[o:o + ln].decode('latin1').strip(); o += ln
        rows.append(row)
    return rows


def hits_in(text, where):
    out = []
    for m in PATTERN.finditer(text):
        s = ' '.join(text[max(0, m.start() - 60):m.end() + 60].split())
        out.append((m.group(1), where, s))
    return out


def scan(a):
    files = sorted(glob.glob(os.path.join(a.ems_dir, '**', '*'), recursive=True))
    hits, n_files, n_pages, post, notes = [], 0, 0, '', 0
    SKIPPED.n = 0
    for f in files:
        name, ext = os.path.basename(f), os.path.splitext(f)[1].lower()
        try:
            if ext in TEXT_EXT:
                hits += hits_in(open(f, encoding='utf-8', errors='ignore').read(), name); n_files += 1
            elif ext == '.dbf':
                rows = read_dbf(f); n_files += 1
                hits += hits_in(' | '.join(' '.join(r.values()) for r in rows), name)
                if name.endswith('_source_v1.dbf') or '_source_v' in name:
                    post = '; '.join('%s %s%s (%s)' % (r.get('source_nam', ''), r.get('src_date', ''),
                                                       r.get('source_tm', '').replace('Not Applicable', ''),
                                                       r.get('sensor_res', ''))
                                     for r in rows if r.get('eventphase', '').lower().startswith('post'))
            elif ext == '.pdf':
                reader = PdfReader(f); n_files += 1
                for k, page in enumerate(reader.pages):
                    text = page.extract_text() or ''
                    notes += 'data sources' in text.lower()
                    hits += hits_in(text, '%s p.%d' % (name, k + 1)); n_pages += 1
        except Exception as e:
            print('  warning: could not read %s (%s)' % (name, e))
    pols = sorted({h[0].upper() for h in hits if h[0].upper() in ('VV', 'VH', 'HH', 'HV')})
    label = '+'.join(pols) if pols else 'unknown'
    return dict(event=a.event, aoi=a.aoi, polarisation=label,
                post_event_source=post, n_hits=len(hits),
                evidence=' || '.join('%s: %s' % (w, s) for _, w, s in hits[:5]),
                files_scanned=n_files, pdf_pages_scanned=n_pages,
                map_notes_found=notes, pdf_parts_skipped=SKIPPED.n)


def main():
    rows = []
    for a in aoi_paths.main_aois():
        r = scan(a); rows.append(r)
        print('%s %s  %-8s  hits %d  files %d  pdf pages %d  map notes read %d  parts skipped %d'
              % (a.event, a.aoi, r['polarisation'], r['n_hits'], r['files_scanned'], r['pdf_pages_scanned'],
                 r['map_notes_found'], r['pdf_parts_skipped']))
    df = pd.DataFrame(rows).assign(**STAMP)
    out = os.path.join(aoi_paths.RESULTS, 'main_ems_polarisation.csv')
    df.to_csv(out, index=False)
    print('\n%d AOIs | %s' % (len(df), df['polarisation'].value_counts().to_dict()))
    bad = df[(df['pdf_parts_skipped'] > 0) | (df['map_notes_found'] == 0)]
    if len(bad):
        print('CHECK BY HAND (map text incomplete or notes not found): %s'
              % ', '.join(bad['event'] + ' ' + bad['aoi']))
    else:
        print('all map PDFs read completely; the data-source notes were found for every AOI')
    print('saved', out)
    print('code version: %s | run: %s' % (STAMP['git_commit'], STAMP['run_utc']))


if __name__ == '__main__':
    main()
