from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import render, redirect, get_object_or_404

from .forms import ContaBancariaEmpresaForm, CustoEmpresaForm, SaldoForm
from .models import PerfilEmpresa, ContaBancariaEmpresa, CustoEmpresa


def obter_empresa(usuario):
    empresa, _ = PerfilEmpresa.objects.get_or_create(
        usuario=usuario,
        defaults={"cnpj": "", "razao_social": usuario.get_full_name() or usuario.username},
    )
    return empresa


def ids_selecionados(request):
    return [i for i in request.POST.getlist("selecionados") if i.isdigit()]


# ---------- Painel ----------

@login_required
def dashboard(request):
    empresa = obter_empresa(request.user)
    contexto = {
        "empresa": empresa,
        "saldo_total": empresa.saldo_total_contas(),
        "custo_mensal": empresa.custo_mensal_total(),
        "pago_no_mes": empresa.custo_pago_no_mes(),
        "cor_caixa": empresa.cor_caixa(),
    }
    return render(request, "empresas/dashboard.html", contexto)


# ---------- Custos ----------

@login_required
def custos(request):
    empresa = obter_empresa(request.user)
    return render(request, "empresas/custos.html", {
        "custos": empresa.custos.exclude(status="pago"),
        "bancos": empresa.contas.all(),
    })


@login_required
def adicionar_custo(request):
    empresa = obter_empresa(request.user)

    if request.method == "POST":
        form = CustoEmpresaForm(request.POST)
        if form.is_valid():
            custo = form.save(commit=False)
            custo.empresa = empresa
            custo.save()
            return redirect("empresas:custos")
    else:
        form = CustoEmpresaForm()

    return render(request, "empresas/adicionar_custo.html", {"form": form})


@login_required
def custos_pagos(request):
    empresa = obter_empresa(request.user)
    lista = empresa.custos.filter(status="pago").select_related("banco_pagamento")
    return render(request, "empresas/custos_pagos.html", {"lista": lista})


@login_required
def marcar_custos_pagos_bulk(request):
    if request.method != "POST":
        return redirect("empresas:custos")

    empresa = obter_empresa(request.user)
    ids = ids_selecionados(request)
    banco_id = request.POST.get("banco", "")

    if not banco_id.isdigit():
        messages.error(request, "Selecione de qual banco saiu o dinheiro.")
        return redirect("empresas:custos")

    with transaction.atomic():
        banco = (
            ContaBancariaEmpresa.objects.select_for_update()
            .filter(pk=banco_id, empresa=empresa)
            .first()
        )
        if banco is None:
            messages.error(request, "Banco não encontrado.")
            return redirect("empresas:custos")

        alvo = empresa.custos.filter(pk__in=ids).exclude(status="pago")
        quantidade = alvo.count()
        if quantidade == 0:
            messages.info(request, "Nenhum custo pendente foi selecionado.")
            return redirect("empresas:custos")

        total = alvo.aggregate(total=Sum("valor"))["total"] or Decimal("0")
        if total > banco.saldo_atual:
            messages.error(
                request,
                f"Saldo insuficiente em {banco.banco}: tem R$ {banco.saldo_atual:.2f} "
                f"e o total a pagar é R$ {total:.2f}. Atualize o saldo ou escolha outro banco.",
            )
            return redirect("empresas:custos")

        banco.saldo_atual -= total
        banco.save(update_fields=["saldo_atual", "atualizado_em"])
        alvo.update(status="pago", banco_pagamento=banco)

    messages.success(
        request,
        f"{quantidade} custo(s) pago(s) com {banco.banco}. Novo saldo: R$ {banco.saldo_atual:.2f}.",
    )
    return redirect("empresas:custos")


@login_required
def excluir_custos_bulk(request):
    if request.method == "POST":
        CustoEmpresa.objects.filter(
            pk__in=ids_selecionados(request), empresa__usuario=request.user
        ).delete()
    return redirect("empresas:custos")

@login_required
def limpar_custos_pagos(request):
    if request.method == "POST":
        empresa = obter_empresa(request.user)
        quantidade = empresa.custos.filter(status="pago", fechado=False).update(fechado=True)
        if quantidade:
            messages.success(
                request,
                f"{quantidade} custo(s) pago(s) removido(s) do total do mês. "
                "Eles continuam no histórico de Custos Pagos.",
            )
        else:
            messages.info(request, "Não há custos pagos para limpar.")
    return redirect("empresas:dashboard")


# ---------- Bancos (Saldo total) ----------

@login_required
def bancos(request):
    empresa = obter_empresa(request.user)
    return render(request, "empresas/bancos.html", {
        "bancos": empresa.contas.all(),
        "saldo_total": empresa.saldo_total_contas(),
    })


@login_required
def adicionar_banco(request):
    empresa = obter_empresa(request.user)

    if request.method == "POST":
        form = ContaBancariaEmpresaForm(request.POST, empresa=empresa)
        if form.is_valid():
            banco = form.save(commit=False)
            banco.empresa = empresa
            banco.save()
            return redirect("empresas:bancos")
    else:
        form = ContaBancariaEmpresaForm(empresa=empresa)

    return render(request, "empresas/adicionar_banco.html", {"form": form})


@login_required
def editar_saldo_banco(request, pk):
    if request.method == "POST":
        banco = get_object_or_404(ContaBancariaEmpresa, pk=pk, empresa__usuario=request.user)
        form = SaldoForm(request.POST)
        if form.is_valid():
            banco.saldo_atual = form.cleaned_data["saldo_atual"]
            banco.save(update_fields=["saldo_atual", "atualizado_em"])
            messages.success(request, f"Saldo de {banco.banco} atualizado.")
        else:
            messages.error(request, "Valor inválido.")
    return redirect("empresas:bancos")


@login_required
def excluir_banco(request, pk):
    if request.method == "POST":
        banco = get_object_or_404(ContaBancariaEmpresa, pk=pk, empresa__usuario=request.user)
        banco.delete()
    return redirect("empresas:bancos")