"""
Admin: upload a college list as a PDF, and decide students' college requests.

Upload is two calls on purpose. `extract` reads the file and writes nothing;
the admin reviews and corrects what came out; `publish` writes only what they
send back.
"""
from flask import jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_restx import Resource

from portal.helpers import college_data as cd
from portal.helpers import college_directory as directory
from portal.helpers.admin_auth import AREA_CONTENT, can
from portal.helpers.college_pdf import PdfError, extract
from portal.helpers.error_capture import capture_error
from portal.helpers.helpers import serialize_datetime
from portal.helpers.notifications import notify_user
from portal.helpers.sp import call_proc, call_proc_one
from portal.models import db
from . import ns, logger

MAX_PDF_BYTES = 15 * 1024 * 1024
MAX_PUBLISH = 3000
STATUSES = ('pending', 'approved', 'rejected')


def _ok(response, **extra):
    return jsonify(response=response, status=200, bool=True, **extra)


def _fail(message, status=400, **extra):
    return jsonify(response={'message': message, **extra}, status=status, bool=False)


def _denied():
    return _fail('Admin access required', 403)


def _crash(where, e):
    db.session.rollback()
    logger.error(f"Error in {where}: {e}")
    return _fail('Internal Server Error', 500, error_id=capture_error(e))


def _off_thread(fn, *args):
    """A long PDF takes tens of seconds of pure CPU. Under the eventlet worker
    that would freeze every other request in the process, so run it on a real
    thread."""
    try:
        from eventlet import patcher, tpool
        if patcher.is_monkey_patched('thread'):
            return tpool.execute(fn, *args)
    except ImportError:
        pass
    return fn(*args)


@ns.route('/college-upload/extract')
class CollegeUploadExtract(Resource):
    @ns.doc(description='Read a college-list PDF and return the rows for review. Writes nothing.')
    @jwt_required()
    def post(self):
        if not can(AREA_CONTENT):
            return _denied()
        try:
            upload = request.files.get('file')
            if not upload or not upload.filename:
                return _fail('Choose a PDF file.')
            data = upload.read(MAX_PDF_BYTES + 1)
            if len(data) > MAX_PDF_BYTES:
                return _fail('The PDF is larger than 15 MB.')
            if not data.startswith(b'%PDF-'):
                return _fail('That is not a PDF file.')

            try:
                result = _off_thread(extract, data)
            except PdfError as e:
                return _fail(str(e))

            known = directory.places()
            listed = directory.load_directory()
            seen = cd.Directory()
            rows = []
            for i, raw in enumerate(result['rows']):
                rec = directory.record_from_row(raw, known)
                match = listed.duplicate(rec)
                repeat = seen.duplicate(rec, by_website=False)
                seen.add({**rec, 'id': i})
                problems = []
                if cd.name_error(rec['name']):
                    problems.append(cd.name_error(rec['name']))
                if not rec['ownership']:
                    problems.append('Government or Private is not stated — choose one.')
                notes = []
                if rec['achievements']:
                    notes.append(f"{rec['achievements'][0]} — kept as text, not as a rank.")
                if rec['status_text'] and not rec['status_text'].lower().startswith('active'):
                    notes.append(f"Status in the file: {rec['status_text']}")
                similar = [] if match else listed.similar(rec)
                if similar:
                    notes.append('Similar to a listed college: ' + ', '.join(s['name'] for s in similar)
                                 + '. Tick the row only if it is a different college.')
                rows.append({
                    **rec,
                    'row': i + 1,
                    'existing': {'id': match['id'], 'name': match['name']} if match else None,
                    'repeat_of': repeat['name'] if repeat else None,
                    'possible_duplicate': bool(similar),
                    'problems': problems,
                    'notes': notes,
                })

            serials = sorted(int(r['sno']) for r in rows if (r['sno'] or '').isdigit())
            missing = (sorted(set(range(serials[0], serials[-1] + 1)) - set(serials))
                       if serials else [])
            return _ok({
                'file_name': upload.filename[:200],
                'pages': result['pages'],
                'colleges': rows,
                'summary': {
                    'found': len(rows),
                    'government': sum(r['ownership'] == 'government' for r in rows),
                    'private': sum(r['ownership'] == 'private' for r in rows),
                    'unclassified': sum(not r['ownership'] for r in rows),
                    'already_listed': sum(bool(r['existing']) for r in rows),
                    'repeated_in_file': sum(bool(r['repeat_of']) for r in rows),
                    'first_serial': serials[0] if serials else None,
                    'last_serial': serials[-1] if serials else None,
                    'missing_serials': missing[:50],
                },
            })
        except Exception as e:
            return _crash('POST /admin/college-upload/extract', e)


