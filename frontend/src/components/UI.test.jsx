import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { EmptyState, StatusPill } from "./UI";

describe("componentes de interfaz", () => {
  it("presenta los estados con una clase normalizada", () => {
    const html = renderToStaticMarkup(<StatusPill>En desarrollo</StatusPill>);
    expect(html).toContain("status--en-desarrollo");
    expect(html).toContain("En desarrollo");
  });

  it("presenta un estado vacío en español", () => {
    const html = renderToStaticMarkup(
      <EmptyState title="Sin registros" description="Agrega el primero." />,
    );
    expect(html).toContain("Sin registros");
    expect(html).toContain("Agrega el primero.");
  });
});
