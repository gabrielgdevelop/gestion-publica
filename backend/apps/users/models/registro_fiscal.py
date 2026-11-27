import re
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import models
from django.db.models import Q
from apps.core.models import TimeStampedModel
from .direccion import Direccion
from .tipo_documento import TipoDocumentoIdentidad


def normalizar_numero_documento(valor: str, codigo_tipo: str = "") -> str:
    """Devuelve el número de documento en formato canónico único (sin prefijo de letra ni guiones/puntos).

    El tipo de documento siempre vive en la FK `tipo_documento_id`, nunca incrustado en el texto.
    """
    raw = (valor or "").strip().upper()
    if not raw:
        return ""
    cod = (codigo_tipo or "").strip().upper()
    # Si el usuario pegó el prefijo tipo "V-32235546" o "V32235546", quitarlo si coincide con el tipo
    if cod in ("V", "E", "J", "G") and raw.startswith(cod):
        raw = raw[len(cod) :]
    if cod == "P":
        limpio = re.sub(r"[^A-Z0-9]", "", raw)
    else:
        limpio = re.sub(r"\D", "", raw)
    return limpio


def parsear_rif_canonico(
    valor: str,
    codigo_tipo_default: str | None = None,
) -> tuple[str, str]:
    """Normaliza cualquier entrada de RIF venezolano a `(codigo_tipo, numero_9_digitos)`.

    Ejemplos:
      - "V-20111222-7" -> ("V", "201112227")
      - "V236453894"   -> ("V", "236453894")
      - "322355463" (con default "V") -> ("V", "322355463")
      - "V-6777888-2"  -> ("V", "067778882")
    """
    raw = (valor or "").strip().upper()
    if not raw:
        raise ValidationError("El número de RIF no puede estar vacío.")

    match = re.fullmatch(r"([VEJGP])?[\s\-]*([0-9.\s\-]+)", raw)
    if not match:
        raise ValidationError(
            "Formato de RIF inválido. Usa el formato venezolano (ej. V-20111222-7 o J-12345678-9)."
        )

    letra = match.group(1) or (codigo_tipo_default or "").strip().upper()
    if letra not in ("V", "E", "J", "G", "P"):
        raise ValidationError(
            "Indica el tipo de documento del RIF (V, E, J, G o P), por ejemplo V-20111222-7."
        )

    digitos = re.sub(r"\D", "", match.group(2))
    if len(digitos) < 7 or len(digitos) > 9:
        raise ValidationError(
            "El RIF debe contener entre 7 y 9 dígitos numéricos (cuerpo + dígito verificador)."
        )

    numero_9 = digitos.zfill(9)
    return letra, numero_9


class RegistroFiscal(TimeStampedModel):
    """Registro de Información Fiscal (RIF) venezolano normalizado en 3FN e inmutable.

    - La letra (`V`, `E`, `J`, `G`, `P`) se referencia estrictamente por FK hacia `identidad.tipos_documento_identidad`.
    - `numero_rif` almacena únicamente los 9 dígitos canónicos (`^[0-9]{9}$`), sin guiones ni prefijos.
    - Los campos `tipo_documento` y `numero_rif` son inmutables una vez creados.
    """

    tipo_documento = models.ForeignKey(
        TipoDocumentoIdentidad,
        on_delete=models.PROTECT,
        related_name="registros_fiscales",
    )
    numero_rif = models.CharField(max_length=9)
    verificado_seniat = models.BooleanField(default=False)

    class Meta:
        db_table = '"identidad"."registros_fiscales"'
        constraints = [
            models.UniqueConstraint(
                fields=["tipo_documento", "numero_rif"],
                name="unique_registro_fiscal_doc_num",
            ),
            models.CheckConstraint(
                condition=Q(numero_rif__regex=r"^[0-9]{9}$"),
                name="chk_registro_fiscal_9_digitos",
            ),
        ]

    @property
    def rif_formateado(self) -> str:
        return f"{self.tipo_documento.codigo}-{self.numero_rif[:8]}-{self.numero_rif[8]}"

    def save(self, *args, **kwargs):
        if self.pk and not self._state.adding:
            prev = (
                RegistroFiscal.all_objects.filter(pk=self.pk)
                .values("tipo_documento_id", "numero_rif")
                .first()
            )
            if prev and (
                prev["tipo_documento_id"] != self.tipo_documento_id
                or prev["numero_rif"] != self.numero_rif
            ):
                raise PermissionDenied(
                    "Los valores de identificación fiscal (tipo_documento y numero_rif) son inmutables."
                )
        else:
            digitos = re.sub(r"\D", "", self.numero_rif or "")
            if len(digitos) < 7 or len(digitos) > 9:
                raise ValidationError("numero_rif debe contener exactamente 9 dígitos canónicos.")
            self.numero_rif = digitos.zfill(9)
        return super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.rif_formateado


class PerfilRegistroFiscal(TimeStampedModel):
    """Tabla pivote N:M que asocia perfiles con registros fiscales (cero nulos en identidad.perfiles)."""

    perfil = models.ForeignKey(
        "users.Perfil",
        on_delete=models.CASCADE,
        related_name="perfiles_registros_fiscales",
    )
    registro_fiscal = models.ForeignKey(
        RegistroFiscal,
        on_delete=models.PROTECT,
        related_name="perfiles_asociados",
    )
    es_principal = models.BooleanField(default=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = '"identidad"."perfil_registros_fiscales"'
        constraints = [
            models.UniqueConstraint(
                fields=["perfil", "registro_fiscal"],
                name="unique_perfil_registro_fiscal",
            ),
        ]
        indexes = [
            models.Index(fields=["perfil", "activo", "es_principal"], name="idx_perfil_rif_activo"),
        ]

    def __str__(self) -> str:
        return f"{self.perfil_id} <-> {self.registro_fiscal}"


class PerfilDireccion(TimeStampedModel):
    """Tabla pivote N:M que asocia perfiles con direcciones/ubicaciones (cero nulos en identidad.perfiles)."""

    perfil = models.ForeignKey(
        "users.Perfil",
        on_delete=models.CASCADE,
        related_name="perfiles_direcciones",
    )
    direccion = models.ForeignKey(
        Direccion,
        on_delete=models.PROTECT,
        related_name="perfiles_asociados",
    )
    es_principal = models.BooleanField(default=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = '"identidad"."perfil_direcciones"'
        constraints = [
            models.UniqueConstraint(
                fields=["perfil", "direccion"],
                name="unique_perfil_direccion",
            ),
        ]
        indexes = [
            models.Index(fields=["perfil", "activo", "es_principal"], name="idx_perfil_dir_activo"),
        ]

    def __str__(self) -> str:
        return f"{self.perfil_id} <-> {self.direccion}"