@ns.route('/college-upload/publish')
class CollegeUploadPublish(Resource):
    @ns.doc(description=(
        'Add the reviewed colleges. JSON {"colleges": [...], "update_existing": bool}. '
        'A college already listed is skipped, or with update_existing has its '
        'details filled in from the file. One bad row does not stop the rest.'))
    @jwt_required()
    def post(self):
        if not can(AREA_CONTENT):
            return _denied()
        try:
            body = request.get_json(silent=True) or {}
            records = body.get('colleges')
            if not isinstance(records, list) or not records:
                return _fail('There are no colleges to publish.')
            if len(records) > MAX_PUBLISH:
                return _fail(f'Publish at most {MAX_PUBLISH} colleges at a time.')
            update_existing = bool(body.get('update_existing'))
            admin_id = get_jwt_identity()
            known = directory.places()
            listed = directory.load_directory()

            counts = {'created': 0, 'updated': 0, 'skipped': 0}
            skipped = []

            def skip(i, name, reason):
                counts['skipped'] += 1
                skipped.append({'row': i, 'name': name, 'reason': reason})

            added = set()
            for i, raw in enumerate(records, start=1):
                raw = raw if isinstance(raw, dict) else {}
                row = raw.get('row') or i
                rec, error = directory.clean_record(raw, known)
                if error:
                    skip(row, rec['name'], error)
                    continue
                try:
                    match = listed.duplicate(rec)
                    if match and match['id'] in added:
                        skip(row, rec['name'], 'Repeated in this upload.')
                    elif match and not update_existing:
                        skip(row, rec['name'], 'Already listed.')
                    elif match:
                        if directory.update(match['id'], rec, admin_id):
                            db.session.commit()
                            counts['updated'] += 1
                            added.add(match['id'])
                        else:
                            skip(row, rec['name'], 'The listed college could not be updated.')
                    else:
                        college_id = directory.create(rec, admin_id)
                        db.session.commit()
                        counts['created'] += 1
                        added.add(college_id)
                        listed.add({**rec, 'id': college_id})
                except Exception as row_error:
                    db.session.rollback()
                    logger.error(f"college publish row {row} failed: {row_error}")
                    skip(row, rec['name'], 'Could not be saved.')

            logger.info(f"Admin {admin_id} published colleges: {counts}")
            return _ok({**counts, 'skipped_rows': skipped[:300],
                        'message': f"{counts['created']} added, {counts['updated']} updated, "
                                   f"{counts['skipped']} skipped."})
        except Exception as e:
            return _crash('POST /admin/college-upload/publish', e)


# ── College requests ─────────────────────────────────────────────────────────

def _group_key(r):
    return (r['name_key'], (r.get('state') or '').lower())


def _groups(rows, listed, pending):
    """Requests for one college, as one entry."""
    groups = {}
    for r in sorted(rows, key=lambda r: str(r.get('created_at'))):
        # Decided requests also split by outcome, so a college rejected once and
        # approved later reads as two events.
        key = _group_key(r) + (() if pending else (r.get('college_id'), r.get('admin_note')))
        g = groups.get(key)
        if not g:
            g = groups[key] = {
                'id': r['id'], 'name': r['name'], 'ownership': r['ownership'],
                'city': r.get('city'), 'district': r.get('district'), 'state': r.get('state'),
                'website_url': r.get('website_url'), 'status': r['status'],
                'admin_note': r.get('admin_note'), 'college_id': r.get('college_id'),
                'college_name': r.get('college_name'),
                'created_at': serialize_datetime(r.get('created_at')),
                'reviewed_at': serialize_datetime(r.get('reviewed_at')),
                'requests': [], 'matches': [],
            }
            if pending:
                dup = listed.duplicate(r)
                found = [dup] if dup else []
                found += [m for m in listed.similar(r) if not dup or m['id'] != dup['id']]
                g['matches'] = [{'id': m['id'], 'name': m['name'], 'city': m['city'],
                                 'district': m['district'], 'exact': bool(dup) and m['id'] == dup['id'],
                                 'is_active': bool(m['is_active'])} for m in found]
        g['website_url'] = g['website_url'] or r.get('website_url')
        g['requests'].append({
            'id': r['id'], 'student_id': r['user_id'],
            'student_name': r.get('student_name'), 'student_email': r.get('student_email'),
            'notes': r.get('notes'), 'created_at': serialize_datetime(r.get('created_at')),
        })
    # Longest waiting first while pending; most recent first once decided.
    return list(groups.values()) if pending else list(reversed(list(groups.values())))


