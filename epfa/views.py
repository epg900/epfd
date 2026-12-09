import base64
import functools
import mimetypes
import os
import sys
import shutil
import subprocess
from io import BytesIO
from types import SimpleNamespace
from .sevenzip import ztree
import mimetypes
import qrcode
from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse
from django.shortcuts import redirect, render
from django.utils._os import safe_join  # like os.path.join, but refuses paths outside the folder
from django.utils.http import content_disposition_header
from django.views.decorators.http import require_http_methods, require_POST, require_safe

root_path = str(settings.BASE_DIR)
abs_path = os.path.join(root_path, 'all_file')
upload_path = os.path.join(root_path, 'all_file')
varlist = ['folder', 'image', 'audio', 'video', 'pdf', 'file']
password = '123'
sevenz = './7zz' if sys.platform=='linux' else './7-zip/7z.exe' # 7-Zip command line program, used by zipview

# In FastAPI:  credentials: Annotated[HTTPBasicCredentials, Depends(security)]
# In Django:   put @security under the route decorator, the view gets "credentials".
def security(view):
    @functools.wraps(view)
    def wrapper(request, *args, **kwargs):
        credentials = None
        try:
            scheme, token = request.META['HTTP_AUTHORIZATION'].split(' ', 1)
            username, colon, passwd = base64.b64decode(token).decode().partition(':')
            if scheme.lower() == 'basic' and colon:
                credentials = SimpleNamespace(username=username, password=passwd)
        except Exception:
            pass
        if credentials is None:
            return HttpResponse('Not authenticated', status=401, headers={'WWW-Authenticate': 'Basic'})
        return view(request, *args, credentials=credentials, **kwargs)
    return wrapper


def retlist(path="", sh=False):
    all_list = []
    for i in range(0, 7):
        all_list.append([])
    new_path = os.path.join(abs_path, path)
    files0 = os.listdir(os.path.join(abs_path, path))
    files = []
    for ff in files0:
        if sh == False:
            if not ff.startswith('.'):
                files.append(ff)
        else:
            files.append(ff)
    files.sort()
    for f in files:
        if os.path.isdir(os.path.join(new_path, f)):
            all_list[0].append(f)
        if os.path.isfile(os.path.join(new_path, f)):
            filetype = os.path.splitext(os.path.join(new_path, f))
            if [x for x in ['jpg', 'png', 'bmp', 'jpeg', 'gif'] if x in filetype[1]]:
                all_list[1].append(f)
            elif [x for x in ['mp3', 'wav'] if x in filetype[1]]:
                all_list[2].append(f)
            elif [x for x in ['mp4', 'mkv', 'mpg', 'mpeg', 'avi'] if x in filetype[1]]:
                all_list[3].append(f)
            elif [x for x in ['pdf'] if x in filetype[1]]:
                all_list[4].append(f)
            else:
                all_list[5].append(f)
    return all_list


@require_safe
@security
def index(request, credentials):
    delitem = 0
    if credentials.username == 'epfa' and credentials.password == password:
        delitem = 1
    if delitem == 1:
        lst = retlist(sh=True)
    else:
        lst = retlist()
    return render(request, "index.html", {
        "path": "",
        "all_list": lst,
        "varlist": varlist,
        "delitem": delitem
    })


# Uncomment if you need this functionality (and add  path('rm/<code>/<path>', views.rm_file)  to urls.py)
'''
import pyotp, glob
@require_safe
def rm_file(request, code, path):
    otp_chk = pyotp.TOTP('EBRAHIMARSHAGOOGLE')
    if otp_chk.now() == code:
        files = glob.glob(f'{abs_path}/{path}')
        for file in files:
            os.remove(file)
    return redirect("/")
'''


@require_safe
@security
def del_item(request, path, credentials):
    st2 = ""
    if credentials.username == 'epfa' and credentials.password == password:
        split_text = path.split('/')
        split_text[-1] = ""
        st2 = '/'.join(split_text)
        if os.path.isdir(safe_join(abs_path, path).replace("\\","/")):
            shutil.rmtree(safe_join(abs_path, path).replace("\\","/"))
        else:
            os.remove(safe_join(abs_path, path).replace("\\","/"))
    return redirect(f"/{st2}")


@require_safe
@security
def nosh_item(request, path, credentials):
    st2 = ""
    if credentials.username == 'epfa' and credentials.password == password:
        split_text = path.split('/')
        if not split_text[-1].startswith('.'):
            split_text[-1] = '.' + split_text[-1]
        else:
            split_text[-1] = split_text[-1][1:]
        st = '/'.join(split_text)
        split_text[-1] = ""
        st2 = '/'.join(split_text)
        os.rename(safe_join(abs_path, path), safe_join(abs_path, st))
    return redirect(f"/{st2}")


@require_safe
def qrcod(request, path):
    qp = request.GET
    txt = path
    for i, (k, v) in enumerate(qp.items()):
        if i == 0:
            txt += f'?{k}={v}'
        if i > 0:
            txt += f'&{k}={v}'
    img = qrcode.make(txt)
    buf = BytesIO()
    img.save(buf)
    return HttpResponse(buf.getvalue(), content_type='image/png')


@require_safe
def qr(request):
    return HttpResponse('''
        <!DOCTYPE html>
        <html>
        <body>
        <h2>Enter String for Qr code</h2>
        <form action="/qrres"  method="POST">
          <label for="txt">Enter your text: </label>
          <input type="text" id="txt" name="txt" value="" autofocus >
          <input type="submit" value="Generate Qr Code">
        </form>
        </body>
        </html>
    ''')


