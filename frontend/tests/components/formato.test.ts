import { describe, expect, it } from "vitest";
import { etiquetaLiga, etiquetaVersiones, nombreEquipo, resultadoLider } from "@/lib/format";

describe("nombreEquipo — la API devuelve el slug (P2 #16)", () => {
  it("convierte el slug en nombre legible", () => {
    expect(nombreEquipo("manchester-city")).toBe("Manchester City");
    expect(nombreEquipo("arsenal")).toBe("Arsenal");
  });

  it("deja en mayúsculas las siglas conocidas", () => {
    expect(nombreEquipo("ac-milan")).toBe("AC Milan");
  });
});

describe("etiquetaVersiones", () => {
  it("usa singular y plural correctos", () => {
    expect(etiquetaVersiones(1)).toBe("versión");
    expect(etiquetaVersiones(5)).toBe("versiones");
    expect(etiquetaVersiones(0)).toBe("versiones");
  });
});

describe("resultadoLider — qué resultado 1X2 se destaca", () => {
  it("devuelve el resultado más probable", () => {
    expect(resultadoLider({ home: 0.5, draw: 0.2, away: 0.3 })).toBe("home");
    expect(resultadoLider({ home: 0.2, draw: 0.45, away: 0.35 })).toBe("draw");
    expect(resultadoLider({ home: 0.1, draw: 0.2, away: 0.7 })).toBe("away");
  });

  it("no destaca ninguno si hay empate en el máximo (no inventa un favorito)", () => {
    expect(resultadoLider({ home: 0.36, draw: 0.28, away: 0.36 })).toBeNull();
  });

  it("compara lo que se muestra: 36,5% y 36,1% son ambos 36% y no hay favorito", () => {
    expect(resultadoLider({ home: 0.3647, draw: 0.2741, away: 0.3612 })).toBeNull();
  });
});

describe("etiquetaLiga", () => {
  it("convierte el identificador en el nombre de la liga", () => {
    expect(etiquetaLiga("PREMIER_LEAGUE")).toBe("Premier League");
    expect(etiquetaLiga("premier_league")).toBe("Premier League");
    expect(etiquetaLiga("serie_a")).toBe("Serie A");
    expect(etiquetaLiga("ligue_1")).toBe("Ligue 1");
    expect(etiquetaLiga("LALIGA")).toBe("LaLiga");
  });
});