@ns.route('/college-requests')
class CollegeRequestList(Resource):
    @ns.doc(description='Colleges students have asked for. ?status=pending|approved|rejected')
    @jwt_required()
    def get(self):
        if not can(AREA_CONTENT):
            return _denied()
        try:
            status = request.args.get('status') or 'pending'
            if status not in STATUSES:
                return _fail('Unknown status.')
            by_status = {s: call_proc('sp_college_requests_by_status', s) or [] for s in STATUSES}
            listed = directory.load_directory()
            return _ok({
                'requests': _groups(by_status[status], listed, status == 'pending'),
                'counts': {
                    'pending': len({_group_key(r) for r in by_status['pending']}),
                    'approved': len(by_status['approved']),
                    'rejected': len(by_status['rejected']),
                },
            })
        except Exception as e:
            return _crash('GET /admin/college-requests', e)


def _pending_group(request_id):
    """The request and every pending request for the same college."""
    first = call_proc_one('sp_college_request_get', request_id)
    if not first:
        return None, []
    rows = [r for r in call_proc('sp_college_requests_by_status', 'pending') or []
            if _group_key(r) == _group_key(first)]
    return first, rows


@ns.route('/college-requests/<string:request_id>/approve')
class CollegeRequestApprove(Resource):
    @ns.doc(description=(
        'Add the requested college (with any corrections) and tell the students. '
        'Pass college_id to say it is a college that is already listed.'))
    @jwt_required()
    def post(self, request_id):
        if not can(AREA_CONTENT):
            return _denied()
        try:
            body = request.get_json(silent=True) or {}
            admin_id = get_jwt_identity()
            first, group = _pending_group(request_id)
            if not first:
                return _fail('Request not found.', 404)
            if first['status'] != 'pending' or not group:
                return _fail(f"This request is already {first['status']}.", 409)

            college_id = body.get('college_id')
            created = False
            if college_id:
                college = call_proc_one('sp_colleges_get', college_id)
                if not college or college.get('deleted_at'):
                    return _fail('That college no longer exists.', 404)
            else:
                known = directory.places()
                rec, error = directory.clean_record({
                    'name': body.get('name', first['name']),
                    'type': body.get('type') or body.get('ownership') or first['ownership'],
                    'ownership': body.get('ownership') or first['ownership'],
                    'city': body.get('city', first.get('city')),
                    'district': body.get('district', first.get('district')),
                    'state': body.get('state', first.get('state')),
                    'website_url': body.get('website_url', first.get('website_url')),
                }, known)
                if error:
                    return _fail(error)
                match = directory.load_directory().duplicate(rec)
                if match:
                    college_id = match['id']
                    college = call_proc_one('sp_colleges_get', college_id)
                else:
                    college_id = directory.create(rec, admin_id)
                    college = call_proc_one('sp_colleges_get', college_id)
                    created = True
            if not college.get('is_active'):
                db.session.rollback()
                return _fail(f"\"{college['name']}\" is listed but set Inactive, so students cannot "
                             'see it. Make it Active on the Colleges page, then approve.', 409)

            resolved = []
            for r in group:
                done = call_proc_one('sp_college_request_resolve', r['id'], 'approved',
                                     college_id, None, admin_id)
                if done and int(done.get('changed') or 0):
                    resolved.append(r)
                    call_proc('sp_preferred_college_set', r['user_id'], college_id, 1)
            if not resolved:
                db.session.rollback()
                return _fail('This request has already been decided.', 409)
            db.session.commit()

            for r in resolved:
                notify_user(r['user_id'], 'Your college has been added',
                            f"{college['name']} is now in the college list.",
                            reference_type='college_request', reference_id=r['id'])
            message = (f"{college['name']} added to the college list." if created
                       else f"Linked to {college['name']}, which was already listed.")
            return _ok({'message': message, 'created': created, 'college_id': college_id,
                        'students': len(resolved)})
        except Exception as e:
            return _crash('POST /admin/college-requests/approve', e)


@ns.route('/college-requests/<string:request_id>/reject')
class CollegeRequestReject(Resource):
    @ns.doc(description='Turn a request down. JSON {"reason": "..."} — the students see it.')
    @jwt_required()
    def post(self, request_id):
        if not can(AREA_CONTENT):
            return _denied()
        try:
            reason = cd.text((request.get_json(silent=True) or {}).get('reason'), 500)
            if not reason:
                return _fail('Give a reason — the student sees it.')
            admin_id = get_jwt_identity()
            first, group = _pending_group(request_id)
            if not first:
                return _fail('Request not found.', 404)
            resolved = []
            for r in group:
                done = call_proc_one('sp_college_request_resolve', r['id'], 'rejected',
                                     None, reason, admin_id)
                if done and int(done.get('changed') or 0):
                    resolved.append(r)
            if not resolved:
                db.session.rollback()
                return _fail(f"This request is already {first['status']}.", 409)
            db.session.commit()
            for r in resolved:
                notify_user(r['user_id'], 'College request not approved',
                            f"{r['name']}: {reason}",
                            reference_type='college_request', reference_id=r['id'])
            return _ok({'message': 'Request rejected.', 'students': len(resolved)})
        except Exception as e:
            return _crash('POST /admin/college-requests/reject', e)
