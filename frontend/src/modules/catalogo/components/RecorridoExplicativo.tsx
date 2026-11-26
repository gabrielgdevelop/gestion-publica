"use client";

import { useEffect, useRef, useState } from "react";
import {
  CheckCircle2,
  ClipboardList,
  ListChecks,
  Lock,
  QrCode,
  ShieldCheck,
} from "lucide-react";

interface PasoRecorrido {
  numero: string;
  direccion: "left" | "right";
  etiqueta: string;
  titulo: string;
  descripcion: string;
  detalleTecnico: string;
  icono: "reglas" | "boveda" | "tracking";
  preview: {
    encabezado: string;
    estado: string;
    items: { texto: string; ok?: boolean; tag: string }[];
  };
}

const PASOS: PasoRecorrido[] = [
  {
    numero: "01",
    direccion: "left",
    etiqueta: "Sin adivinar requisitos",
    titulo: "Conoce exactamente qué te aplica en 30 segundos",
    descripcion:
      "Responde dos preguntas simples sobre tu caso real en SAIME, SAREN o SENIAT. El sistema filtra tus recaudos exactos, tiempos y aranceles antes de que muevas un solo papel.",
    detalleTecnico: "Requisitos actualizados por cada institución",
    icono: "reglas",
    preview: {
      encabezado: "SAREN · Protocolización de Título",
      estado: "4 recaudos identificados",
      items: [
        { texto: "Cédula de Identidad", ok: true, tag: "Validado SAIME" },
        { texto: "Antecedente Registral", ok: true, tag: "Validado SAREN" },
        { texto: "Título Universitario (PDF)", ok: false, tag: "Carga digital" },
      ],
    },
  },
  {
    numero: "02",
    direccion: "right",
    etiqueta: "Resguardo privado",
    titulo: "Sube tus documentos de forma segura al ente correcto",
    descripcion:
      "Se creará un código único para cada documento que adjuntes, protegiendo tu información de principio a fin. Solo tú y el funcionario asignado de esa institución podrán revisarlo.",
    detalleTecnico: "Acceso privado por institución · Respaldo con código único",
    icono: "boveda",
    preview: {
      encabezado: "Carpeta segura · EXP-2026-SAREN-8F2A",
      estado: "Protegido",
      items: [
        { texto: "Código único generado para tu archivo", ok: true, tag: "Verificado" },
        { texto: "Acceso privado solo para la institución", ok: true, tag: "Solo SAREN" },
        { texto: "Reemplazo inmediato si hay observación", ok: true, tag: "Sin reiniciar" },
      ],
    },
  },
  {
    numero: "03",
    direccion: "left",
    etiqueta: "Cero viajes perdidos",
    titulo: "Sigue cada etapa en vivo y llega a taquilla con QR pre-aprobado",
    descripcion:
      "Ves quién revisó tu expediente, cuándo cambió de estado y agendas tu cita presencial solo cuando todo está aprobado. En sede, escanean tu QR y cierran tu entrega sin repetir colas.",
    detalleTecnico: "Seguimiento en tiempo real de cada etapa",
    icono: "tracking",
    preview: {
      encabezado: "Seguimiento de tu expediente",
      estado: "Listo con QR",
      items: [
        { texto: "Revisión documental aprobada", ok: true, tag: "Funcionario SAREN" },
        { texto: "Comprobante QR habilitado", ok: true, tag: "Verificable" },
        { texto: "Cita en Registro Principal", ok: false, tag: "Siguiente paso" },
      ],
    },
  },
];

