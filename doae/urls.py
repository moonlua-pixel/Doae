from django.contrib import admin
from django.urls import include, path

from doacoes import views as doacoes_views

admin.site.site_header = "Doaê · administração"
admin.site.site_title = "Doaê"
admin.site.index_title = "Gestão de doações"

urlpatterns = [
    path("", doacoes_views.home, name="home"),
    path("pontos-de-coleta/", doacoes_views.pontos_de_coleta, name="pontos"),
    path("doacoes/", include("doacoes.urls")),
    path("conta/", include("contas.urls")),
    path("admin/", admin.site.urls),
]
