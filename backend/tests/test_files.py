import io


def test_file_upload(client, user_session, normal_user):
    file_content = b"Hello, this is a test file."
    resp = client.post(
        "/api/files/upload",
        files={"files": ("test.txt", io.BytesIO(file_content), "text/plain")},
        cookies={"session_token": user_session},
    )
    assert resp.status_code == 200
    files = resp.json()
    assert len(files) == 1
    assert files[0]["original_name"] == "test.txt"
    assert files[0]["mime_type"] == "text/plain"
    assert files[0]["status"] == "uploaded"


def test_file_list(client, user_session):
    file_content = b"test content"
    client.post(
        "/api/files/upload",
        files={"files": ("doc.txt", io.BytesIO(file_content), "text/plain")},
        cookies={"session_token": user_session},
    )
    resp = client.get("/api/files", cookies={"session_token": user_session})
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_zip_file_pending_confirmation(client, user_session):
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("test.txt", "hello")
    buf.seek(0)
    resp = client.post(
        "/api/files/upload",
        files={"files": ("archive.zip", buf, "application/zip")},
        cookies={"session_token": user_session},
    )
    assert resp.status_code == 200
    assert resp.json()[0]["status"] == "pending_confirmation"


def test_cross_user_file_access(client, user_session, admin_session, normal_user, admin_user, db):
    from app.db.models import File as FileModel
    f = FileModel(id="f_admin", user_id=admin_user.id, original_name="admin_doc.txt",
                  storage_path="/tmp/admin_doc.txt", mime_type="text/plain", size=10)
    db.add(f)
    db.commit()
    resp = client.get("/api/files/f_admin", cookies={"session_token": user_session})
    assert resp.status_code == 404


def test_file_delete(client, user_session):
    file_content = b"delete me"
    upload_resp = client.post(
        "/api/files/upload",
        files={"files": ("del.txt", io.BytesIO(file_content), "text/plain")},
        cookies={"session_token": user_session},
    )
    file_id = upload_resp.json()[0]["id"]
    resp = client.delete(f"/api/files/{file_id}", cookies={"session_token": user_session})
    assert resp.status_code == 200
