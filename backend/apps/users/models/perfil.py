from datetime import date
from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import models
from django.db.models import Q
from apps.core.models import TimeStampedModel
from .catalogos_identidad import Sexo
from .direccion import Direccion
from .registro_fiscal import (
    PerfilDireccion,
    PerfilRegistroFiscal,
    RegistroFiscal,
    normalizar_numero_documento,
    parsear_rif_canonico,
)
from .tipo_documento import TipoDocumentoIdentidad


class Perfil(TimeStampedModel):
    """Perfil normalizado en 3FN estricta (cero columnas opcionales/dispersas como RIF o dirección).

    - El tipo de persona se deriva estrictamente de `tipo_documento.tipo_persona` (cero dependencia transitiva).
    - `tipo_documento` + `numero_documento` son valores canónicos e INMUTABLES una vez creados.
    - Los RIFs se asocian mediante `identidad.registros_fiscales` + pivote `identidad.perfil_registros_fiscales` (N:M).
    - Las direcciones se asocian mediante `identidad.direcciones` + pivote `identidad.perfil_direcciones` (N:M).
    """

    class TipoPersonaCodigo:
        NATURAL = "NATURAL"
        ORGANIZACION = "ORGANIZACION"

    TipoPersona = TipoPersonaCodigo

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil",
    )
    tipo_documento = models.ForeignKey(
        TipoDocumentoIdentidad,
        on_delete=models.PROTECT,
        related_name="perfiles",
    )
    numero_documento = models.CharField(max_length=20)
    denominacion_principal = models.CharField(max_length=150)
    denominacion_secundaria = models.CharField(max_length=150, blank=True, default="")
    fecha_nacimiento = models.DateField(null=True, blank=True)
    sexo = models.ForeignKey(
        Sexo,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="perfiles",
    )
    identidad_verificada_ocr = models.BooleanField(default=False)
    telefono = models.CharField(max_length=30, blank=True, default="")
    registros_fiscales = models.ManyToManyField(
        RegistroFiscal,
        through=PerfilRegistroFiscal,
        related_name="perfiles",
        blank=True,
    )
    direcciones = models.ManyToManyField(
        Direccion,
        through=PerfilDireccion,
        related_name="perfiles",
        blank=True,
    )

    class Meta:
        db_table = '"identidad"."perfiles"'
        constraints = [
            models.UniqueConstraint(
                fields=["tipo_documento", "numero_documento"],
                name="unique_documento_perfil",
            ),
            models.CheckConstraint(
                condition=Q(numero_documento__regex=r"^[A-Z0-9]{5,20}$"),
                name="chk_perfil_numero_doc_canonico",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.pk and not self._state.adding:
            prev = (
                Perfil.all_objects.filter(pk=self.pk)
                .values("tipo_documento_id", "numero_documento")
                .first()
            )
            if prev and (
                prev["tipo_documento_id"] != self.tipo_documento_id
                or prev["numero_documento"] != self.numero_documento
            ):
                raise PermissionDenied(
                    "El documento de identidad (tipo_documento y numero_documento) es inmutable."
                )
        else:
            cod_tipo = ""
            if self.tipo_documento_id:
                cod_tipo = (
                    self.tipo_documento.codigo
                    if hasattr(self, "tipo_documento") and self.tipo_documento
                    else TipoDocumentoIdentidad.objects.filter(pk=self.tipo_documento_id)
                    .values_list("codigo", flat=True)
                    .first()
                    or ""
                )
            limpio = normalizar_numero_documento(self.numero_documento, cod_tipo)
            if not limpio or len(limpio) < 5:
                raise ValidationError(
                    "El número de documento debe almacenarse en formato canónico sin prefijos ni guiones."
                )
            self.numero_documento = limpio
        return super().save(*args, **kwargs)

    # ── Propiedades y helpers N:M para RIF y Dirección ──────────────────────
    @property
    def registro_fiscal_principal(self) -> RegistroFiscal | None:
        if not self.pk:
            return None
        vinculo = (
            self.perfiles_registros_fiscales.filter(activo=True)
            .select_related("registro_fiscal__tipo_documento")
            .order_by("-es_principal", "-creado_en")
            .first()
        )
        return vinculo.registro_fiscal if vinculo else None

    @property
    def rif(self) -> str:
        rf = self.registro_fiscal_principal
        return rf.rif_formateado if rf else ""

    @property
    def direccion(self) -> Direccion | None:
        if not self.pk:
            return None
        vinculo = (
            self.perfiles_direcciones.filter(activo=True)
            .select_related("direccion__parroquia__municipio__estado")
            .order_by("-es_principal", "-creado_en")
            .first()
        )
        return vinculo.direccion if vinculo else None

    @property
    def direccion_id(self) -> int | None:
        d = self.direccion
        return d.id if d else None

    def asignar_rif(
        self,
        valor_rif: str,
        *,
        es_principal: bool = True,
        verificado_seniat: bool = False,
    ) -> RegistroFiscal | None:
        """Asocia un RIF normalizado al perfil mediante la tabla pivote N:M `perfil_registros_fiscales`."""
        limpio = (valor_rif or "").strip()
        if not limpio:
            self.perfiles_registros_fiscales.filter(activo=True, es_principal=True).update(
                activo=False, es_principal=False
            )
            return None

        cod_default = self.tipo_documento.codigo if self.tipo_documento_id else None
        letra, numero_9 = parsear_rif_canonico(limpio, codigo_tipo_default=cod_default)
        tipo_doc_rif = TipoDocumentoIdentidad.objects.filter(codigo=letra).first()
        if not tipo_doc_rif:
            raise ValidationError(f"No existe tipo de documento registrado para el prefijo '{letra}'.")

        registro, _ = RegistroFiscal.objects.get_or_create(
            tipo_documento=tipo_doc_rif,
            numero_rif=numero_9,
            defaults={"verificado_seniat": verificado_seniat},
        )
        if verificado_seniat and not registro.verificado_seniat:
            registro.verificado_seniat = True
            registro.save(update_fields=["verificado_seniat", "actualizado_en"])

        if es_principal:
            self.perfiles_registros_fiscales.filter(es_principal=True).exclude(
                registro_fiscal=registro
            ).update(es_principal=False)

        vinculo, created = PerfilRegistroFiscal.all_objects.get_or_create(
            perfil=self,
            registro_fiscal=registro,
            defaults={"es_principal": es_principal, "activo": True},
        )
        if not created:
            vinculo.eliminado_en = None
            vinculo.activo = True
            vinculo.es_principal = es_principal
            vinculo.save(update_fields=["eliminado_en", "activo", "es_principal", "actualizado_en"])
        return registro

    def asignar_direccion(self, direccion: Direccion, *, es_principal: bool = True) -> PerfilDireccion:
        """Asocia una dirección al perfil mediante la tabla pivote N:M `perfil_direcciones`."""
        if es_principal:
            self.perfiles_direcciones.filter(es_principal=True).exclude(
                direccion=direccion
            ).update(es_principal=False)

        vinculo, created = PerfilDireccion.all_objects.get_or_create(
            perfil=self,
            direccion=direccion,
            defaults={"es_principal": es_principal, "activo": True},
        )
        if not created:
            vinculo.eliminado_en = None
            vinculo.activo = True
            vinculo.es_principal = es_principal
            vinculo.save(update_fields=["eliminado_en", "activo", "es_principal", "actualizado_en"])
        return vinculo

    # ── Propiedades derivadas ────────────────────────────────────────────────
    @property
    def tipo_persona(self) -> str:
        return self.tipo_documento.tipo_persona.codigo

    @property
    def es_organizacion(self) -> bool:
        return self.tipo_persona == self.TipoPersonaCodigo.ORGANIZACION

    @property
    def nombres(self) -> str:
        return "" if self.es_organizacion else self.denominacion_principal

    @nombres.setter
    def nombres(self, value: str) -> None:
        self.denominacion_principal = (value or "").strip()

    @property
    def apellidos(self) -> str:
        return "" if self.es_organizacion else self.denominacion_secundaria

    @apellidos.setter
    def apellidos(self, value: str) -> None:
        self.denominacion_secundaria = (value or "").strip()

    @property
    def nombre_organizacion(self) -> str:
        return self.denominacion_principal if self.es_organizacion else ""

    @nombre_organizacion.setter
    def nombre_organizacion(self, value: str) -> None:
        self.denominacion_principal = (value or "").strip()

    @property
    def firma_personal(self) -> str:
        return self.denominacion_secundaria if self.es_organizacion else ""

    @firma_personal.setter
    def firma_personal(self, value: str) -> None:
        self.denominacion_secundaria = (value or "").strip()

    @property
    def sexo_codigo(self) -> str:
        return self.sexo.codigo if self.sexo_id and self.sexo else ""

    @property
    def nombre_mostrar(self) -> str:
        if self.es_organizacion:
            return self.denominacion_principal or self.denominacion_secundaria
        return f"{self.denominacion_principal} {self.denominacion_secundaria}".strip()

    @property
    def documento_formateado(self) -> str:
        return f"{self.tipo_documento.codigo}-{self.numero_documento}"

    @property
    def edad(self) -> int | None:
        if not self.fecha_nacimiento:
            return None
        hoy = date.today()
        return (
            hoy.year
            - self.fecha_nacimiento.year
            - ((hoy.month, hoy.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day))
        )

    @property
    def rango_edad_legal(self) -> str:
        e = self.edad
        if e is None:
            return "18+"
        if e <= 8:
            return "0-8"
        if e <= 15:
            return "9-15"
        if e <= 17:
            return "16-17"
        return "18+"

    @property
    def es_adulto_mayor(self) -> bool:
        """Ley Orgánica para la Atención y Desarrollo Integral de las Personas Adultas Mayores: F>=55, M>=60."""
        e = self.edad
        if e is None:
            return False
        if self.sexo_codigo == "F":
            return e >= 55
        return e >= 60

    def __str__(self) -> str:
        return f"{self.documento_formateado} · {self.nombre_mostrar}"
