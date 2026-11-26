from html import escape

from django.conf import settings
from django.core.mail import send_mail


def construir_html_otp(codigo: str, nombre: str = "") -> str:
    saludo = f"Hola, {escape(nombre)}" if nombre.strip() else "Hola"
    codigo_espaciado = " ".join(escape(codigo))
    return f"""<!DOCTYPE html>
<html lang="es">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Código de verificación · TrámitesVE</title>
  </head>
  <body style="margin:0;padding:0;background-color:#EFF6FF;font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#0F294A;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#EFF6FF;padding:36px 16px;">
      <tr>
        <td align="center">
          <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width:540px;background-color:#FFFFFF;border-radius:24px;overflow:hidden;border:1px solid #DBEAFE;box-shadow:0 16px 40px rgba(15,41,74,0.08);">
            <!-- Cabecera azul institucional -->
            <tr>
              <td style="background:linear-gradient(135deg,#0F294A 0%,#1E3A8A 55%,#2563EB 100%);padding:30px 32px;text-align:left;">
                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">
                  <tr>
                    <td>
                      <span style="display:inline-block;background-color:rgba(255,255,255,0.14);color:#DBEAFE;font-size:11px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;padding:5px 12px;border-radius:999px;">
                        Portal Ciudadano · MINCYT
                      </span>
                      <div style="margin-top:12px;font-size:24px;font-weight:800;letter-spacing:-0.02em;color:#FFFFFF;">
                        Trámites<span style="color:#93C5FD;">VE</span>
                      </div>
                    </td>
                  </tr>
                </table>
              </td>
            </tr>

            <!-- Contenido con jerarquía clara -->
            <tr>
              <td style="padding:36px 32px 28px 32px;">
                <p style="margin:0;font-size:12px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#2563EB;">
                  Verificación de cuenta
                </p>
                <h1 style="margin:8px 0 0 0;font-size:22px;line-height:1.25;font-weight:700;color:#0F294A;">
                  {saludo}, confirma tu correo electrónico
                </h1>
                <p style="margin:12px 0 0 0;font-size:15px;line-height:1.6;color:#475569;">
                  Ingresa el siguiente código de un solo uso para activar tu cuenta y gestionar tus trámites en línea con SAIME, SAREN y SENIAT:
                </p>

                <!-- Caja principal del código -->
                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:26px 0 22px 0;">
                  <tr>
                    <td align="center" style="background-color:#EFF6FF;border:1.5px solid #BFDBFE;border-radius:18px;padding:24px 20px;">
                      <div style="font-size:11px;font-weight:700;letter-spacing:0.12em;text-transform:uppercase;color:#2563EB;margin-bottom:8px;">
                        Tu código de verificación
                      </div>
                      <div style="font-family:'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace;font-size:34px;font-weight:800;letter-spacing:0.18em;color:#0F294A;line-height:1.2;">
                        {codigo_espaciado}
                      </div>
                      <div style="margin-top:10px;font-size:12px;font-weight:500;color:#475569;">
                        Válido durante <strong style="color:#0F294A;">10 minutos</strong>
                      </div>
                    </td>
                  </tr>
                </table>

                <p style="margin:0;font-size:13px;line-height:1.6;color:#64748B;">
                  Por tu seguridad, no compartas este código con nadie. Si no solicitaste crear una cuenta en TrámitesVE, puedes ignorar este mensaje.
                </p>
              </td>
            </tr>

            <!-- Pie institucional -->
            <tr>
              <td style="background-color:#F8FAFC;border-top:1px solid #E2E8F0;padding:18px 32px;text-align:center;">
                <p style="margin:0;font-size:11px;line-height:1.5;color:#94A3B8;">
                  TrámitesVE · SAIME · SAREN · SENIAT<br />
                  Mensaje automático de verificación, por favor no responder a este correo.
                </p>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>"""


def enviar_correo_otp(email: str, codigo: str, nombre: str = "") -> None:
    saludo = f"Hola, {nombre}" if nombre.strip() else "Hola"
    texto_plano = (
        f"{saludo},\n\n"
        f"Tu código de verificación para TrámitesVE es: {codigo}\n"
        "Válido durante 10 minutos. No compartas este código con nadie.\n"
        "Si no solicitaste este registro, ignora este mensaje."
    )
    send_mail(
        subject=f"{codigo} es tu código de verificación · TrámitesVE",
        message=texto_plano,
        html_message=construir_html_otp(codigo, nombre=nombre),
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@tramites.gob.ve"),
        recipient_list=[email],
        fail_silently=False,
    )
