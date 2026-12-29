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
from urllib.parse import quote
import mimetypes
import tempfile
import hashlib
import qrcode
from django.conf import settings
from django.core.cache import cache
from django.middleware.csrf import get_token
from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse
from django.shortcuts import redirect, render
from django.utils._os import safe_join  # like os.path.join, but refuses paths outside the folder
from django.utils.http import content_disposition_header
from django.views.decorators.http import require_http_methods, require_POST, require_safe
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required

root_path = str(settings.BASE_DIR)
abs_path = os.path.join(root_path, 'all_file')
upload_path = os.path.join(root_path, 'all_file')
varlist = ['folder', 'image', 'audio', 'video', 'pdf', 'file']
sevenz = str(settings.BASE_DIR / '7-Zip/7zz') if sys.platform=='linux' else str(settings.BASE_DIR / '7-Zip/7z.exe')

inline_types = ('image/', 'audio/', 'video/', 'application/pdf', 'text/plain')

def file_response(full_path):
    ctype = mimetypes.guess_type(full_path)[0] or ''
    inline = ctype.startswith(inline_types) and ctype != 'image/svg+xml'
    return FileResponse(open(full_path, 'rb'), as_attachment=not inline)

def is_hidden(request, path):
    return (not request.user.is_superuser) and any(p.startswith('.') for p in path.split('/'))

'''
def security(view):
    @functools.wraps(view)
    def wrapper(request, *args, **kwargs):

        auth = request.META.get('HTTP_AUTHORIZATION', '').split()

        if len(auth) != 2 or auth[0].lower() != 'basic':
            return HttpResponse('Not authenticated', status=401,
                                headers={'WWW-Authenticate': 'Basic'})

        username, _, password = base64.b64decode(auth[1]).decode().partition(':')

        return view(request, *args, username=username, password=password, **kwargs)

    return wrapper
'''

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

def index(request):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    delitem = 0
    if request.user.is_superuser:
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

def signin(request):
    if request.method == 'POST':
        username=request.POST.get('username', '')
        password=request.POST.get('password', '')
        key = 'loginfail_' + hashlib.sha256(f"{request.META.get('REMOTE_ADDR', '')}|{username}".encode()).hexdigest()
        if cache.get(key, 0) >= 5:
            return render(request, 'login.html', status=429)
        user = authenticate(request, username=username, password=password)
        if user is not None :
            cache.delete(key)
            login(request , user)
            return redirect ('/')
        else:
            cache.set(key, cache.get(key, 0) + 1, 300)
            return render(request, 'login.html')
    return render(request, 'login.html')    

# Uncomment if you need this functionality (and add  path('rm/<code>/<path>', views.rm_file)  to urls.py)
'''
import pyotp, glob
@require_safe
def rm_file(request, code, path):
    otp_chk = pyotp.TOTP('')
    if otp_chk.now() == code:
        files = glob.glob(f'{abs_path}/{path}')
        for file in files:
            os.remove(file)
    return redirect("/")
'''

def signout(request):
    logout(request)
    return redirect("/")

def del_item(request, path):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    st2 = ""
    if request.user.is_superuser:
        split_text = path.split('/')
        split_text[-1] = ""
        st2 = '/'.join(split_text)
        if os.path.isdir(safe_join(abs_path, path)):
            shutil.rmtree(safe_join(abs_path, path))
        else:
            os.remove(safe_join(abs_path, path))
    return redirect(f"/{st2}")

def nosh_item(request, path):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    st2 = ""
    if request.user.is_superuser:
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
    return HttpResponse(f'''
        <!DOCTYPE html>
        <html>
        <body>
        <h2>Enter String for Qr code</h2>
        <form action="/qrres"  method="POST">
          <input type="hidden" name="csrfmiddlewaretoken" value="{get_token(request)}">
          <label for="txt">Enter your text: </label>
          <input type="text" id="txt" name="txt" value="" autofocus >
          <input type="submit" value="Generate Qr Code">
        </form>
        </body>
        </html>
    ''')

@require_POST
def qrres(request):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    img = qrcode.make(request.POST['txt'])
    buf = BytesIO()
    img.save(buf)
    return HttpResponse(buf.getvalue(), content_type='image/png')

def mkdir(request, path):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    if request.user.is_superuser:
        os.mkdir(safe_join(abs_path, path))
    return redirect(f"/{path}")

@require_POST
def upload_file_path(request, path):
    if not request.user.is_authenticated:
        return render (request,'login.html' )    
    if is_hidden(request, path) or not os.path.isdir(safe_join(abs_path, path)):
        raise Http404("File not found")
    for fi in request.FILES.getlist('file'):
        if fi.name.startswith('.'):
            raise Http404("Operation not Allowed!")      
        file_path0 = safe_join(abs_path, path)
        file_path = safe_join(file_path0, fi.name)
        try:
            f = open(file_path, "xb")
            for chunk in fi.chunks():
                f.write(chunk)
            f.close()
        except FileExistsError:
            return HttpResponse("<h2>File is Exist!</h2>")       
    return redirect(f"/{path}")

