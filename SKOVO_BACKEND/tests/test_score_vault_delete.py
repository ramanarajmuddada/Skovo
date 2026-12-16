"""Deleting a vault document takes its points back."""
import uuid

from sqlalchemy import text

from tests.test_score_api import auth, body, client  # noqa: F401 - fixtures


def _score(client, auth, user):
    return body(client.get('/v1/readiness/score', headers=auth(user)))['response']['score']


def _upload(client, auth, user, category='general'):
    r = client.post('/v1/document-vault/', headers=auth(user), json={
        'name': 'doc', 'file_url': f'/uploads/{uuid.uuid4()}.pdf', 'file_type': 'pdf',
        'file_size': 200000, 'category': category})
    return r.get_json()['response']['id']


def _delete(client, auth, user, doc):
    assert client.delete(f'/v1/document-vault/{doc}', headers=auth(user)).status_code == 200


def _clean(db, user):
    db.session.execute(text('DELETE FROM document_vault WHERE user_id = :u'), {'u': user})
    db.session.commit()


def test_delete_takes_the_points_back(client, auth, user, rules, db):
    start = _score(client, auth, user)
    a, b = _upload(client, auth, user), _upload(client, auth, user)
    assert _score(client, auth, user) == start + 4
    _delete(client, auth, user, a)
    assert _score(client, auth, user) == start + 2
    _delete(client, auth, user, b)
    assert _score(client, auth, user) == start
    _upload(client, auth, user)
    assert _score(client, auth, user) == start + 2
    _clean(db, user)


def test_points_left_by_an_old_delete_are_corrected_on_read(client, auth, user, rules, db):
    start = _score(client, auth, user)
    a = _upload(client, auth, user)
    db.session.execute(text('UPDATE document_vault SET is_active = 0 WHERE id = :i'), {'i': a})
    db.session.commit()
    assert _score(client, auth, user) == start
    _clean(db, user)


def test_all_folders_points_need_all_folders(client, auth, user, rules, db):
    start = _score(client, auth, user)
    docs = [_upload(client, auth, user, c) for c in ('id_proof', 'marksheet', 'certificate', 'resume')]
    assert _score(client, auth, user) == start + 4 * 2 + 5
    _delete(client, auth, user, docs[0])
    assert _score(client, auth, user) == start + 3 * 2
    r = client.put(f'/v1/document-vault/{docs[1]}', headers=auth(user), json={'category': 'id_proof'})
    assert r.status_code == 200
    assert _score(client, auth, user) == start + 3 * 2
    _upload(client, auth, user, 'marksheet')
    assert _score(client, auth, user) == start + 4 * 2 + 5
    _clean(db, user)
