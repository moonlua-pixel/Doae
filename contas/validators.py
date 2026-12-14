import re

from django.core.exceptions import ValidationError


def somente_digitos(valor):
    return re.sub(r"\D", "", valor or "")


def validar_cpf(valor):
    """Valida um CPF pelos dígitos verificadores (aceita com ou sem máscara)."""
    cpf = somente_digitos(valor)
    if not cpf:
        return
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        raise ValidationError("Informe um CPF válido, com 11 dígitos.", code="cpf_invalido")
    for tamanho in (9, 10):
        soma = sum(int(cpf[i]) * (tamanho + 1 - i) for i in range(tamanho))
        digito = (soma * 10) % 11 % 10
        if digito != int(cpf[tamanho]):
            raise ValidationError("Informe um CPF válido, com 11 dígitos.", code="cpf_invalido")


def validar_telefone(valor):
    digitos = somente_digitos(valor)
    if digitos and len(digitos) not in (10, 11):
        raise ValidationError(
            "Informe o telefone com DDD, por exemplo (11) 98765-4321.", code="telefone_invalido"
        )
