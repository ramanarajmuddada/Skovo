"""
Read a college list out of a PDF.

The lists the admin uploads are spreadsheets printed to PDF. A wide sheet does
not fit one page, so it comes out as blocks of columns: pages 1-6 hold the
names, pages 7-12 the next few columns of *the same rows*, and so on, with the
column titles only on the first page of each block. A table-per-page reader
sees 78 unrelated fragments, many with missing borders.

What holds is the geometry. Rows sit at the same height on the n-th page of
every block, so the ruled rows of the block that carries the names are applied
to the matching page of every other block, and each line of text is placed in a
column by where it starts. An ordinary table (one block, titles repeated or on
the first page only) is the same thing with nothing to join.
"""
import io
import re

MAX_PAGES = 600

# field → the column titles that mean it (compared letters-only)
_HEADERS = {
    'sno': ('sno', 'slno', 'srno', 'serialno', 'no'),
    'district': ('district',),
    'name': ('collegename', 'nameofthecollege', 'nameofcollege', 'institutename',
             'institutionname', 'college', 'name'),
    'type': ('collegetype', 'type', 'institutiontype', 'management', 'category'),
    'status': ('status',),
    'state': ('state',),
    'city': ('city', 'location', 'town'),
    'established_year': ('establishedyear', 'yearofestablishment', 'established'),
    'accreditation': ('accreditation', 'affiliation'),
    'naac_grade': ('naacgrade', 'naac'),
    'nirf': ('nirfranking', 'nirfrank', 'nirf'),
    'annual_fees_min': ('annualfeesmin', 'feesmin', 'minfees', 'annualfees', 'fees'),
    'annual_fees_max': ('annualfeesmax', 'feesmax', 'maxfees'),
    'hostel_fee': ('hostelfeeyr', 'hostelfee', 'hostelfees'),
    'placement_rate': ('placementrate', 'placement'),
    'avg_package': ('avgpackagelpa', 'avgpackage', 'averagepackage'),
    'highest_package': ('highestpackagelpa', 'highestpackage'),
    'contact_info': ('contactinfo', 'contact', 'contactdetails'),
    'website_url': ('websiteurl', 'website'),
    'entrance_exams_accepted': ('entranceexamsaccepted', 'entranceexams'),
    'facilities': ('facilities',),
    'top_recruiters': ('toprecruiters', 'recruiters'),
    'admission_process': ('admissionprocess', 'admission'),
    'about': ('aboutcollege', 'about'),
    'logo_url': ('collegelogourl', 'logourl', 'logo'),
    'banner_url': ('bannerurl', 'banner'),
    'subdomain': ('institutionsubdomain', 'subdomain'),
}
_BY_TITLE = {t: f for f, titles in _HEADERS.items() for t in titles}


def _title_field(title):
    # "Annual Fees Min (₹)" and "Hostel Fee (₹/yr)": the unit in brackets is
    # dropped first, then tried again with it for titles that rely on it.
    bare = re.sub(r'[^a-z]', '', re.sub(r'\([^)]*\)', '', title.lower()))
    return _BY_TITLE.get(bare) or _BY_TITLE.get(re.sub(r'[^a-z]', '', title.lower()))


class PdfError(ValueError):
    """A problem with the file that the admin can act on."""


def _cluster(values, gap=3.0):
    out = []
    for v in sorted(values):
        if not out or v - out[-1] > gap:
            out.append(v)
    return out


def _runs(page):
    """Pieces of text that were drawn together — one line of one cell."""
    out, run, prev = [], [], None
    for c in page.chars:
        if prev is not None and (abs(c['top'] - prev['top']) > 2
                                 or c['x0'] - prev['x1'] > 3 or c['x0'] < prev['x0'] - 1):
            out.append(run)
            run = []
        run.append(c)
        prev = c
    if run:
        out.append(run)
    res = []
    for r in out:
        s = ''.join(c['text'] for c in r).strip()
        if s:
            res.append({'x0': r[0]['x0'], 'x1': r[-1]['x1'], 'top': r[0]['top'], 'text': s})
    return res


def _grid(page):
    """Column and row edges from the ruled lines."""
    xs = _cluster([e['x0'] for e in page.edges if e['orientation'] == 'v'])
    ys = _cluster([e['top'] for e in page.edges if e['orientation'] == 'h'])
    return xs, ys


