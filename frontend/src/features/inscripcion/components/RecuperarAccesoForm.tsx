import { useState, type FormEvent } from "react";
import { mensajeDe } from "../../../shared/api/client";
import { Button } from "../../../shared/components/Button";
import { FeedbackMessage } from "../../../shared/components/FeedbackMessage";
import { recuperarAccesoApi } from "../api/inscripcionApi";

const RE_DOCUMENTO = /^\d{7,8}$/;

type Resultado =
  { tipo: "exito"; mensaje: string } | { tipo: "error"; mensaje: string };

/** El aspirante que perdió el enlace pide uno nuevo con email + documento. */
export function RecuperarAccesoForm() {
  const [email, setEmail] = useState("");
  const [documento, setDocumento] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [resultado, setResultado] = useState<Resultado | null>(null);

  async function onSubmit(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const numeroDocumento = documento.trim();
    if (!email.trim() || !RE_DOCUMENTO.test(numeroDocumento)) {
      setResultado({
        tipo: "error",
        mensaje:
          "Ingresá el correo principal y el documento (7 u 8 dígitos, sin puntos) con los que te inscribiste.",
      });
      return;
    }
    setEnviando(true);
    setResultado(null);
    try {
      const { mensaje } = await recuperarAccesoApi(
        email.trim(),
        numeroDocumento,
      );
      setResultado({ tipo: "exito", mensaje });
    } catch (err) {
      setResultado({
        tipo: "error",
        mensaje: mensajeDe(err, "No se pudo enviar el pedido."),
      });
    } finally {
      setEnviando(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="space-y-4" noValidate>
      <div>
        <h2 className="ui-section-title">
          ¿Perdiste el enlace de tu inscripción?
        </h2>
        <p className="ui-help">
          Ingresá los datos con los que te inscribiste y te enviamos un enlace
          nuevo al correo registrado. El enlace anterior deja de funcionar.
        </p>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        <div>
          <label htmlFor="recuperarEmail" className="ui-label">
            Correo principal
          </label>
          <input
            id="recuperarEmail"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="ui-control"
          />
        </div>

        <div>
          <label htmlFor="recuperarDocumento" className="ui-label">
            Número de documento
          </label>
          <input
            id="recuperarDocumento"
            type="text"
            inputMode="numeric"
            maxLength={8}
            autoComplete="off"
            value={documento}
            onChange={(e) => setDocumento(e.target.value)}
            className="ui-control"
          />
        </div>
      </div>

      {resultado && (
        <FeedbackMessage
          role={resultado.tipo === "error" ? "alert" : "status"}
          tone={resultado.tipo === "error" ? "error" : "success"}
        >
          {resultado.mensaje}
        </FeedbackMessage>
      )}

      <div className="flex justify-end">
        <Button type="submit" variant="secondary" loading={enviando}>
          Enviarme un enlace nuevo
        </Button>
      </div>
    </form>
  );
}
