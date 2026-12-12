import * as React from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate, useRouterState } from "@tanstack/react-router";
import { ChevronDown, Globe2, LogOut, Menu, UserCheck, X } from "lucide-react";
import { queryKeys } from "@/api/query-keys";
import { Breadcrumbs, type BreadcrumbItem } from "@/components/shared/Breadcrumbs";
import { MockModeBanner } from "@/components/shared/MockModeBanner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { getFrontendConfig } from "@/config/env";
import {
  getNavigationForRole,
  isSimulatedFeaturePath,
  NAV_SECTION_LABELS,
  type NavItem,
} from "@/config/navigation";
import { useAuth } from "@/features/identity/auth-context";
import { EvaluationWorkloadNotice } from "@/features/review/EvaluationWorkloadNotice";
import { cn } from "@/lib/utils";
import { HUMAN_ROLE_LABELS, type Expedient, type ResourceWithEtag } from "@/types/contracts";

function getInitials(displayName: string): string {
  const [first, ...rest] = displayName.trim().split(/\s+/);
  if (!first) return "DF";
  const last = rest.at(-1);
  return (last ? `${first.charAt(0)}${last.charAt(0)}` : first.slice(0, 2)).toUpperCase();
}

function DocuFlowMark() {
  return (
    <div className="flex items-center gap-3">
      <div className="flex size-9 items-center justify-center rounded-xl border border-sky-400/35 bg-gradient-to-br from-brand-600 to-brand-800 shadow-sm">
        <svg viewBox="0 0 24 24" className="size-5" fill="none" aria-hidden="true">
          <path
            d="M6 4.5H14.5L18.5 8.5V19.5H6V4.5Z"
            stroke="#F8FAFC"
            strokeWidth="1.75"
            strokeLinejoin="round"
          />
          <path d="M14.5 4.5V8.5H18.5" stroke="#38BDF8" strokeWidth="1.75" strokeLinejoin="round" />
          <path
            d="M9 12.5H15.5M9 15.75H13.5"
            stroke="#CBD5E1"
            strokeWidth="1.75"
            strokeLinecap="round"
          />
        </svg>
      </div>
      <div className="leading-tight">
        <span className="block font-display text-[15px] font-bold tracking-tight text-ink-inverse">
          DocuFlow AI
        </span>
        <span className="block font-mono text-[10px] tracking-wider uppercase text-sky-300/80">
          Document Intelligence
        </span>
      </div>
    </div>
  );
}

function buildBreadcrumbs(
  pathname: string,
  resolveExpedientLabel: (id: string) => string | null,
): BreadcrumbItem[] {
  const segments = pathname.split("/").filter(Boolean);
  const items: BreadcrumbItem[] = [{ label: "Inicio", to: "/" }];
  if (segments.length === 0) {
    return items;
  }

  const labels: Record<string, string> = {
    expedients: "Expedientes",
    new: "Nueva solicitud",
    review: "Centro de revisión",
    dashboard: "Dashboard",
    automation: "Automatización y notificaciones",
    admin: "Administración",
    assignments: "Asignaciones pendientes",
    users: "Usuarios",
    audit: "Auditoría",
    profile: "Mi perfil",
    "design-system": "Design System",
  };

  let acc = "";
  segments.forEach((seg, idx) => {
    acc += `/${seg}`;
    const isLast = idx === segments.length - 1;
    let label = labels[seg] ?? seg;
    if (segments[idx - 1] === "expedients" && seg !== "new") {
      label = resolveExpedientLabel(seg) ?? "Detalle del expediente";
    }
    items.push({
      label,
      to: isLast || seg === "admin" ? undefined : acc,
    });
  });

  return items;
}

export interface AppShellProps {
  children: React.ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [mobileNavOpen, setMobileNavOpen] = React.useState(false);
  const { actor, sessionEpoch, logout } = useAuth();
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const config = React.useMemo(() => getFrontendConfig(), []);
  const breadcrumbs = buildBreadcrumbs(pathname, (id) => {
    const cached = queryClient.getQueryData<ResourceWithEtag<Expedient>>(
      queryKeys.expedients.detail(id),
    );
    return cached?.data.code ?? null;
  });

  const role = actor?.role;
  const navItems = React.useMemo(() => (role ? getNavigationForRole(role) : []), [role]);
  const showSimulatedModuleBanner = isSimulatedFeaturePath(pathname);

