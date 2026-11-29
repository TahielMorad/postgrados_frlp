import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { loginApi } from "../api/authApi";
import {
  AUTH_TOKEN_KEY,
  AUTH_USER_KEY,
  EVENTO_CAMBIAR_PASSWORD,
  EVENTO_SESION_EXPIRADA,
} from "../api/client";
import type { LoginResponse, Rol, UsuarioAuth } from "../api/types";

interface AuthContextType {
  usuario: UsuarioAuth | null;
  token: string | null;
  login: (email: string, pass: string) => Promise<UsuarioAuth>;
  iniciarSesion: (respuesta: LoginResponse) => void;
  /** Reemplaza los datos del usuario logueado (ej. tras cambiar la contraseña). */
  actualizarUsuario: (usuario: UsuarioAuth) => void;
  logout: () => void;
  tieneRol: (...roles: Rol[]) => boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

function leerUsuario(): UsuarioAuth | null {
  const guardado = localStorage.getItem(AUTH_USER_KEY);
  if (!guardado || !localStorage.getItem(AUTH_TOKEN_KEY)) return null;
  try {
    return JSON.parse(guardado) as UsuarioAuth;
  } catch {
    localStorage.removeItem(AUTH_USER_KEY);
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<UsuarioAuth | null>(leerUsuario);
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem(AUTH_TOKEN_KEY),
  );

  const logout = useCallback(() => {
    setUsuario(null);
    setToken(null);
    localStorage.removeItem(AUTH_USER_KEY);
    localStorage.removeItem(AUTH_TOKEN_KEY);
  }, []);

  // El cliente HTTP avisa cuando el backend responde 401 (token vencido).
  useEffect(() => {
    window.addEventListener(EVENTO_SESION_EXPIRADA, logout);
    return () => window.removeEventListener(EVENTO_SESION_EXPIRADA, logout);
  }, [logout]);

  // La sesión se guarda en localStorage, compartido por todas las pestañas.
  // Si otra pestaña inicia o cierra sesión (por ejemplo, abriendo el link de un
  // docente), esta se actualiza: si no, mostraría un usuario y mandaría el token de otro.
  useEffect(() => {
    function sincronizar(evento: StorageEvent) {
      if (
        evento.key !== null &&
        evento.key !== AUTH_TOKEN_KEY &&
        evento.key !== AUTH_USER_KEY
      ) {
        return;
      }
      setUsuario(leerUsuario());
      setToken(localStorage.getItem(AUTH_TOKEN_KEY));
    }
    window.addEventListener("storage", sincronizar);
    return () => window.removeEventListener("storage", sincronizar);
  }, []);

  const actualizarUsuario = useCallback((nuevo: UsuarioAuth) => {
    setUsuario(nuevo);
    localStorage.setItem(AUTH_USER_KEY, JSON.stringify(nuevo));
  }, []);

  // El backend exige cambiar la contraseña provisoria: se marca al usuario
  // para que ProtectedRoute lo lleve a /cambiar-password.
  useEffect(() => {
    function marcar() {
      setUsuario((actual) => {
        if (!actual || actual.debeCambiarPassword) return actual;
        const marcado = { ...actual, debeCambiarPassword: true };
        localStorage.setItem(AUTH_USER_KEY, JSON.stringify(marcado));
        return marcado;
      });
    }
    window.addEventListener(EVENTO_CAMBIAR_PASSWORD, marcar);
    return () => window.removeEventListener(EVENTO_CAMBIAR_PASSWORD, marcar);
  }, []);

  const iniciarSesion = useCallback((respuesta: LoginResponse) => {
    setUsuario(respuesta.usuario);
    setToken(respuesta.accessToken);
    localStorage.setItem(AUTH_USER_KEY, JSON.stringify(respuesta.usuario));
    localStorage.setItem(AUTH_TOKEN_KEY, respuesta.accessToken);
  }, []);

  const login = useCallback(
    async (email: string, pass: string) => {
      const respuesta = await loginApi(email, pass);
      iniciarSesion(respuesta);
      return respuesta.usuario;
    },
    [iniciarSesion],
  );

  const tieneRol = useCallback(
    (...roles: Rol[]) => Boolean(usuario && roles.includes(usuario.rol)),
    [usuario],
  );

  return (
    <AuthContext.Provider
      value={{
        usuario,
        token,
        login,
        iniciarSesion,
        actualizarUsuario,
        logout,
        tieneRol,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth debe usarse dentro de AuthProvider");
  }
  return context;
}

// eslint-disable-next-line react-refresh/only-export-components
export function rutaInicioPorRol(rol: Rol): string {
  switch (rol) {
    case "DOCENTE":
      return "/docente";
    case "CPR":
      return "/cpr/trabajos-finales";
    case "ALUMNO":
      return "/alumno/trabajo-final";
    default:
      return "/coordinador/legajos";
  }
}

export const RUTA_CAMBIAR_PASSWORD = "/cambiar-password";

/** Ruta tras el login: primero el cambio de contraseña provisoria, si hace falta. */
// eslint-disable-next-line react-refresh/only-export-components
export function rutaTrasLogin(usuario: UsuarioAuth, desde?: string): string {
  if (usuario.debeCambiarPassword) return RUTA_CAMBIAR_PASSWORD;
  return desde || rutaInicioPorRol(usuario.rol);
}
