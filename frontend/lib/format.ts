const SIGLAS = new Set(["ac", "as", "fc", "cf", "psg", "rb", "vfb", "vfl", "tsg"]);

/** La API devuelve `Equipo.nombre` como slug (P2 #16); aquí se muestra como nombre legible. */
export function nombreEquipo(slug: string): string {
  return slug
    .split("-")
    .filter(Boolean)
    .map((parte) =>
      SIGLAS.has(parte) ? parte.toUpperCase() : parte.charAt(0).toUpperCase() + parte.slice(1),
    )
    .join(" ");
}

export function etiquetaVersiones(cantidad: number): string {
  return cantidad === 1 ? "versión" : "versiones";
}

type Probabilidades1x2 = { home: number; draw: number; away: number };

/**
 * Resultado 1X2 más probable, comparando los porcentajes ya redondeados que ve el usuario.
 * Si dos empatan en el máximo (36% y 36%) no destaca ninguno: no inventa un favorito invisible.
 */
export function resultadoLider(p: Probabilidades1x2): keyof Probabilidades1x2 | null {
  const entradas = Object.entries(p).map(([clave, valor]) => [clave, Math.round(valor * 100)]) as [
    keyof Probabilidades1x2,
    number,
  ][];
  const maximo = Math.max(...entradas.map(([, valor]) => valor));
  const lideres = entradas.filter(([, valor]) => valor === maximo);
  return lideres.length === 1 ? lideres[0][0] : null;
}

const LIGAS: Record<string, string> = {
  premier_league: "Premier League",
  laliga: "LaLiga",
  serie_a: "Serie A",
  bundesliga: "Bundesliga",
  ligue_1: "Ligue 1",
};

export function etiquetaLiga(liga: string): string {
  const clave = liga.toLowerCase();
  return LIGAS[clave] ?? clave.split("_").map((p) => p.charAt(0).toUpperCase() + p.slice(1)).join(" ");
}
