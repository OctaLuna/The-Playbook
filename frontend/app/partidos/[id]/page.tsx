"use client";

import { ExternalLink } from "lucide-react";
import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { useParams } from "next/navigation";

import { Cargando } from "@/components/estado/Cargando";
import { Error as ErrorState } from "@/components/estado/Error";
import { Vacio } from "@/components/estado/Vacio";
import { Skeleton } from "@/components/ui/skeleton";
import { Markdown } from "@/components/Markdown";
import {
  useExplanation,
  useFollowUp,
  useMatch,
  usePrediction,
} from "@/lib/api/hooks";
import { nombreEquipo, resultadoLider } from "@/lib/format";
import type { FollowUpResponse } from "@/lib/api/types";

function formatKickoff(kickoffAt: string) {
  return new Intl.DateTimeFormat("es-BO", {
    weekday: "long",
    day: "2-digit",
    month: "long",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(kickoffAt));
}

function percentage(value: number) {
  return `${Math.round(value * 100)}%`;
}

function statusLabel(status: string) {
  switch (status) {
    case "scheduled":
      return "Programado";
    case "postponed":
      return "Postergado";
    case "canceled":
      return "Cancelado";
    case "finished":
      return "Jugado";
    default:
      return status;
  }
}

export default function MatchDetailPage() {
  const params = useParams<{ id: string }>();
  const matchId = params.id;

  const matchQuery = useMatch(matchId);
  const predictionQuery = usePrediction(matchId);
  const explanationQuery = useExplanation(matchId);
  const followUp = useFollowUp(matchId);

  const [question, setQuestion] = useState("");
  const [followUpResponse, setFollowUpResponse] =
    useState<FollowUpResponse | null>(null);
  const [followUpError, setFollowUpError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [barsGrown, setBarsGrown] = useState(false);

  useEffect(() => {
    if (predictionQuery.data) {
      const frame = requestAnimationFrame(() =>
        requestAnimationFrame(() => setBarsGrown(true)),
      );
      return () => cancelAnimationFrame(frame);
    }
  }, [predictionQuery.data]);

  async function handleFollowUp(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedQuestion = question.trim();
    if (!trimmedQuestion) return;

    setIsSubmitting(true);
    setFollowUpError(null);

    try {
      const response = await followUp({ question: trimmedQuestion });
      setFollowUpResponse(response);
    } catch {
      setFollowUpError("No se pudo obtener una respuesta. Intenta nuevamente.");
    } finally {
      setIsSubmitting(false);
    }
  }

  if (matchQuery.isLoading || predictionQuery.isLoading) {
    return (
      <main className="match-detail-page min-h-[calc(100vh-76px)] px-6 py-10">
        <Cargando />
      </main>
    );
  }

  if (matchQuery.isError) {
    return (
      <main className="match-detail-page min-h-[calc(100vh-76px)] px-6 py-10">
        <ErrorState error={matchQuery.error} onRetry={() => void matchQuery.refetch()} />
      </main>
    );
  }

  if (!matchQuery.data) {
    return (
      <main className="match-detail-page min-h-[calc(100vh-76px)] px-6 py-10">
        <Vacio title="Partido no encontrado" message="No se encontró información para este partido." />
      </main>
    );
  }

  const match = matchQuery.data;
  const prediction = predictionQuery.data;

  return (
    <main className="match-detail-page min-h-[calc(100vh-76px)] px-6 py-9 pb-14">
      <Link
        href="/"
        className="mb-6 inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground transition hover:text-foreground"
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M19 12H5M12 19l-7-7 7-7" />
        </svg>
        Volver a partidos
      </Link>

      <div className="tabular mb-2 text-[13px] text-muted-foreground">
        {formatKickoff(match.kickoff_at)}
      </div>
      <div className="mb-7 flex flex-wrap items-baseline gap-5">
        <h1 className="font-display text-3xl tracking-wide sm:text-5xl">
          {nombreEquipo(match.home_team)} <span className="text-muted-foreground">contra</span> {nombreEquipo(match.away_team)}
        </h1>
        <span className="rounded-[3px] border border-[#b49a62]/60 bg-[#17352b] px-3 py-1.5 text-xs font-bold uppercase tracking-wide text-[#e8d6a7]">
          {statusLabel(match.status)}
        </span>
      </div>

      {predictionQuery.isError || !prediction ? (
        <div className="rounded border border-border p-7">
          <h2 className="font-display text-2xl tracking-wide">
            PREDICCIÓN NO DISPONIBLE
          </h2>
          <p className="mt-2 max-w-xl text-sm text-muted-foreground">
            Este partido todavía no tiene una predicción generada por el modelo.
          </p>
        </div>
      ) : (
        <div className="grid items-start gap-6 lg:grid-cols-[420px_1fr]">
          {/* Señales del modelo */}
          <div className="rise flex min-w-0 flex-col gap-6 rounded border border-border p-7 lg:sticky lg:top-6">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-xl tracking-wide">
                SEÑALES DEL MODELO
              </h2>
              <span className="rounded-full border border-[#b49a62]/40 bg-primary px-3 py-1 text-[11px] font-bold uppercase tracking-wide text-primary-foreground">
                Confianza {prediction.confidence}
              </span>
            </div>

            {prediction.low_data_warning && (
              <div role="alert" className="rounded border border-[#4a3a1e] bg-[#1a160d] p-4">
                <p className="text-[13px] font-semibold text-[#e8a33d]">
                  Datos insuficientes
                </p>
                <p className="mt-1 text-[13px] leading-relaxed text-[#e8c88d]">
                  Las probabilidades deben interpretarse con precaución.
                </p>
              </div>
            )}

            <div>
              <div className="mb-2.5 text-[11px] font-bold uppercase tracking-wide text-muted-foreground">
                Mercado 1X2
              </div>
              {(() => {
                const p1x2 = prediction.probabilities_1x2;
                const lider = resultadoLider(p1x2);
                const segmentos = [
                  { clave: "home", etiqueta: "Local", valor: p1x2.home, color: "#3f6b58" },
                  { clave: "draw", etiqueta: "Empate", valor: p1x2.draw, color: "#59635d" },
                  { clave: "away", etiqueta: "Visitante", valor: p1x2.away, color: "#2f6b73" },
                ] as const;
                return (
                  <>
                    <div
                      role="img"
                      aria-label={segmentos
                        .map((x) => `${x.etiqueta} ${percentage(x.valor)}`)
                        .join(", ")}
                      className="flex h-7 gap-0.5 overflow-hidden rounded-[3px] bg-[#141816] transition-[clip-path] duration-700 ease-[cubic-bezier(0.23,1,0.32,1)]"
                      style={{ clipPath: barsGrown ? "inset(0 0 0 0)" : "inset(0 100% 0 0)" }}
                    >
                      {segmentos.map((x) => (
                        <div
                          key={x.clave}
                          className="h-full"
                          style={{
                            width: `${x.valor * 100}%`,
                            backgroundColor: lider === x.clave ? "#b49a62" : x.color,
                          }}
                        />
                      ))}
                    </div>
                    <div className="tabular mt-3 grid grid-cols-3 gap-2">
                      {segmentos.map((x, i) => (
                        <div
                          key={x.clave}
                          className={i === 1 ? "text-center" : i === 2 ? "text-right" : ""}
                        >
                          <div className="text-[11px] uppercase tracking-wide text-muted-foreground">
                            {x.etiqueta}
                          </div>
                          <div
                            className={`font-display text-3xl leading-tight ${
                              lider === x.clave ? "text-[#d3bd88]" : "text-foreground"
                            }`}
                          >
                            {percentage(x.valor)}
                          </div>
                        </div>
                      ))}
                    </div>
                  </>
                );
              })()}
            </div>

            <div className="grid grid-cols-2 gap-3.5">
              <div className="rounded-[3px] border border-border p-3.5">
                <div className="mb-2 text-[11px] font-bold uppercase tracking-wide text-muted-foreground">
                  Más/menos de 2,5 goles
                </div>
                <div className="tabular flex justify-between">
                  <div>
                    <div className="text-[10px] text-muted-foreground">MÁS</div>
                    <div className="text-xl font-semibold">{percentage(prediction.over_under_2_5.over)}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-muted-foreground">MENOS</div>
                    <div className="text-xl font-semibold text-muted-foreground">{percentage(prediction.over_under_2_5.under)}</div>
                  </div>
                </div>
              </div>
              <div className="rounded-[3px] border border-border p-3.5">
                <div className="mb-2 text-[11px] font-bold uppercase tracking-wide text-muted-foreground">
                  Ambos marcan
                </div>
                <div className="tabular text-xl font-semibold">
                  Sí {percentage(prediction.btts.yes)}
                </div>
              </div>
            </div>

            <div className="rounded-[3px] border border-border p-3.5">
              <div className="mb-2 text-[11px] font-bold uppercase tracking-wide text-muted-foreground">
                Goles esperados (xG)
              </div>
              <div className="tabular flex gap-7">
                <div><span className="text-xs text-muted-foreground">{nombreEquipo(match.home_team)}</span> <b className="text-lg">{prediction.xg.home.toFixed(2)}</b></div>
                <div><span className="text-xs text-muted-foreground">{nombreEquipo(match.away_team)}</span> <b className="text-lg">{prediction.xg.away.toFixed(2)}</b></div>
              </div>
            </div>

            <div className="tabular border-t border-border pt-3.5 text-[11px] text-muted-foreground">
              Generado {new Intl.DateTimeFormat("es-BO", { dateStyle: "short", timeStyle: "short" }).format(new Date(prediction.generated_at))} · {prediction.model_version}
            </div>
          </div>

          {/* Analisis + evidencia + seguimiento */}
          <div className="flex min-w-0 flex-col gap-5">
            <div className="rise rounded border border-border p-7" style={{ "--i": 1 } as React.CSSProperties}>
              <h2 className="font-display mb-3.5 text-xl tracking-wide text-[#e8d6a7]">
                ANÁLISIS DEL MODELO
              </h2>

              {explanationQuery.isLoading ? (
                <div role="status" aria-live="polite" className="space-y-2.5">
                  <p className="text-sm text-muted-foreground">
                    Generando la explicación con la evidencia disponible. La primera vez puede tardar.
                  </p>
                  <Skeleton className="h-3.5 w-full" />
                  <Skeleton className="h-3.5 w-[92%]" />
                  <Skeleton className="h-3.5 w-[70%]" />
                </div>
              ) : explanationQuery.isError || !explanationQuery.data ? (
                <p className="text-sm text-muted-foreground">
                  No hay una explicación disponible para este partido todavía.
                </p>
              ) : (
                <>
                  <div className="max-w-[68ch] text-[#c8cdca]">
                    <Markdown>{explanationQuery.data.text}</Markdown>
                  </div>

                  {explanationQuery.data.evidence.length > 0 && (
                    <div className="mt-5">
                      <div className="mb-2.5 text-[11px] font-bold uppercase tracking-wide text-muted-foreground">
                        Evidencia utilizada
                      </div>
                      <ul className="flex flex-col gap-2.5">
                        {explanationQuery.data.evidence.map((item) => (
                          <li key={item.id}>
                            <a
                              href={item.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="group block rounded-[3px] border border-border p-3.5 transition-colors duration-150 hover:border-[#b49a62]/60 hover:bg-[#15231d]"
                            >
                              <span className="flex items-start justify-between gap-3 text-sm font-semibold">
                                <span className="transition-colors group-hover:text-[#e8d6a7]">{item.title}</span>
                                <ExternalLink aria-hidden="true" className="mt-0.5 size-3.5 shrink-0 text-muted-foreground transition-colors group-hover:text-[#b49a62]" />
                                <span className="sr-only">(abre en otra pestaña)</span>
                              </span>
                              <div className="tabular mt-1 text-xs text-muted-foreground">
                                {item.source} · {new Intl.DateTimeFormat("es-BO", { dateStyle: "medium" }).format(new Date(item.published_at))}
                              </div>
                            </a>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </>
              )}
            </div>

            <div className="rise rounded border border-border p-6" style={{ "--i": 2 } as React.CSSProperties}>
              <label
                htmlFor="follow-up-question"
                className="mb-2.5 block text-[11px] font-bold uppercase tracking-wide text-muted-foreground"
              >
                Preguntar al modelo
              </label>

              <form onSubmit={handleFollowUp} className="flex flex-col gap-2.5 sm:flex-row">
                <input
                  id="follow-up-question"
                  type="text"
                  value={question}
                  onChange={(event) => setQuestion(event.target.value)}
                  placeholder="¿Por qué pesa tanto la forma reciente?"
                  className="min-w-0 flex-grow rounded-[3px] border border-input bg-[#0f1310] px-3.5 py-3 text-sm text-foreground placeholder:text-[#aeb6b0]"
                />
                <button
                  type="submit"
                  disabled={isSubmitting || !question.trim()}
                  className="press rounded-[3px] bg-[#b49a62] px-5 py-3 sm:py-0 text-[13px] font-bold uppercase tracking-wide text-[#17221e] hover:bg-[#c8b175] disabled:cursor-not-allowed disabled:opacity-40"
                >
                  {isSubmitting ? "Consultando..." : "Preguntar"}
                </button>
              </form>

              {isSubmitting && (
                <p role="status" className="mt-3.5 animate-pulse text-sm text-muted-foreground">
                  Buscando evidencia y redactando la respuesta…
                </p>
              )}

              {followUpError && (
                <p role="alert" className="mt-3.5 text-sm text-[#d59b9f]">
                  {followUpError}
                </p>
              )}

              {followUpResponse && (
                <div className="mt-5 border-t border-border pt-5">
                  <p className="font-display text-lg tracking-wide">
                    {followUpResponse.question}
                  </p>
                  <div className="mt-2 text-[#c8cdca]">
                    <Markdown>{followUpResponse.answer}</Markdown>
                  </div>
                  {followUpResponse.evidence.length > 0 && (
                    <ul className="mt-3 space-y-1.5">
                      {followUpResponse.evidence.map((item) => (
                        <li key={item.id}>
                          <a
                            href={item.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-sm text-[#b49a62] underline underline-offset-4 hover:text-[#d3bd88]"
                          >
                            {item.title}
                          </a>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </main>
  );
}


