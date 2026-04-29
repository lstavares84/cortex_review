from .configuracao import carregar_configuracao
from .email import enviar_email_teste

if __name__ == "__main__":
    enviar_email_teste(carregar_configuracao())
    print("Email de teste enviado.")