def _index(edges, value):
    """Which gap between `edges` holds `value`."""
    i = 0
    for n, e in enumerate(edges):
        if value >= e - 1.5:
            i = n
    return i


def _column(edges, run):
    start = _index(edges, run['x0'])
    # Left-aligned text belongs to the column it starts in, however far a long
    # line overflows. Centred text is placed by its middle.
    if run['x0'] - edges[start] <= 6:
        return start
    return _index(edges, (run['x0'] + run['x1']) / 2)


def _join(lines):
    out = ''
    for ln in lines:
        out = ln if not out else (out + ln if out.endswith('-') else f'{out} {ln}')
    return re.sub(r'\s+', ' ', out).strip()


def _header_of(runs, xs, ys):
    """{column: field} if the first ruled row of this page is a title row."""
    if len(ys) < 2:
        return None
    cells = {}
    for r in runs:
        if ys[0] - 1.5 <= r['top'] < ys[1] - 1.5:
            cells.setdefault(_column(xs, r), []).append(r['text'])
    if not cells:
        return None
    fields = {col: _title_field(_join(v)) for col, v in cells.items()}
    return fields if all(fields.values()) else None


def extract(data):
    """Return {'rows': [{field: text}], 'pages': n, 'columns': [fields]}."""
    import pdfplumber

    try:
        pdf = pdfplumber.open(io.BytesIO(data))
        pages = pdf.pages
    except Exception as e:
        raise PdfError('That file could not be read as a PDF.') from e

    with pdf:
        if len(pages) > MAX_PAGES:
            raise PdfError(f'The PDF has more than {MAX_PAGES} pages — split it and upload in parts.')

        # Split into blocks: a title row starts one.
        blocks = []
        for page in pages:
            runs = _runs(page)
            xs, ys = _grid(page)
            header = _header_of(runs, xs, ys) if xs else None
            if header:
                blocks.append({'header': header, 'pages': []})
            elif not blocks:
                if not runs:
                    continue
                raise PdfError(
                    'No column titles found. The first page needs a table whose first row names the '
                    'columns, including "College Name".')
            blocks[-1]['pages'].append({'runs': runs, 'xs': xs, 'ys': ys, 'titled': bool(header)})

        if not any('name' in b['header'].values() for b in blocks):
            raise PdfError('No "College Name" column was found in this PDF.')

        # A block with names starts a set of rows; the blocks after it, without
        # names, add columns to those rows page by page.
        records, columns, base = [], set(), []
        for block in blocks:
            header = block['header']
            columns.update(header.values())
            is_base = 'name' in header.values()
            if not is_base and not base:
                raise PdfError('The PDF starts with columns that have no college names.')

            # Column edges are shared by the whole block: some pages draw fewer.
            xs = _cluster([x for p in block['pages'] for x in p['xs']], gap=4.0)
            if is_base:
                base = []

            for n, page in enumerate(block['pages']):
                if is_base:
                    ys = page['ys']
                    rows = [dict() for _ in ys]
                    base.append((ys, rows, page['titled']))
                    first = 1 if page['titled'] else 0
                else:
                    if n >= len(base):
                        if page['runs']:
                            raise PdfError(
                                'The column groups in this PDF have different page counts, so rows '
                                'cannot be matched safely.')
                        continue
                    ys, rows, _ = base[n]
                    first = 1 if page['titled'] else 0
                if not ys:
                    continue
                cells = {}
                for r in page['runs']:
                    row = _index(ys, r['top'])
                    if row < first:
                        continue
                    cells.setdefault((row, _column(xs, r)), []).append(r)
                for (row, col), runs in cells.items():
                    field = header.get(col)
                    if field:
                        runs.sort(key=lambda r: (round(r['top']), r['x0']))
                        rows[row][field] = _join([r['text'] for r in runs])

            if is_base:
                records.append(base)

        out = []
        for block in records:
            for _, rows, _ in block:
                for row in rows:
                    name = (row.get('name') or '').strip()
                    if not name:
                        continue
                    # A band such as "HYDERABAD" repeated across the sheet is a
                    # section title, not a college.
                    if not row.get('sno') and row.get('district', '').lower() == name.lower():
                        continue
                    out.append(row)
        return {'rows': out, 'pages': len(pages), 'columns': sorted(columns)}
