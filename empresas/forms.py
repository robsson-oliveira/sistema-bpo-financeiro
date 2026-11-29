from django import forms
from .models import CustoEmpresa, ContaBancariaEmpresa


class CustoEmpresaForm(forms.ModelForm):
    class Meta:
        model = CustoEmpresa
        fields = ["descricao", "categoria", "valor", "vencimento"]
        widgets = {
            "vencimento": forms.DateInput(attrs={"type": "date"}),
        }


class ContaBancariaEmpresaForm(forms.ModelForm):
    class Meta:
        model = ContaBancariaEmpresa
        fields = ["banco", "saldo_atual"]
        labels = {"banco": "Nome do banco", "saldo_atual": "Saldo atual (R$)"}

    def __init__(self, *args, empresa=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.empresa = empresa

    def clean_banco(self):
        nome = self.cleaned_data["banco"].strip()
        ja_existe = ContaBancariaEmpresa.objects.filter(
            empresa=self.empresa, banco__iexact=nome
        ).exists()
        if ja_existe:
            raise forms.ValidationError("Você já cadastrou um banco com esse nome.")
        return nome


class SaldoForm(forms.Form):
    saldo_atual = forms.DecimalField(max_digits=14, decimal_places=2)