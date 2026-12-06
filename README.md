File Sharing With Django (WSGI)
===============================

The FastAPI/Uvicorn file-sharing app (`server.py`) rewritten with Django as a
plain **WSGI** application (no ASGI, no database). `epfa/views.py` follows
`server.py` function by function, with the same names:

| server.py        | epfa/views.py   | server.py        | epfa/views.py   |
|------------------|-----------------|------------------|-----------------|
| `retlist`        | `retlist`       | `upload_file_path` | `upload_file_path` |
| `index`          | `index`         | `upload_file`    | `upload_file`   |
| `del_item`       | `del_item`      | `dir_zip`        | `dir_zip`       |
| `nosh_item`      | `nosh_item`     | `dir_listing`    | `dir_listing`   |
| `qrcod`, `qr`, `qrres` | same      | `mkdir`          | `mkdir`         |

New: `security` (decorator, replaces `security = HTTPBasic()`) and `zipview` (archive viewer, below). The FastAPI pieces map to Django like this:
`@app.get` -> `@require_safe`, `@app.post` -> `@require_POST`,
`Depends(security)` -> `@security` (view receives `credentials`),
`templates.TemplateResponse` -> `render`, `FileResponse(path)` -> `FileResponse(open(path, 'rb'))`,
`RedirectResponse` -> `redirect`, `os.path.join(abs_path, path)` -> `safe_join(abs_path, path)`.
Routes are listed in `epfa/urls.py` in the same order as in `server.py`.

Run
---

    python -m venv .venv
    # Windows: .venv\Scripts\activate      Linux/macOS: source .venv/bin/activate
    pip install -r requirements.txt
    python manage.py runserver 0.0.0.0:8000          # development

    waitress-serve --listen=0.0.0.0:8000 --threads=8 --max-request-body-size=10737418240 epfa.wsgi:application   # production (Windows + Linux)

On Linux you can also use `gunicorn epfa.wsgi:application --bind 0.0.0.0:8000 --workers 2 --threads 4 --timeout 600`.
Docker: `docker build -t epfa . && docker run -p 80:80 -v $PWD/all_file:/epfa/all_file epfa`.
PythonAnywhere: see `pythonanywhere.txt`.

The admin password is `password = '123'` at the top of `epfa/views.py` (user name `epfa`) - change it.

Archive viewer (`zipview`)
--------------------------

Every `.zip`, `.7z` and `.rar` in the file list has a **View** button. It shows
the archive content folder by folder without downloading the archive, and every
file has its own **Download** button. If the archive is password protected the
viewer asks for the password first.

* No Python package is used. The **7-Zip command line program** does the work:
  `7z l -slt -ba` lists the files and `7z x -so` sends one file to stdout, which
  is streamed to the browser. So the program must be installed on the server:
  Debian/Ubuntu `sudo apt install p7zip-full` (or `7zip`), Windows: put `7z.exe`
  in PATH (the code looks for `7zz` or `7z`; rename if yours is called differently).
* 7-Zip handles zip (also AES), 7z (also encrypted file names) and rar. For `.rar`
  the RAR support must be present (the official 7-Zip build from 7-zip.org has it;
  on Debian it is the non-free package `7zip-rar`/`p7zip-rar`).
* The password is sent with POST (never in a URL) and is not stored, but while
  7-Zip runs it is part of the command line (`-p...`), so other users of the same
  server could see it with `ps`. Use HTTPS, otherwise it also travels in clear text.
* Everything is in one function, `zipview`, plus `templates/zipview.html`.
* To open more formats (tar, gz, iso, ...) add their extensions to the tuple at the top of `zipview`.

Differences from `server.py`
----------------------------

* `safe_join` stops `..` from escaping `all_file` (the old code allowed it).
* Folder deletion uses `shutil.rmtree` instead of `os.system("rm -r ...")`
  (names with spaces broke the shell command).
* `del`/`nosh` for a non-admin user no longer crash (`st2` was undefined).
* Hidden *folders* are now also hidden from guests (before, only hidden files were).
* QR images are made in memory (no `qr.png` file); uploads are written in chunks.
* Not ported: `database_example.py` (stand-alone demo) and `package.zip`
  (offline wheels for FastAPI). Downloads do not support HTTP Range requests,
  so seeking inside a video/audio file needs the browser to download up to that point.

Notes
-----

* Anyone can upload (like before) and uploaded `.html` files are served inline.
* Behind Apache + mod_wsgi add `WSGIPassAuthorization On`, otherwise the
  Authorization header is dropped and login will not work.
