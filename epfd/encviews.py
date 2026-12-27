from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST, require_safe
from epfd import aes4


@require_safe
def index(request):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    return render(request,'encindex.html')

def enc(request,txt,passwd):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    enctxt = aes4.enc(txt,passwd)
    return HttpResponse(enctxt)

def ed(request):
    if not request.user.is_authenticated:
        return render (request,'login.html' )
    if request.method == 'POST':   
        encdec = request.POST['encdec']
        txt = request.POST['txt']
        passwd = request.POST['passwd'] 
        if encdec == "enc" :
            enctxt = aes4.enc(txt,passwd)
            return render(request,'encindex.html',{ 'txt' : enctxt })
        if encdec == "dec" :
            enctxt = aes4.dec(txt,passwd)
            return render(request,'encindex.html',{ 'txt' : enctxt })
    else:
        return render(request,'encindex.html')
    return HttpResponse("Not Allowed!")