@require_POST
def qrres(request):
    img = qrcode.make(request.POST['txt'])
    buf = BytesIO()
    img.save(buf)
    return HttpResponse(buf.getvalue(), content_type='image/png')


@require_safe
@security
def mkdir(request, path, credentials):
    if credentials.username == 'epfa' and credentials.password == password:
        os.mkdir(safe_join(abs_path, path))
    return redirect(f"/{path}")


@require_POST
def upload_file_path(request, path):
    for fi in request.FILES.getlist('file'):
        file_path0 = safe_join(abs_path, path)
        file_path = safe_join(file_path0, fi.name)
        with open(file_path, "wb") as f:
            for chunk in fi.chunks():
                f.write(chunk)
    return redirect(f"/{path}")


@require_POST
def upload_file(request):
    for fi in request.FILES.getlist('file'):
        file_path = safe_join(abs_path, fi.name)
        with open(file_path, "wb") as f:
            for chunk in fi.chunks():
                f.write(chunk)
    return redirect("/")


@require_safe
@security
def dir_zip(request, path, credentials):
    path = path.strip('/')
    full_path = safe_join(abs_path, path)
    delitem = 0
    if credentials.username == 'epfa' and credentials.password == password:
        delitem = 1
    if os.path.isdir(full_path):
        if delitem == 1:
            shutil.make_archive(os.path.join(root_path, 'download'), 'zip', full_path)
            return FileResponse(open(os.path.join(root_path, 'download.zip'), 'rb'))
    raise Http404("File not found")


# View the files inside a .zip / .7z / .rar without downloading it. No python package is
# used: the 7-Zip program (7zz / 7z) lists the files and sends one file to stdout.
# The page is one <form method="post">: the buttons send  d=<folder>  (open a folder)
# or  f=<file name>  (download that file), and pw=<password> is kept in a hidden field.
@require_http_methods(['GET', 'POST'])
@security
def zipview(request, path, credentials):
    path = path.strip('/')
    full_path = safe_join(abs_path, path)
    delitem = 0
    if credentials.username == 'epfa' and credentials.password == password:
        delitem = 1
    if sevenz is None:
        context["error"] = "7-Zip is not installed on the server (install 7zz or p7zip-full)."
        return render(request, "zipview.html", context, status=500)
    pw = False
    # "--" ends the switches (and @listfile parsing), -spd turns wildcards off in file names.
    opts = ['-sccUTF-8', '-spd'] + ([f'-p{pw}'] if pw else [])
    quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 1) list: "7z l -slt -ba" prints one "Key = value" block per file
    out = subprocess.run([sevenz, "l", "-slt", "-ba", full_path],capture_output=True, text=True, encoding="utf-8", errors="replace",).stdout
    outhtml = ztree(out).format(prepath=path.split('/')[-1])
    return render(request, "zipview.html", {'output' : outhtml , 'path' : path, 'var' : True })

@require_safe
@security
def dir_listing(request, path, credentials):
    path = path.rstrip('/')
    full_path = safe_join(abs_path, path)
    split_path = path.split('/')
    premission = True
    for sp in split_path:
        if sp.startswith('.'):
            premission = False
    delitem = 0
    if credentials.username == 'epfa' and credentials.password == password:
        delitem = 1
    if delitem == 0 and premission == False:
        raise Http404("File not found")
    if os.path.isdir(full_path):
        if delitem == 1:
            lst = retlist(path, True)
        else:
            lst = retlist(path)

        return render(request, "index.html", {
            "path": path,
            "all_list": lst,
            "varlist": varlist,
            "delitem": delitem
        })
    else:
        if os.path.exists(full_path):
            return FileResponse(open(full_path, 'rb'))
        else:
            raise Http404("File not found")

def zipdown(request, path, zpath):
    if os.path.exists('./temp'):
        shutil.rmtree('./temp')
    os.mkdir('./temp')
    path = path.rstrip('/')
    full_path = safe_join(abs_path, path).replace("\\","/")
    zpath = zpath.rstrip('/')
    pw = False
    result = subprocess.run(" ".join([sevenz, 'e','-y','-otemp'] + ([f'-p{pw}'] if pw else []) + [ full_path,  f'"{zpath}"']), shell=True, capture_output=True, errors="replace",)
    if result.returncode != 0 or not result.stdout:
        raise Http404("File Not Found")
    return FileResponse(open(f'./temp/{zpath.split("/")[-1]}', 'rb'))
    
def enczipdown(request, path, zpath):
    if request.method == 'POST':
        pw = request.POST['pw']
        if os.path.exists('./temp'):
            shutil.rmtree('./temp')
        os.mkdir('./temp')
        path = path.rstrip('/')
        full_path = safe_join(abs_path, path).replace("\\","/")
        zpath = zpath.rstrip('/')
        result = subprocess.run(" ".join([sevenz, 'e','-y','-otemp'] + ([f'-p{pw}'] if pw else []) + [ full_path,  f'"{zpath}"']), capture_output=True, errors="replace",)
        if result.returncode != 0 or not result.stdout:
            raise Http404("File Not Found")
        return FileResponse(open(f'./temp/{zpath.split("/")[-1]}', 'rb'))
    else:
        return render(request, "zipview.html", {'path' : path , 'zpath' : zpath.split("/")[-1] , 'var' : False})
