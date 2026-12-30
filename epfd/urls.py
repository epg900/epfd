from django.conf import settings
from django.urls import path, include
from django.views.static import serve
#from django.contrib import admin
from . import views

# Same order as the routes in server.py (the catch-all must stay last).
urlpatterns = [
    path('static/<path:path>', serve, {'document_root': settings.BASE_DIR / 'epfd/static'}),
    #path('admin/', admin.site.urls),
    path('', views.index),
    path('login/', views.signin),
    path('logout/', views.signout),
    path('e/', include('epfd.encurls')),
    path('m/', include('epfd.mathurls')),
    path('del/<path:path>', views.del_item),
    path('nosh/<path:path>', views.nosh_item),
    path('qr/<path:path>', views.qrcod),
    path('qr', views.qr),
    path('qrres', views.qrres),
    path('mkdir/<path:path>', views.mkdir),
    path('uploadfiles/<path:path>', views.upload_file_path),
    path('uploadfiles', views.upload_file),
    path('uploadfiles/', views.upload_file),
    path('download_dir/<path:path>', views.dir_zip),
    path('zipview/<path:path>/download/enc/<path:zpath>', views.enczipdown),
    path('zipview/<path:path>/download/<path:zpath>', views.zipdown),
    path('zipview/<path:path>', views.zipview),
    path('<path:path>', views.dir_listing),    
]
