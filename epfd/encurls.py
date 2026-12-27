from django.urls import path
from . import encviews

# Same order as the routes in server.py (the catch-all must stay last).
urlpatterns = [
    path('', encviews.index),
    path('ed/', encviews.ed),
    path('enc/<str:passwd>/<str:txt>', encviews.enc),    
]

