from django.urls import path

from . import views

app_name = "doacoes"

urlpatterns = [
    path("", views.MinhasDoacoesView.as_view(), name="minhas"),
    path("nova/", views.DoacaoCreateView.as_view(), name="nova"),
    path("<int:pk>/", views.DoacaoDetailView.as_view(), name="detalhe"),
    path("<int:pk>/editar/", views.DoacaoUpdateView.as_view(), name="editar"),
    path("<int:pk>/excluir/", views.DoacaoDeleteView.as_view(), name="excluir"),
    path("<int:pk>/refazer/", views.RefazerDoacaoView.as_view(), name="refazer"),
]
