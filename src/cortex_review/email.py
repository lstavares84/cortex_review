from __future__ import annotations

import smtplib
from email.message import EmailMessage
from pathlib import Path

from .configuracao import Configuracao


def enviar_relatorio(configuracao: Configuracao, caminho_relatorio: Path, assunto: str) -> None:
    if not configuracao.envio_email_ativado:
        return

    obrigatorios = [
        configuracao.servidor_smtp, configuracao.porta_smtp, configuracao.usuario_email,
        configuracao.senha_app_email, configuracao.email_remetente, configuracao.email_destinatario,
    ]
    if not all(obrigatorios):
        raise RuntimeError("Configuração de email incompleta. Verifique o arquivo .env.")

    mensagem = EmailMessage()
    mensagem["Subject"] = assunto
    mensagem["From"] = configuracao.email_remetente
    mensagem["To"] = configuracao.email_destinatario
    mensagem.set_content("Segue em anexo o relatório do Cortex Review.\n")
    dados = caminho_relatorio.read_bytes()
    mensagem.add_attachment(dados, maintype="text", subtype="plain", filename=caminho_relatorio.name)

    with smtplib.SMTP_SSL(
        configuracao.servidor_smtp,
        configuracao.porta_smtp,
        timeout=configuracao.timeout_smtp,
    ) as smtp:
        smtp.login(configuracao.usuario_email, configuracao.senha_app_email)
        smtp.send_message(mensagem)


def enviar_email_teste(configuracao: Configuracao) -> None:
    mensagem = EmailMessage()
    mensagem["Subject"] = "Teste do Cortex Review"
    mensagem["From"] = configuracao.email_remetente
    mensagem["To"] = configuracao.email_destinatario
    mensagem.set_content("Teste de envio do Cortex Review realizado com sucesso.")
    with smtplib.SMTP_SSL(
        configuracao.servidor_smtp,
        configuracao.porta_smtp,
        timeout=configuracao.timeout_smtp,
    ) as smtp:
        smtp.login(configuracao.usuario_email, configuracao.senha_app_email)
        smtp.send_message(mensagem)
