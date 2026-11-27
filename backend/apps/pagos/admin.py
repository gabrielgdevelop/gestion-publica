from django.contrib import admin
from .models import BancoSudeban, OrdenPago, ReportePagoMovil

admin.site.register(BancoSudeban)
admin.site.register(OrdenPago)
admin.site.register(ReportePagoMovil)
