from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Envía un correo de prueba para verificar la configuración SMTP / Mailpit."

    def add_arguments(self, parser) -> None:
        parser.add_argument("destinatario", type=str, help="Correo electrónico de destino.")

    def handle(self, *args, **options) -> None:
        destino = options["destinatario"].strip()
        self.stdout.write(
            f"Enviando prueba vía {settings.EMAIL_BACKEND} ({settings.EMAIL_HOST or 'console'}:{settings.EMAIL_PORT})..."
        )
        send_mail(
            subject="Prueba de correo · TrámitesVE",
            message="Tu servidor de correos SMTP para TrámitesVE está funcionando correctamente.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[destino],
            fail_silently=False,
        )
        self.stdout.write(self.style.SUCCESS(f"Correo enviado correctamente a {destino}."))
