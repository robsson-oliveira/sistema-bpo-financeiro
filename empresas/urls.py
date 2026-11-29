from django.urls import path
from . import views

app_name = 'empresas'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('custos/', views.custos, name='custos'),
    path('custos/adicionar/', views.adicionar_custo, name='adicionar_custo'),
    path('custos/pagar-em-massa/', views.marcar_custos_pagos_bulk, name='marcar_custos_pagos_bulk'),
    path('custos/excluir-em-massa/', views.excluir_custos_bulk, name='excluir_custos_bulk'),
    path('custos-pagos/', views.custos_pagos, name='custos_pagos'),
    path('bancos/', views.bancos, name='bancos'),
    path('bancos/novo/', views.adicionar_banco, name='adicionar_banco'),
    path('bancos/<int:pk>/saldo/', views.editar_saldo_banco, name='editar_saldo_banco'),
    path('bancos/<int:pk>/excluir/', views.excluir_banco, name='excluir_banco'),
    path('custos/limpar-pagos/', views.limpar_custos_pagos, name='limpar_custos_pagos'),
]