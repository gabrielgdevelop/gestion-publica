"use client";

import { AlertCircle, CheckCircle2, X } from "lucide-react";
import { useLockBodyScroll } from "@/core/hooks/useLockBodyScroll";
import { useAuthModalState } from "../hooks/useAuthModalState";
import type { UsuarioSesion } from "../types/auth.types";
import { LoginForm } from "./LoginForm";
import { RecuperarClaveForm } from "./RecuperarClaveForm";
import { RecuperarCuentaForm } from "./RecuperarCuentaForm";
import { RegistroPasoCredenciales } from "./RegistroPasoCredenciales";
import { RegistroPasoIdentidad } from "./RegistroPasoIdentidad";
import { RegistroPasoOtp } from "./RegistroPasoOtp";

interface AuthGateModalProps {
  abierto: boolean;
  onCerrar: () => void;
  onAutenticado: (usuario: UsuarioSesion) => void;
}

export function AuthGateModal({ abierto, onCerrar, onAutenticado }: AuthGateModalProps) {
  const s = useAuthModalState(abierto, onAutenticado);
  useLockBodyScroll(abierto);

  if (!abierto) return null;

  return (
    <div className="fixed inset-0 z-50 flex touch-none overscroll-none items-center justify-center bg-slate-950/50 p-3 backdrop-blur-xs sm:p-4">
      <div className="animate-modal-enter relative max-h-[90dvh] w-full max-w-md touch-pan-y overflow-y-auto overscroll-contain rounded-3xl border border-slate-200 bg-white p-5 text-left shadow-2xl sm:p-8">
        <button
          type="button"
          onClick={onCerrar}
          aria-label="Cerrar"
          className="absolute right-5 top-5 rounded-full p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
        >
          <X className="h-4 w-4" />
        </button>

        {s.error && (
          <div className="mb-5 flex items-center gap-2 rounded-xl bg-red-50 px-3.5 py-2.5 text-sm font-medium text-red-600">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{s.error}</span>
          </div>
        )}

        {s.mensajeExitoLogin && s.modo === "login" && (
          <div className="mb-5 flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm font-medium text-emerald-800">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{s.mensajeExitoLogin}</span>
          </div>
        )}

        {s.modo === "registro" ? (
          <>
            <div className="mb-6 flex gap-2 pr-8">
              {[1, 2, 3].map((n) => (
                <div
                  key={n}
                  className={`h-1.5 flex-1 rounded-full transition-all duration-300 ${
                    s.paso >= n ? "bg-[#2563EB]" : "bg-slate-100"
                  }`}
                />
              ))}
            </div>

            {s.paso === 1 && (
              <RegistroPasoCredenciales
                email={s.email}
                password={s.password}
                verPassword={s.verPassword}
                emailValido={s.emailValido}
                passwordValida={s.passwordValida}
                onEmailChange={s.setEmail}
                onPasswordChange={s.setPassword}
                onToggleVerPassword={() => s.setVerPassword((v) => !v)}
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!s.emailValido || !s.passwordValida) return;
                  s.setError(null);
                  s.setPaso(2);
                }}
              />
            )}

            {s.paso === 2 && (
              <RegistroPasoIdentidad
                tipoPersona={s.tipoPersona}
                tiposDocAplicables={s.tiposDocAplicables}
                tipoDocId={s.tipoDocId}
                numeroDoc={s.numeroDoc}
                nombres={s.nombres}
                apellidos={s.apellidos}
                nombreOrganizacion={s.nombreOrganizacion}
                firmaPersonal={s.firmaPersonal}
                fechaNacimiento={s.fechaNacimiento}
                sexo={s.sexo}
                telefono={s.telefono}
                rif={s.rif}
                enviando={s.enviando}
                valido={s.paso2Valido}
                onTipoPersonaChange={s.setTipoPersona}
                onTipoDocChange={s.setTipoDocId}
                onNumeroDocChange={s.setNumeroDoc}
                onNombresChange={s.setNombres}
                onApellidosChange={s.setApellidos}
                onNombreOrganizacionChange={s.setNombreOrganizacion}
                onFirmaPersonalChange={s.setFirmaPersonal}
                onFechaNacimientoChange={s.setFechaNacimiento}
                onSexoChange={s.setSexo}
                onTelefonoChange={s.setTelefono}
                onRifChange={s.setRif}
                onOcrVerificadoChange={s.setOcrVerificado}
                onVolver={() => s.setPaso(1)}
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (s.paso2Valido) await s.enviarCodigoRegistro(false);
                }}
              />
            )}

            {s.paso === 3 && (
              <RegistroPasoOtp
                email={s.email}
                digitos={s.digitos}
                inputsRef={s.inputsOtpRef}
                avisoReenvio={s.avisoReenvio}
                enviando={s.enviando}
                onCambioDigito={s.handleCambioDigito}
                onPegarCodigo={s.handlePegarCodigo}
                onReenviar={() => s.enviarCodigoRegistro(true)}
                onVolver={() => s.setPaso(2)}
                onSubmit={s.handlePaso3}
              />
            )}
          </>
        ) : s.modo === "recuperar_clave" ? (
          <RecuperarClaveForm
            emailInicial={s.emailLogin}
            onError={s.setError}
            onVolverLogin={(emailRec, msgExito) => {
              s.setError(null);
              if (emailRec) s.setEmailLogin(emailRec);
              if (msgExito) s.setMensajeExitoLogin(msgExito);
              s.setModo("login");
            }}
          />
        ) : s.modo === "recuperar_cuenta" ? (
          <RecuperarCuentaForm
            emailInicial={s.emailLogin}
            onError={s.setError}
            onVolverLogin={() => {
              s.setError(null);
              s.setModo("login");
            }}
            onAutenticado={onAutenticado}
          />
        ) : (
          <LoginForm
            email={s.emailLogin}
            password={s.passwordLogin}
            verPassword={s.verPassword}
            enviando={s.enviando}
            onEmailChange={s.setEmailLogin}
            onPasswordChange={s.setPasswordLogin}
            onToggleVerPassword={() => s.setVerPassword((v) => !v)}
            onSubmit={s.handleLogin}
            onRecuperarClave={() => {
              s.setError(null);
              s.setMensajeExitoLogin(null);
              s.setModo("recuperar_clave");
            }}
            onRecuperarCuenta={() => {
              s.setError(null);
              s.setMensajeExitoLogin(null);
              s.setModo("recuperar_cuenta");
            }}
          />
        )}

        <div className="mt-6 border-t border-slate-100 pt-4 text-center text-sm text-slate-500">
          {s.modo === "registro" ? (
            <>
              ¿Ya tienes cuenta?{" "}
              <button
                type="button"
                onClick={() => {
                  s.setError(null);
                  s.setModo("login");
                }}
                className="font-semibold text-[#2563EB] hover:underline"
              >
                Inicia sesión
              </button>
            </>
          ) : (
            <>
              ¿No tienes cuenta?{" "}
              <button
                type="button"
                onClick={() => {
                  s.setError(null);
                  s.setModo("registro");
                  s.setPaso(1);
                }}
                className="font-semibold text-[#2563EB] hover:underline"
              >
                Regístrate
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
