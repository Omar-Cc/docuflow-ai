import {
  createRootRoute,
  createRoute,
  createRouter,
  Link,
  Outlet,
  type RouterHistory,
} from "@tanstack/react-router";
import { EmptyState, ErrorState } from "@/components/shared";
import { Button } from "@/components/ui/button";
import { AssignmentsPage } from "@/features/admin/AssignmentsPage";
import { AuditPage } from "@/features/admin/AuditPage";
import { UsersPage } from "@/features/admin/UsersPage";
import { AutomationCenterPage } from "@/features/automation/AutomationCenterPage";
import { DashboardPage } from "@/features/dashboard/DashboardPage";
import { DesignSystemPage } from "@/features/design-system/DesignSystemPage";
import { ExpedientDetailPage } from "@/features/expedients/ExpedientDetailPage";
import { ExpedientsPage } from "@/features/expedients/ExpedientsPage";
import { LoginPage } from "@/features/identity/LoginPage";
import { ProfilePage } from "@/features/identity/ProfilePage";
import { ProtectedRoute } from "@/features/identity/ProtectedRoute";
import { NewExpedientPage } from "@/features/intake/NewExpedientPage";
import { ReviewCenterPage } from "@/features/review/ReviewCenterPage";
import { OverviewPage } from "@/features/workspace/OverviewPage";
import { AppShell } from "@/layouts/AppShell";

function NotFoundView() {
  return (
    <EmptyState
      title="Ruta no encontrada (404)"
      description="La página solicitada no existe o no forma parte de los módulos habilitados de DocuFlow AI."
      action={
        <Button asChild>
          <Link to="/">Volver al inicio</Link>
        </Button>
      }
    />
  );
}

function AuthenticatedNotFoundView() {
  return (
    <ProtectedRoute>
      <AppShell>
        <NotFoundView />
      </AppShell>
    </ProtectedRoute>
  );
}

function RouteErrorView({ error }: { error: unknown }) {
  return (
    <div className="mx-auto max-w-2xl px-4 py-10">
      <ErrorState
        title="Error inesperado al renderizar la vista"
        error={error}
        message={
          error instanceof Error ? error.message : "Ocurrió un fallo de interfaz en esta vista."
        }
      />
    </div>
  );
}

const rootRoute = createRootRoute({
  component: () => <Outlet />,
  notFoundComponent: AuthenticatedNotFoundView,
  errorComponent: ({ error }) => <RouteErrorView error={error} />,
});

const loginRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/login",
  component: LoginPage,
});

const authenticatedLayoutRoute = createRoute({
  getParentRoute: () => rootRoute,
  id: "_authenticated",
  component: () => (
    <ProtectedRoute>
      <AppShell>
        <Outlet />
      </AppShell>
    </ProtectedRoute>
  ),
});

const indexRoute = createRoute({
  getParentRoute: () => authenticatedLayoutRoute,
  path: "/",
  component: OverviewPage,
});

const profileRoute = createRoute({
  getParentRoute: () => authenticatedLayoutRoute,
  path: "/profile",
  component: ProfilePage,
});

const expedientsRoute = createRoute({
  getParentRoute: () => authenticatedLayoutRoute,
  path: "/expedients",
  component: ExpedientsPage,
});

const newExpedientRoute = createRoute({
  getParentRoute: () => authenticatedLayoutRoute,
  path: "/expedients/new",
  component: NewExpedientPage,
});

const expedientDetailRoute = createRoute({
  getParentRoute: () => authenticatedLayoutRoute,
  path: "/expedients/$expedientId",
  component: function ExpedientDetailRouteComponent() {
    const { expedientId } = expedientDetailRoute.useParams();
    return <ExpedientDetailPage expedientId={expedientId} />;
  },
});

const reviewRoute = createRoute({
  getParentRoute: () => authenticatedLayoutRoute,
  path: "/review",
  component: ReviewCenterPage,
});

const dashboardRoute = createRoute({
  getParentRoute: () => authenticatedLayoutRoute,
  path: "/dashboard",
  component: DashboardPage,
});

const automationRoute = createRoute({
  getParentRoute: () => authenticatedLayoutRoute,
  path: "/automation",
  component: AutomationCenterPage,
});

const assignmentsRoute = createRoute({
  getParentRoute: () => authenticatedLayoutRoute,
  path: "/admin/assignments",
  component: AssignmentsPage,
});

const usersRoute = createRoute({
  getParentRoute: () => authenticatedLayoutRoute,
  path: "/admin/users",
  component: UsersPage,
});

const auditRoute = createRoute({
  getParentRoute: () => authenticatedLayoutRoute,
  path: "/admin/audit",
  component: AuditPage,
});

const designSystemRoute = createRoute({
  getParentRoute: () => authenticatedLayoutRoute,
  path: "/design-system",
  component: DesignSystemPage,
});

export const routeTree = rootRoute.addChildren([
  loginRoute,
  authenticatedLayoutRoute.addChildren([
    indexRoute,
    profileRoute,
    expedientsRoute,
    newExpedientRoute,
    expedientDetailRoute,
    reviewRoute,
    dashboardRoute,
    automationRoute,
    assignmentsRoute,
    usersRoute,
    auditRoute,
    designSystemRoute,
  ]),
]);

export function createAppRouter(history?: RouterHistory) {
  return createRouter({
    routeTree,
    history,
    defaultPreload: "intent",
    defaultNotFoundComponent: AuthenticatedNotFoundView,
  });
}

export const appRouter = createAppRouter();

declare module "@tanstack/react-router" {
  interface Register {
    router: typeof appRouter;
  }
}
