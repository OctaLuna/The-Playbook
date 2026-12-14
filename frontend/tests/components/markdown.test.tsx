import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Markdown } from "@/components/Markdown";

const render = (texto: string) => renderToStaticMarkup(<Markdown>{texto}</Markdown>);

describe("Markdown de las respuestas del modelo", () => {
  it("renderiza encabezados, negritas y tablas en vez de mostrar el texto crudo", () => {
    const html = render("## Título\n\n**clave**\n\n| a | b |\n|---|---|\n| 1 | 2 |");

    expect(html).toContain("<h2");
    expect(html).toContain("<strong>clave</strong>");
    expect(html).toContain("<table");
    expect(html).not.toContain("|---|");
  });

  it("no ejecuta HTML incrustado (el texto puede venir de contenido scrapeado, Art. VI)", () => {
    const html = render("hola <script>alert(1)</script> <img src=x onerror=alert(1)>");

    expect(html).not.toContain("<script");
    expect(html).not.toContain("<img");
  });
});
