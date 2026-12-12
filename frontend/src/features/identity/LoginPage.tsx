import * as React from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useNavigate } from "@tanstack/react-router";
import { useForm } from "react-hook-form";
import { AlertCircle, ArrowRight, CheckCircle2, Eye, EyeOff, Loader2, Shield } from "lucide-react";
import { DocumentIllustration } from "@/components/shared/DocumentIllustration";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { canRoleAccessPath } from "@/config/navigation";
import { loginRequestSchema } from "@/schemas/contracts";
import type { LoginRequest } from "@/types/contracts";
import { getLoginErrorDisplay, type AuthErrorDisplay } from "./auth-errors";
import { useAuth } from "./auth-context";

export function LoginPage() {
  const navigate = useNavigate();
  const {
    status,
    isAuthenticated,
    sessionNotice,
    login,
    clearSessionNotice,
    consumePostLoginRedirect,
  } = useAuth();

  const [showPassword, setShowPassword] = React.useState(false);
  const [submitError, setSubmitError] = React.useState<AuthErrorDisplay | null>(null);

  const form = useForm<LoginRequest>({
    resolver: zodResolver(loginRequestSchema),
    defaultValues: {
      login: "",
      password: "",
    },
  });

  React.useEffect(() => {
    if (isAuthenticated) {
      void navigate({ to: "/", replace: true });
    }
  }, [isAuthenticated, navigate]);

  const onSubmit = async (values: LoginRequest) => {
    setSubmitError(null);
    clearSessionNotice();

    try {
      const actor = await login(values);
      const pendingPath = consumePostLoginRedirect();
      const destination =
        pendingPath && canRoleAccessPath(actor.role, pendingPath) ? pendingPath : "/";
      void navigate({ to: destination, replace: true });
    } catch (error) {
      setSubmitError(getLoginErrorDisplay(error));
    }
  };

  const isSubmitting = form.formState.isSubmitting || status === "checking";

  return (
    <div className="df-workspace-canvas grid min-h-dvh place-items-center px-4 py-8 text-ink sm:p-10">
      <a href="#login-main" className="skip-link">
        Saltar al formulario de inicio de sesión
      </a>

      <main
        id="login-main"
        tabIndex={-1}
        className="df-enter grid w-full max-w-lg overflow-hidden rounded-3xl border border-hairline bg-surface shadow-md lg:max-w-5xl lg:grid-cols-2"
      >
        <div className="df-brand-panel flex flex-col justify-between gap-6 px-6 py-7 text-ink-inverse sm:px-10 lg:gap-12 lg:p-12">
          <div className="relative z-10 flex items-center gap-3">
            <div className="grid size-11 shrink-0 place-items-center rounded-xl border border-brand-200/30 bg-brand-700/60 shadow-xs">
              <svg viewBox="0 0 24 24" className="size-6" fill="none" aria-hidden="true">
                <path
                  d="M6 4.5H14.5L18.5 8.5V19.5H6V4.5Z"
                  stroke="#F8FAFC"
                  strokeWidth="1.75"
                  strokeLinejoin="round"
                />
                <path
                  d="M14.5 4.5V8.5H18.5"
                  stroke="#38BDF8"
                  strokeWidth="1.75"
                  strokeLinejoin="round"
                />
                <path
                  d="M9 12.5H15.5M9 15.75H13.5"
                  stroke="#CBD5E1"
                  strokeWidth="1.75"
                  strokeLinecap="round"
                />
              </svg>
            </div>
            <h1 className="font-display text-lg font-bold tracking-tight">DocuFlow AI</h1>
          </div>
          <p className="relative z-10 max-w-xs font-display text-xl leading-snug font-semibold text-ink-inverse lg:text-3xl">
            Gestión y revisión de expedientes administrativos
          </p>
          <div className="relative z-10 hidden min-h-48 items-center justify-center lg:flex">
            <DocumentIllustration />
          </div>
        </div>

        <section aria-labelledby="login-heading" className="px-6 py-8 sm:p-10 lg:p-12">
          <div className="mb-8 space-y-2">
            <h2 id="login-heading" className="text-3xl font-bold tracking-tight text-ink">
              Iniciar sesión
            </h2>
            <p className="text-sm leading-relaxed text-ink-secondary">
              Accede con tu usuario institucional y contraseña.
            </p>
          </div>

          <div className="space-y-5">
            {sessionNotice ? (
              <Alert variant={sessionNotice.kind === "expired" ? "warning" : "info"}>
                {sessionNotice.kind === "expired" ? (
                  <AlertCircle className="size-4" aria-hidden="true" />
                ) : (
                  <CheckCircle2 className="size-4" aria-hidden="true" />
                )}
                <AlertTitle>
                  {sessionNotice.kind === "expired" ? "Sesión finalizada" : "Sesión cerrada"}
                </AlertTitle>
                <AlertDescription>{sessionNotice.message}</AlertDescription>
              </Alert>
            ) : null}

            {submitError ? (
              <Alert variant="destructive">
                <AlertCircle className="size-4" aria-hidden="true" />
                <AlertTitle>{submitError.title}</AlertTitle>
                <AlertDescription className="space-y-1">
                  <p>{submitError.description}</p>
                  {submitError.correlationId ? (
                    <p className="font-mono text-[11px] opacity-80">
                      Referencia: {submitError.correlationId}
                    </p>
                  ) : null}
                </AlertDescription>
              </Alert>
            ) : null}

            <Form {...form}>
              <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-5" noValidate>
                <FormField
                  control={form.control}
                  name="login"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Usuario</FormLabel>
                      <FormControl>
                        <Input
                          type="text"
                          autoComplete="username"
                          placeholder="Ingresa tu identificador de usuario"
                          disabled={isSubmitting}
                          className="h-11"
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="password"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Contraseña</FormLabel>
                      <div className="relative">
                        <FormControl>
                          <Input
                            type={showPassword ? "text" : "password"}
                            autoComplete="current-password"
                            placeholder="Ingresa tu contraseña"
                            disabled={isSubmitting}
                            className="h-11 pr-10"
                            {...field}
                          />
                        </FormControl>
                        <button
                          type="button"
                          onClick={() => setShowPassword((prev) => !prev)}
                          aria-label={showPassword ? "Ocultar contraseña" : "Mostrar contraseña"}
                          aria-pressed={showPassword}
                          disabled={isSubmitting}
                          className="absolute inset-y-0 right-0 flex items-center px-3 text-ink-muted hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-r-md cursor-pointer disabled:opacity-50"
                        >
                          {showPassword ? (
                            <EyeOff className="size-4" aria-hidden="true" />
                          ) : (
                            <Eye className="size-4" aria-hidden="true" />
                          )}
                        </button>
                      </div>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <Button type="submit" size="lg" className="mt-2 w-full" disabled={isSubmitting}>
                  {isSubmitting ? (
                    <>
                      <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                      Iniciando sesión...
                    </>
                  ) : (
                    <>
                      Iniciar sesión
                      <ArrowRight aria-hidden="true" />
                    </>
                  )}
                </Button>
              </form>
            </Form>
          </div>

          <p className="mt-8 flex items-start gap-2.5 border-t border-hairline pt-5 text-xs leading-relaxed text-ink-secondary">
            <Shield className="mt-0.5 size-4 shrink-0 text-brand-700" aria-hidden="true" />
            <span>
              Tu sesión dura hasta 15 minutos. Si recargas la página, deberás iniciar sesión otra
              vez.
            </span>
          </p>
        </section>
      </main>
    </div>
  );
}
