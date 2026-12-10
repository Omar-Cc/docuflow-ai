import * as React from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Info, MoreHorizontal, Sparkles } from "lucide-react";
import { ApiError } from "@/api/errors";
import {
  ConfirmActionDialog,
  EmptyState,
  ErrorState,
  LoadingState,
  PageHeader,
  StatusBadge,
} from "@/components/shared";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { PROCEDURE_CODES, PUBLIC_STATES } from "@/types/contracts";

const showcaseFormSchema = z.object({
  procedureCode: z.enum(PROCEDURE_CODES),
  referenceCode: z
    .string()
    .trim()
    .min(3, "Ingresa al menos 3 caracteres de referencia sintética")
    .max(40),
  confirmSyntheticOnly: z.boolean().refine((v) => v === true, {
    message: "Debes confirmar que el formulario de demostración utiliza solo datos sintéticos",
  }),
});

type ShowcaseFormValues = z.infer<typeof showcaseFormSchema>;

export function DesignSystemPage() {
  const [confirmOpen, setConfirmOpen] = React.useState(false);
  const [formResult, setFormResult] = React.useState<string | null>(null);

  const form = useForm<ShowcaseFormValues>({
    resolver: zodResolver(showcaseFormSchema),
    defaultValues: {
      procedureCode: "DF-01",
      referenceCode: "EXP-SINT-DEMO",
      confirmSyntheticOnly: true,
    },
  });

  const sample422 = React.useMemo(
    () =>
      new ApiError({
        status: 422,
        code: "MONETARY_OVERFLOW",
        message: "El subtotal excede el límite entero de 64 bits en céntimos PEN (A06).",
        correlationId: "00000000-0000-4000-8000-000000009422",
      }),
    [],
  );

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="IMP-006 · Sistema Visual y Primitivos shadcn/ui"
        title="Design System de DocuFlow AI"
        description="Tokens semánticos, tipografía institucional (Plus Jakarta Sans, IBM Plex Sans e IBM Plex Mono), 15 componentes shadcn/ui, 11 estados públicos oficiales y patrones de estado."
        badge={<Badge variant="mock">CATÁLOGO INTERACTIVO</Badge>}
      />

      <Tabs defaultValue="tokens">
        <TabsList className="w-full justify-start overflow-x-auto">
          <TabsTrigger value="tokens">Tokens y 11 Estados</TabsTrigger>
          <TabsTrigger value="primitives">Primitivos y Formularios</TabsTrigger>
          <TabsTrigger value="states">Estados de Interfaz</TabsTrigger>
        </TabsList>

        <TabsContent value="tokens" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Paleta semántica y superficies</CardTitle>
              <CardDescription>
                Contraste alto pensado para lectura prolongada de expedientes, montos PEN y
                hallazgos deterministas.
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
              {[
                { name: "Brand 700", hex: "#0F3D5E", swatch: "bg-brand-700 text-white" },
                { name: "Sidebar Ink", hex: "#0E1D2F", swatch: "bg-sidebar text-white" },
                { name: "Accent Teal", hex: "#0D7490", swatch: "bg-[#0D7490] text-white" },
                {
                  name: "Canvas Paper",
                  hex: "#F5F6F4",
                  swatch: "bg-canvas text-ink border border-hairline",
                },
                {
                  name: "Surface Pure",
                  hex: "#FFFFFF",
                  swatch: "bg-surface text-ink border border-hairline",
                },
              ].map((token) => (
                <div key={token.name} className="overflow-hidden rounded-md border border-hairline">
                  <div
                    className={`h-14 px-3 py-2 flex items-end font-mono text-xs ${token.swatch}`}
                  >
                    {token.hex}
                  </div>
                  <div className="bg-surface px-3 py-2 text-xs font-medium text-ink">
                    {token.name}
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Los 11 estados públicos oficiales</CardTitle>
              <CardDescription>
                Cada estado combina icono semántico + etiqueta normativa + borde de contraste.
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {PUBLIC_STATES.map((state) => (
                <div
                  key={state}
                  className="flex items-center justify-between gap-2 rounded-md border border-hairline-subtle bg-surface-subtle px-3 py-2.5"
                >
                  <StatusBadge state={state} />
                  <code className="font-mono text-[11px] text-ink-muted">{state}</code>
                </div>
              ))}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="primitives" className="grid gap-6 lg:grid-cols-12">
          <Card className="lg:col-span-6">
            <CardHeader>
              <CardTitle>Botones, Badges, Tooltip, Dropdown y Dialog</CardTitle>
              <CardDescription>
                Primitivos interactivos accesibles por teclado (Radix UI + Tailwind CSS v4).
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <div className="flex flex-wrap gap-2">
                <Button>Primario</Button>
                <Button variant="secondary">Secundario</Button>
                <Button variant="outline">Contorno</Button>
                <Button variant="ghost">Sutil</Button>
                <Button variant="destructive">Destructivo</Button>
              </div>

              <Separator />

              <div className="flex flex-wrap items-center gap-2">
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button variant="outline" size="sm">
                      <Info className="size-3.5" aria-hidden="true" />
                      Probar Tooltip
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>
                    Los tooltips explican abreviaturas como ETag, D06 o RN-011 sin saturar tablas.
                  </TooltipContent>
                </Tooltip>

                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <Button variant="outline" size="sm">
                      <MoreHorizontal className="size-3.5" aria-hidden="true" />
                      Menú de acciones
                    </Button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent>
                    <DropdownMenuLabel>Acciones de expediente</DropdownMenuLabel>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem onSelect={() => setConfirmOpen(true)}>
                      Abrir diálogo de confirmación
                    </DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>

                <Button variant="outline" size="sm" onClick={() => setConfirmOpen(true)}>
                  Abrir ConfirmActionDialog
                </Button>
              </div>

              <Separator />

              <div className="space-y-2">
                <Alert variant="info">
                  <Sparkles className="size-4" aria-hidden="true" />
                  <AlertTitle>Alerta informativa</AlertTitle>
                  <AlertDescription>
                    Ejemplo de <code className="font-mono text-xs">Alert</code> +{" "}
                    <code className="font-mono text-xs">Skeleton</code> integrado.
                  </AlertDescription>
                </Alert>
                <div className="flex items-center gap-3 pt-1">
                  <Skeleton className="size-8 rounded-full" />
                  <div className="flex-1 space-y-1.5">
                    <Skeleton className="h-3 w-1/3" />
                    <Skeleton className="h-3 w-2/3" />
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="lg:col-span-6">
            <CardHeader>
              <CardTitle>Formulario React Hook Form + Zod</CardTitle>
              <CardDescription>
                Validación accesible con <code className="font-mono text-xs">Select</code>,{" "}
                <code className="font-mono text-xs">Input</code> y{" "}
                <code className="font-mono text-xs">Checkbox</code>.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Form {...form}>
                <form
                  onSubmit={form.handleSubmit((values) =>
                    setFormResult(
                      `Formulario válido: trámite ${values.procedureCode} · referencia ${values.referenceCode}`,
                    ),
                  )}
                  className="space-y-4"
                  noValidate
                >
                  <FormField
                    control={form.control}
                    name="procedureCode"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Tipo de trámite</FormLabel>
                        <Select value={field.value} onValueChange={field.onChange}>
                          <FormControl>
                            <SelectTrigger>
                              <SelectValue placeholder="Seleccionar trámite" />
                            </SelectTrigger>
                          </FormControl>
                          <SelectContent>
                            <SelectItem value="DF-01">DF-01 — Reembolso</SelectItem>
                            <SelectItem value="DF-02">DF-02 — Adquisición</SelectItem>
                          </SelectContent>
                        </Select>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name="referenceCode"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Referencia sintética</FormLabel>
                        <FormControl>
                          <Input {...field} />
                        </FormControl>
                        <FormDescription>Ejemplo controlado sin PII.</FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name="confirmSyntheticOnly"
                    render={({ field }) => (
                      <FormItem className="flex flex-row items-start gap-2.5 space-y-0 rounded-md border border-hairline p-3">
                        <FormControl>
                          <Checkbox
                            checked={field.value}
                            onCheckedChange={(checked) => field.onChange(checked === true)}
                          />
                        </FormControl>
                        <div className="space-y-1 leading-none">
                          <FormLabel>Confirmo uso exclusivo de datos sintéticos</FormLabel>
                          <FormMessage />
                        </div>
                      </FormItem>
                    )}
                  />

                  <Button type="submit">Validar formulario</Button>
                </form>
              </Form>

              {formResult ? (
                <p
                  role="status"
                  className="mt-3 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-950"
                >
                  {formResult}
                </p>
              ) : null}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="states" className="space-y-5">
          <LoadingState variant="cards" rows={4} />
          <div className="grid gap-5 lg:grid-cols-2">
            <EmptyState
              title="Estado vacío reutilizable"
              description="Se muestra cuando un listado o consulta no retorna expedientes ni documentos dentro del filtro vigente."
            />
            <ErrorState
              error={sample422}
              onRetry={() => setConfirmOpen(true)}
              retryLabel="Probar acción de recuperación"
            />
          </div>
        </TabsContent>
      </Tabs>

      <ConfirmActionDialog
        open={confirmOpen}
        onOpenChange={setConfirmOpen}
        title="Confirmar acción crítica (Ejemplo Design System)"
        description="Este diálogo reutilizable solicita confirmación explícita y muestra metadatos de concurrencia antes de ejecutar mutaciones importantes."
        metadataNote='If-Match: "v4" · Idempotency-Key: <uuid-v4>'
        confirmLabel="Entendido"
        onConfirm={() => setFormResult("Confirmación ejecutada desde ConfirmActionDialog.")}
      />
    </div>
  );
}
