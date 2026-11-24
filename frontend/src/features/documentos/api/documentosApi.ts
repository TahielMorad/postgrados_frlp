import { apiBlob, apiFetch } from "../../../shared/api/client";
import type {
  DocumentoFaltante,
  DocumentoLegajo,
  EstadoLegajo,
} from "../../legajos/types/legajo";
import type { DocumentoId } from "../types/documento";

export interface SeguimientoAspirante {
  id: string;
  nombre: string;
  apellido: string;
  estado: EstadoLegajo;
  numeroSeguimiento: string | null;
  numeroLegajo: string | null;
  carrera: string | null;
  solicitaBeca: boolean;
  tituloPosgrado: string | null;
  observacion: string | null;
  editable: boolean;
  documentosRequeridos: DocumentoId[];
  documentos: DocumentoLegajo[];
  faltantes: DocumentoFaltante[];
}

export function fetchSeguimiento(
  legajoId: string,
  token: string,
  signal?: AbortSignal,
): Promise<SeguimientoAspirante> {
  return apiFetch<SeguimientoAspirante>(`/legajos/${legajoId}/seguimiento`, {
    legajoToken: token,
    signal,
  });
}

export function subirDocumento(
  legajoId: string,
  tipo: DocumentoId,
  archivo: File,
  token?: string | null,
): Promise<DocumentoLegajo> {
  const formData = new FormData();
  formData.append("tipo", tipo);
  formData.append("file", archivo);
  return apiFetch<DocumentoLegajo>(`/legajos/${legajoId}/documentos`, {
    method: "POST",
    body: formData,
    legajoToken: token,
  });
}

export function enviarARevision(
  legajoId: string,
  token: string,
  esCorreccion: boolean,
): Promise<{
  estado: EstadoLegajo;
  numeroSeguimiento: string;
  mensaje: string;
}> {
  return apiFetch(
    `/legajos/${legajoId}/${esCorreccion ? "corregir" : "enviar"}`,
    { method: "POST", legajoToken: token },
  );
}

/** Descarga el PDF por el endpoint autenticado (nunca por URL directa). */
export function descargarDocumento(
  documentoId: string,
  token?: string | null,
): Promise<Blob> {
  return apiBlob(`/documentos/${documentoId}/download`, { legajoToken: token });
}