function TarjetaPaso({ paso }: { paso: PasoRecorrido }) {
  const ref = useRef<HTMLElement | null>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    if (typeof IntersectionObserver === "undefined") {
      setVisible(true);
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) {
          setVisible(true);
          observer.disconnect();
        }
      },
      { threshold: 0.18, rootMargin: "0px 0px -40px 0px" }
    );

    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const invertido = paso.direccion === "right";
  const claseDireccion = invertido ? "reveal-from-right" : "reveal-from-left";

  const Icono =
    paso.icono === "reglas"
      ? ClipboardList
      : paso.icono === "boveda"
        ? Lock
        : QrCode;

  return (
    <article
      ref={ref}
      className={`reveal-card ${claseDireccion} ${
        visible ? "is-visible" : ""
      } grid items-center gap-6 rounded-3xl border border-slate-200/90 bg-white p-6 shadow-xs transition-shadow duration-300 hover:shadow-md sm:p-8 lg:grid-cols-12`}
    >
      <div className={`space-y-3 lg:col-span-7 ${invertido ? "lg:order-2" : ""}`}>
        <div className="flex items-center gap-2.5">
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-[#0F294A] font-mono text-xs font-bold text-white">
            {paso.numero}
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-[#2563EB]">
            <Icono className="h-3.5 w-3.5" aria-hidden="true" />
            {paso.etiqueta}
          </span>
        </div>

        <h3 className="text-xl font-bold tracking-tight text-[#0F294A] sm:text-2xl">
          {paso.titulo}
        </h3>

        <p className="text-sm leading-relaxed text-slate-600 sm:text-[15px]">
          {paso.descripcion}
        </p>

        <p className="inline-flex items-center gap-1.5 pt-1 text-xs font-semibold text-emerald-700">
          <ShieldCheck className="h-4 w-4 shrink-0" aria-hidden="true" />
          {paso.detalleTecnico}
        </p>
      </div>

      {/* Mini preview operativo tipo producto */}
      <div
        className={`rounded-2xl border border-slate-200/80 bg-[#F8FAFC] p-4 sm:p-5 lg:col-span-5 ${
          invertido ? "lg:order-1" : ""
        }`}
        aria-hidden="true"
      >
        <div className="flex items-center justify-between gap-2 border-b border-slate-200/80 pb-3">
          <span className="truncate text-xs font-bold text-[#0F294A]">
            {paso.preview.encabezado}
          </span>
          <span className="shrink-0 rounded-full bg-emerald-50 px-2 py-0.5 font-mono text-[10px] font-bold text-emerald-700">
            {paso.preview.estado}
          </span>
        </div>

        <ul className="mt-3 space-y-2">
          {paso.preview.items.map((item) => (
            <li
              key={item.texto}
              className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200/70 bg-white px-3 py-2 text-xs sm:flex-nowrap"
            >
              <span className="flex min-w-0 items-center gap-2 font-medium text-slate-700">
                <CheckCircle2
                  className={`h-3.5 w-3.5 shrink-0 ${
                    item.ok ? "text-emerald-600" : "text-slate-300"
                  }`}
                />
                <span className="truncate">{item.texto}</span>
              </span>
              <span
                className={`shrink-0 whitespace-nowrap rounded-md px-2 py-0.5 text-[10px] font-semibold ${
                  item.ok
                    ? "bg-blue-50 text-[#2563EB]"
                    : "bg-slate-100 text-slate-500"
                }`}
              >
                {item.tag}
              </span>
            </li>
          ))}
        </ul>
      </div>
    </article>
  );
}

export function RecorridoExplicativo() {
  return (
    <section
      aria-labelledby="titulo-como-funciona"
      className="mx-auto max-w-6xl overflow-hidden px-4 py-14 sm:px-6 lg:px-8"
    >
      <div className="mx-auto max-w-2xl text-center">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50/70 px-3 py-1 text-xs font-semibold text-[#2563EB]">
          <ListChecks className="h-3.5 w-3.5" aria-hidden="true" />
          Recorrido guiado de principio a fin
        </span>
        <h2
          id="titulo-como-funciona"
          className="mt-3 text-2xl font-bold tracking-tight text-[#0F294A] sm:text-3xl"
        >
          Así pasa tu documentación por cada ente
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-slate-600">
          Diseñado para eliminar la incertidumbre: sabes qué necesitas, subes tus recaudos con seguridad real y solo vas a taquilla cuando tu carpeta ya está validada.
        </p>
      </div>

      <div className="mt-10 space-y-6">
        {PASOS.map((paso) => (
          <TarjetaPaso key={paso.numero} paso={paso} />
        ))}
      </div>
    </section>
  );
}
