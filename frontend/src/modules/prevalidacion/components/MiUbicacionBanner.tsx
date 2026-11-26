"use client";

import { useState } from "react";
import { MapPin } from "lucide-react";
import { UbicacionPerfilForm } from "@/modules/auth/components/UbicacionPerfilForm";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";

interface MiUbicacionBannerProps {
  usuario: UsuarioSesion;
  onUsuarioActualizado: (usuario: UsuarioSesion) => void;
}

export function MiUbicacionBanner({ usuario, onUsuarioActualizado }: MiUbicacionBannerProps) {
  const [editarUbicacion, setEditarUbicacion] = useState(false);

  return (
    <section className="mt-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-[#0F294A]">
            <MapPin className="h-4 w-4" />
          </div>
          <div>
            <p className="text-sm font-bold text-[#0F294A]">Mi ubicación</p>
            {usuario.direccion ? (
              <p className="text-xs text-slate-600">
                {usuario.direccion.detalle}, {usuario.direccion.parroquia},{" "}
                {usuario.direccion.municipio} ({usuario.direccion.estado})
              </p>
            ) : (
              <p className="text-xs text-slate-500">
                Aún no has registrado tu ubicación. Puedes agregarla ahora o cuando un trámite la solicite.
              </p>
            )}
          </div>
        </div>
        <button
          type="button"
          onClick={() => setEditarUbicacion((v) => !v)}
          className="rounded-xl border border-slate-200 px-3.5 py-2 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
        >
          {editarUbicacion
            ? "Cerrar"
            : usuario.direccion
              ? "Actualizar ubicación"
              : "Registrar ubicación"}
        </button>
      </div>

      {editarUbicacion && (
        <div className="mt-4">
          <UbicacionPerfilForm
            titulo={usuario.direccion ? "Actualizar tu ubicación" : "Registra tu ubicación"}
            onGuardado={(u) => {
              onUsuarioActualizado(u);
              setEditarUbicacion(false);
            }}
          />
        </div>
      )}
    </section>
  );
}