  const sections: NavItem["section"][] = ["OPERACION", "ADMINISTRACION", "CUENTA"];

  const handleLogout = () => {
    setMobileNavOpen(false);
    logout();
    void navigate({ to: "/login", replace: true });
  };

  if (!actor || !role) {
    return null;
  }

  const initials = getInitials(actor.displayName);

  const renderNavLinks = (onNavigate?: () => void) => (
    <nav
      aria-label="Navegación principal"
      className="min-h-0 flex-1 space-y-8 overflow-y-auto px-4 py-7"
    >
      {sections.map((section) => {
        const items = navItems.filter((item) => item.section === section);
        if (items.length === 0) {
          return null;
        }
        return (
          <div key={section} className="space-y-1.5">
            <p className="px-3 pb-1 font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-ink-sidebar-muted/90">
              {NAV_SECTION_LABELS[section]}
            </p>
            <ul className="space-y-1.5">
              {items.map((item) => {
                const Icon = item.icon;
                const isActive =
                  item.to === "/"
                    ? pathname === "/"
                    : pathname === item.to || pathname.startsWith(`${item.to}/`);

                return (
                  <li key={item.id}>
                    <Link
                      to={item.to}
                      onClick={onNavigate}
                      aria-current={isActive ? "page" : undefined}
                      className={cn(
                        "group relative flex items-center justify-between gap-2.5 rounded-xl px-3 py-3 text-sm font-medium transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400",
                        isActive
                          ? "bg-white/10 text-white shadow-xs ring-1 ring-white/12"
                          : "text-ink-sidebar/85 hover:bg-white/[0.06] hover:text-white",
                      )}
                    >
                      <span className="flex items-center gap-2.5 min-w-0">
                        <Icon
                          className={cn(
                            "size-4 shrink-0 transition-colors",
                            isActive
                              ? "text-sky-300"
                              : "text-ink-sidebar-muted group-hover:text-sky-200",
                          )}
                          aria-hidden="true"
                        />
                        <span className="truncate">{item.label}</span>
                      </span>
                      {isActive ? (
                        <span
                          className="size-1.5 shrink-0 rounded-full bg-sky-400 shadow-[0_0_8px_rgba(56,189,248,0.85)]"
                          aria-hidden="true"
                        />
                      ) : null}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        );
      })}
    </nav>
  );

  return (
    <div key={sessionEpoch} className="df-workspace-canvas flex min-h-dvh text-ink">
      <a href="#main-content" className="skip-link">
        Saltar al contenido principal
      </a>

      {/* Desktop Persistent Sidebar */}
      <aside
        aria-label="Barra lateral de navegación"
        className="df-sidebar-gradient hidden border-r border-sidebar-border text-ink-sidebar lg:sticky lg:top-0 lg:flex lg:h-dvh lg:w-64 lg:shrink-0 lg:flex-col 2xl:w-[var(--df-sidebar-width)]"
      >
        <div className="flex h-[68px] shrink-0 items-center justify-between border-b border-sidebar-border/80 px-5">
          <Link
            to="/"
            className="focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400 rounded-md"
          >
            <DocuFlowMark />
          </Link>
        </div>

        {renderNavLinks()}

        <div className="shrink-0 border-t border-sidebar-border/80 p-4">
          <div className="rounded-xl border border-white/10 bg-white/[0.04] p-3 space-y-2.5">
            <div className="flex items-center gap-2.5 min-w-0">
              <span
                aria-hidden="true"
                className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-sky-500/20 font-display text-xs font-bold text-sky-200 ring-1 ring-sky-400/30"
              >
                {initials}
              </span>
              <div className="min-w-0">
                <p className="truncate text-xs font-semibold text-white">{actor.displayName}</p>
                <p className="truncate text-[11px] font-medium text-sky-300">
                  {HUMAN_ROLE_LABELS[role]}
                </p>
              </div>
            </div>
            <div className="flex items-center justify-between border-t border-white/10 pt-2 text-[11px] text-ink-sidebar-muted">
              <span className="inline-flex items-center gap-1">
                <Globe2 className="size-3 text-sky-400/80" aria-hidden="true" />
                Zona horaria
              </span>
              <span className="font-mono text-ink-sidebar/90">{config.timezone}</span>
            </div>
          </div>
        </div>
      </aside>

      {/* Mobile / Narrow Viewport Drawer */}
      {mobileNavOpen ? (
        <div
          className="fixed inset-0 z-50 flex lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Menú de navegación"
        >
          <div
            className="fixed inset-0 bg-slate-950/60 backdrop-blur-[2px]"
            onClick={() => setMobileNavOpen(false)}
            aria-hidden="true"
          />
          <div className="df-sidebar-gradient df-drawer-panel relative flex w-72 max-w-[85vw] flex-col text-ink-sidebar shadow-xl">
            <div className="flex h-[62px] items-center justify-between border-b border-sidebar-border px-4">
              <DocuFlowMark />
              <button
                type="button"
                aria-label="Cerrar menú de navegación"
                onClick={() => setMobileNavOpen(false)}
                className="rounded-lg p-1.5 text-ink-sidebar-muted hover:bg-white/10 hover:text-white cursor-pointer"
              >
                <X className="size-5" aria-hidden="true" />
              </button>
            </div>
            {renderNavLinks(() => setMobileNavOpen(false))}
          </div>
        </div>
      ) : null}

      {/* Main Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-[68px] items-center justify-between gap-2 border-b border-hairline/90 bg-surface/90 px-3 backdrop-blur-md sm:gap-4 sm:px-6 lg:px-9">
          <div className="flex items-center gap-3 min-w-0">
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              aria-label="Abrir menú de navegación"
              aria-expanded={mobileNavOpen}
              onClick={() => setMobileNavOpen(true)}
            >
              <Menu className="size-5" aria-hidden="true" />
            </Button>
            <div className="hidden sm:block min-w-0">
              <Breadcrumbs items={breadcrumbs} />
            </div>
            <span className="truncate font-display text-sm font-bold text-ink sm:hidden">
              DocuFlow AI
            </span>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="outline"
                  size="sm"
                  aria-label="Menú de cuenta autenticada"
                  className="h-9 gap-2 rounded-full pl-1.5 pr-3"
                >
                  <span
                    aria-hidden="true"
                    className="flex size-6 items-center justify-center rounded-full bg-brand-700 font-display text-[11px] font-bold text-white"
                  >
                    {initials}
                  </span>
                  <span className="hidden max-w-[160px] truncate font-medium sm:inline">
                    {actor.displayName}
                  </span>
                  <Badge variant="default" className="hidden sm:inline-flex text-[10px] py-0">
                    {HUMAN_ROLE_LABELS[role]}
                  </Badge>
                  <ChevronDown className="size-3.5 text-ink-muted" aria-hidden="true" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-64">
                <DropdownMenuLabel>Cuenta autenticada</DropdownMenuLabel>
                <div className="px-2.5 py-1.5 text-xs text-ink-secondary space-y-0.5">
                  <p className="font-semibold text-ink">{actor.displayName}</p>
                  <p className="text-ink-muted">Rol: {HUMAN_ROLE_LABELS[role]}</p>
                </div>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  onSelect={() => {
                    void navigate({ to: "/profile" });
                  }}
                >
                  <UserCheck className="size-4 text-ink-muted" aria-hidden="true" />
                  Ver mi perfil
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem onSelect={handleLogout}>
                  <LogOut className="size-4 text-ink-muted" aria-hidden="true" />
                  Cerrar sesión
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>

            <Button
              variant="ghost"
              size="sm"
              onClick={handleLogout}
              aria-label="Cerrar sesión"
              className="gap-1.5 text-ink-secondary hover:text-red-700 hover:bg-red-50/80"
            >
              <LogOut className="size-4" aria-hidden="true" />
              <span className="hidden md:inline">Cerrar sesión</span>
            </Button>
          </div>
        </header>

        {showSimulatedModuleBanner ? (
          <div className="border-b border-amber-200/80 bg-amber-50/50 px-4 py-2 lg:px-8">
            <MockModeBanner
              compact
              className="border-0 bg-transparent p-0"
              contextLabel="Tu sesión y perfil están autenticados con el servidor. Este módulo operativo aún muestra datos de demostración en desarrollo y no corresponde a expedientes reales de tu cuenta."
            />
          </div>
        ) : null}

        <main
          id="main-content"
          tabIndex={-1}
          className="mx-auto w-full max-w-[1440px] flex-1 px-4 pt-6 pb-12 focus:outline-none sm:px-6 lg:px-9 lg:pt-9 lg:pb-16"
        >
          {role === "EVALUADOR" ? (
            <EvaluationWorkloadNotice key={actor.id} actorId={actor.id} />
          ) : null}
          {children}
        </main>
      </div>
    </div>
  );
}
