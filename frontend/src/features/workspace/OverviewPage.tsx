import { Link } from "@tanstack/react-router";
import { ArrowRight, ClipboardCheck, FilePlus2, FileStack } from "lucide-react";
import { StatusBadge } from "@/components/shared";
import { DocumentIllustration } from "@/components/shared/DocumentIllustration";
import { Button } from "@/components/ui/button";
import { getNavigationForRole } from "@/config/navigation";
import { useAuth } from "@/features/identity/auth-context";
import { HUMAN_ROLE_LABELS, PUBLIC_STATES, type HumanRole } from "@/types/contracts";

const workspaceDescription: Record<HumanRole, string> = {
  SOLICITANTE: "Crea solicitudes y sigue el estado de tus expedientes.",
  EVALUADOR: "Consulta tus expedientes asignados y continúa la revisión documental.",
  ADMINISTRADOR: "Supervisa expedientes, asignaciones y registros de la operación.",
};

export function OverviewPage() {
  const { actor } = useAuth();
  if (!actor) {
    return null;
  }

  const role = actor.role;
  const isApplicant = role === "SOLICITANTE";
  const visibleNav = getNavigationForRole(role).filter((item) => item.to !== "/");

  return (
    <div className="space-y-9 lg:space-y-11">
      <section
        aria-labelledby="workspace-heading"
        className="df-brand-panel df-enter grid items-center gap-8 rounded-3xl px-6 py-9 text-ink-inverse sm:px-9 lg:py-10 xl:grid-cols-[minmax(0,1fr)_13rem] xl:gap-10 xl:px-10"
      >
        <div className="relative z-10 min-w-0">
          <p className="text-sm font-semibold text-brand-200">{HUMAN_ROLE_LABELS[role]}</p>
          <h1
            id="workspace-heading"
            className="mt-3 max-w-2xl text-3xl leading-tight font-bold break-words sm:text-4xl"
          >
            Bienvenido, {actor.displayName}
          </h1>
          <p className="mt-4 max-w-lg text-base leading-relaxed text-ink-sidebar">
            {workspaceDescription[role]}
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Button
              asChild
              size="lg"
              variant="outline"
              className="border-transparent text-brand-900 hover:bg-brand-50"
            >
              {isApplicant ? (
                <Link to="/expedients/new">
                  <FilePlus2 aria-hidden="true" />
                  Nueva solicitud
                </Link>
              ) : (
                <Link to="/review">
                  <ClipboardCheck aria-hidden="true" />
                  Ir a revisión
                </Link>
              )}
            </Button>
            <Button
              asChild
              size="lg"
              variant="outline"
              className="border-brand-200/35 bg-transparent text-ink-inverse hover:border-brand-200 hover:bg-brand-200/10 hover:text-ink-inverse"
            >
              <Link to="/expedients">
                <FileStack aria-hidden="true" />
                Ir a expedientes
              </Link>
            </Button>
          </div>
        </div>
        <div className="relative z-10 hidden justify-center xl:flex">
          <DocumentIllustration />
        </div>
      </section>

      <div className="df-enter df-enter-after grid items-start gap-8 xl:grid-cols-[minmax(0,1fr)_17rem] 2xl:grid-cols-[minmax(0,1fr)_19rem]">
        <section aria-labelledby="workspace-modules">
          <h2 id="workspace-modules" className="mb-5 text-xl font-semibold text-ink sm:text-2xl">
            Accesos de trabajo
          </h2>
          <ul className="grid gap-4 sm:grid-cols-2">
            {visibleNav.map(({ id, to, icon: Icon, label, description }) => (
              <li key={id} className="min-w-0">
                <Link
                  to={to}
                  className="df-module-link group flex h-full min-h-36 flex-col rounded-2xl border border-hairline bg-surface p-5 shadow-xs focus-visible:outline-ring sm:p-6"
                >
                  <span className="flex items-center justify-between gap-3">
                    <span className="grid size-10 place-items-center rounded-xl bg-brand-50 text-brand-700">
                      <Icon className="size-5" aria-hidden="true" />
                    </span>
                    <ArrowRight
                      className="size-4 shrink-0 text-brand-700 transition-transform motion-safe:group-hover:translate-x-1 motion-safe:group-focus-visible:translate-x-1"
                      aria-hidden="true"
                    />
                  </span>
                  <span className="mt-4 font-display text-base font-semibold text-ink">
                    {label}
                  </span>
                  <span className="mt-1.5 text-sm leading-relaxed text-ink-secondary">
                    {description}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>

        <section
          aria-labelledby="workspace-states"
          className="rounded-2xl border border-hairline bg-surface-subtle px-5 py-6 sm:px-6"
        >
          <h2 id="workspace-states" className="text-base font-semibold text-ink">
            Estados de los expedientes
          </h2>
          <ul className="mt-5 flex flex-wrap gap-2.5">
            {PUBLIC_STATES.map((state) => (
              <li key={state}>
                <StatusBadge state={state} />
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