@require_POST
def upload_file(request):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    if is_hidden(request, abs_path) or not os.path.isdir(safe_join(abs_path)):
        raise Http404("File not found")
    for fi in request.FILES.getlist('file'):
        if fi.name.startswith('.'):
            raise Http404("Operation not Allowed!")
        file_path = safe_join(abs_path, fi.name)
        try:
            f = open(file_path, "xb")
            for chunk in fi.chunks():
                f.write(chunk)
            f.close()
        except FileExistsError:
            return HttpResponse("<h2>File is Exist!</h2>")       
    return redirect(f"/{path}")

def dir_zip(request, path):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    path = path.strip('/')
    full_path = safe_join(abs_path, path)
    delitem = 0
    if request.user.is_superuser:
        delitem = 1
    if os.path.isdir(full_path):
        if delitem == 1:
            tmp = tempfile.mkdtemp()
            try:
                shutil.make_archive(os.path.join(tmp, 'download'), 'zip', full_path)
                response = FileResponse(open(os.path.join(tmp, 'download.zip'), 'rb'), as_attachment=True)
            except OSError:
                shutil.rmtree(tmp, ignore_errors=True)
                raise Http404("File not found")
            response._resource_closers.append(lambda: shutil.rmtree(tmp, ignore_errors=True))
            return response
    raise Http404("File not found")


# View the files inside a .zip / .7z / .rar without downloading it. No python package is
# used: the 7-Zip program (7zz / 7z) lists the files and sends one file to stdout.

def zipview(request, path):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    path = path.strip('/')
    full_path = safe_join(abs_path, path)
    delitem = 0
    if request.user.is_superuser:
        delitem = 1
    if is_hidden(request, path) or not os.path.isfile(full_path):
        raise Http404("File not found")
    if sevenz is None:
        context["error"] = "7-Zip is not installed on the server (install 7zz or p7zip-full)."
        return render(request, "zipview.html", context, status=500)
    pw = False
    opts = ['-sccUTF-8', '-spd'] + ([f'-p{pw}'] if pw else [])
    quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        out = subprocess.run([sevenz, "l", "-slt", "-ba", "-spd", "--", full_path], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        raise Http404("File not found")
    outhtml = ztree(out).replace('{prepath}', quote(path.split('/')[-1]))
    return render(request, "zipview.html", {'output' : outhtml , 'path' : path, 'var' : True })

def dir_listing(request, path):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    path = path.rstrip('/')
    full_path = safe_join(abs_path, path)
    split_path = path.split('/')
    premission = True
    for sp in split_path:
        if sp.startswith('.'):
            premission = False
    delitem = 0
    if request.user.is_superuser:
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
            return file_response(full_path)
        else:
            raise Http404("File not found")

def zipdown(request, path, zpath):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    path = path.rstrip('/')
    if is_hidden(request, path):
        raise Http404("File Not Found")
    full_path = safe_join(abs_path, path)
    zpath = zpath.rstrip('/')
    pw = False
    tmp = tempfile.mkdtemp()
    try:
        result = subprocess.run([sevenz, 'e', '-y', '-spd', f'-o{tmp}'] + ([f'-p{pw}'] if pw else []) + ['--', full_path, zpath], stdin=subprocess.DEVNULL, capture_output=True, errors="replace", timeout=300)
        target = os.path.join(tmp, os.path.basename(zpath))
        if result.returncode != 0 or not os.path.isfile(target) or os.path.islink(target):
            raise Http404("File Not Found")
        response = file_response(target)
    except Http404:
        shutil.rmtree(tmp, ignore_errors=True)
        raise Http404("File Not Found")
    except (OSError, subprocess.SubprocessError):
        shutil.rmtree(tmp, ignore_errors=True)
        raise Http404("File Not Found")
    response._resource_closers.append(lambda: shutil.rmtree(tmp, ignore_errors=True))
    return response
    
def enczipdown(request, path, zpath):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    if is_hidden(request, path.rstrip('/')):
        raise Http404("File Not Found")
    if request.method == 'POST':
        pw = request.POST['pw']
        path = path.rstrip('/')
        full_path = safe_join(abs_path, path)
        tmp = tempfile.mkdtemp()
        try:
            result = subprocess.run([sevenz, 'e', '-y', '-spd', f'-o{tmp}'] + ([f'-p{pw}'] if pw else []) + ['--', full_path, zpath], stdin=subprocess.DEVNULL, capture_output=True, errors="replace", timeout=300)
            target = os.path.join(tmp, os.path.basename(zpath))            
            if result.returncode != 0 or not os.path.isfile(target) or os.path.islink(target):
                raise Http404("File Not Found")            
            response = file_response(target)
        except Http404:
            shutil.rmtree(tmp, ignore_errors=True)
            raise Http404("File Not Found")
        except (OSError, subprocess.SubprocessError):
            shutil.rmtree(tmp, ignore_errors=True)
            raise Http404("File Not Found")
        response._resource_closers.append(lambda: shutil.rmtree(tmp, ignore_errors=True))
        return response
    else:
        return render(request, "zipview.html", {'path' : path , 'zpath' : zpath.split("/")[-1] , 'var' : False})
