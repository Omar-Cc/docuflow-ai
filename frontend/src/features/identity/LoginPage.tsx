import * as React from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useNavigate } from "@tanstack/react-router";
import { useForm } from "react-hook-form";
import { AlertCircle, CheckCircle2, Eye, EyeOff, KeyRound, Loader2, Shield } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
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
    <div className="min-h-screen bg-canvas text-ink flex flex-col justify-center px-4 py-10">
      <a href="#login-main" className="skip-link">
        Saltar al formulario de inicio de sesión
      </a>

      <main id="login-main" tabIndex={-1} className="mx-auto w-full max-w-md space-y-6">
        <div className="flex flex-col items-center text-center space-y-3">
          <div className="flex size-11 items-center justify-center rounded-lg border border-sky-400/30 bg-brand-700 shadow-xs">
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
          <div className="space-y-1">
            <h1 className="font-display text-2xl font-bold tracking-tight text-ink">DocuFlow AI</h1>
            <p className="text-sm text-ink-secondary">
              Plataforma de gestión y revisión documental administrativa
            </p>
          </div>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <KeyRound className="size-4 text-brand-700" aria-hidden="true" />
              Iniciar sesión
            </CardTitle>
            <CardDescription>
              Ingresa con tu usuario institucional y contraseña para acceder a tu espacio de
              trabajo.
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-4">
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
              <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4" noValidate>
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
                            className="pr-10"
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

                <Button type="submit" className="w-full" disabled={isSubmitting}>
                  {isSubmitting ? (
                    <>
                      <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                      Iniciando sesión...
                    </>
                  ) : (
                    "Iniciar sesión"
                  )}
                </Button>
              </form>
            </Form>
          </CardContent>
        </Card>

        <div className="rounded-md border border-hairline bg-surface px-4 py-3 text-xs text-ink-secondary space-y-1.5">
          <p className="flex items-center gap-1.5 font-medium text-ink">
            <Shield className="size-3.5 text-brand-700 shrink-0" aria-hidden="true" />
            Política de seguridad de la sesión
          </p>
          <p className="leading-relaxed">
            Por seguridad, tu sesión tiene una duración máxima de 15 minutos y permanece únicamente
            en esta pestaña. Si recargas la página o cierras el navegador, deberás iniciar sesión
            nuevamente.
          </p>
        </div>
      </main>
    </div>
  );
}
