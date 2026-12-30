from django.urls import path

from . import mathview

urlpatterns = [
    path("", mathview.index, name="math_index"),
    path("api/", mathview.calculate, name="math_api"),
]
