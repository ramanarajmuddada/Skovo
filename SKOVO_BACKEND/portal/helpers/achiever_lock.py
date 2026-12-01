"""What an achiever may still change, given where their account stands.

    pending              building the application: everything is editable
    active               verified: legal name, date of birth, gender and the
                         documents the decision was made on are locked. A new
                         document is accepted only where an admin is waiting for
                         one (asked for it, or sent one back).
    suspended / banned   no changes to the profile, the application or the
                         shared domain list. A suspended achiever may still
                         send a document an admin is waiting for.

Payout details and passwords have their own routes and are not covered here:
a suspended or banned achiever keeps the right to withdraw what they earned.
"""
from portal.helpers.sp import call_proc

CLOSED = 'Your account is closed, so this cannot be changed. Contact support if you think this is a mistake.'
SUSPENDED = 'Your account is suspended, so this cannot be changed. Contact support for help.'


def state_of(row):
    return (row or {}).get('state') or 'pending'


def decided(row):
    """An admin has made the verification decision on this account."""
    return state_of(row) != 'pending' or (row or {}).get('application_status') == 'approved'


def blocked_message(row):
    """Why a suspended or banned achiever cannot change anything, else None."""
    return {'banned': CLOSED, 'suspended': SUSPENDED}.get(state_of(row))


def awaited_types(achiever_id):
    """Document types an admin is currently waiting for."""
    docs = call_proc('sp_achiever_documents_list', achiever_id) or []
    covered = {d.get('doc_type') for d in docs if (d.get('status') or '') != 'rejected'}
    sent_back = {d.get('doc_type') for d in docs if (d.get('status') or '') == 'rejected'} - covered
    asked = {r.get('doc_type') for r in (call_proc('sp_achiever_doc_requests_list', achiever_id) or [])
             if not r.get('fulfilled')}
    return sent_back | asked


def upload_error(row, achiever_id, doc_type, required_types):
    """Why this document cannot be attached now, else None.

    `required_types` lets a verified achiever fill a required document they do
    not have yet (one that was added after they were approved).
    """
    if state_of(row) == 'banned':
        return CLOSED
    if not decided(row):
        return None
    if doc_type in awaited_types(achiever_id):
        return None
    if state_of(row) == 'suspended':
        return SUSPENDED
    docs = call_proc('sp_achiever_documents_list', achiever_id) or []
    if doc_type in required_types and not any(
            d.get('doc_type') == doc_type and (d.get('status') or '') != 'rejected' for d in docs):
        return None
    return ('Your documents are locked after approval. You can upload one when an admin '
            'asks for it or sends one back.')


def delete_error(row):
    """Why a document cannot be removed now, else None."""
    if blocked_message(row):
        return blocked_message(row)
    if decided(row):
        return 'Your documents are locked after approval. Ask an admin to send one back if it is wrong.'
    return None


def locked_profile_error(row, data, identity):
    """Why this profile save is refused, else None.

    Only a real change is refused: the profile screen sends every field back, and
    a detail that was never filled in may still be filled in once.
    """
    if not decided(row):
        return None

    def changed(key, stored, norm):
        if key not in data or not stored:
            return False
        return norm(data.get(key)) != norm(stored)

    fields = []
    if changed('full_name', (row or {}).get('full_name'),
               # a blank name is ignored by the save, so it is not a change
               lambda v: (v or '').strip() or ((row or {}).get('full_name') or '').strip()):
        fields.append('name')
    if changed('date_of_birth', identity.get('date_of_birth'), lambda v: str(v or '').strip()[:10]):
        fields.append('date of birth')
    if changed('gender', identity.get('gender'), lambda v: str(v or '').strip().lower()):
        fields.append('gender')
    if not fields:
        return None
    what = fields[0] if len(fields) == 1 else ', '.join(fields[:-1]) + ' and ' + fields[-1]
    return (f'Your {what} cannot be changed after verification, because it was checked against '
            'your documents. Contact support to correct it.')
