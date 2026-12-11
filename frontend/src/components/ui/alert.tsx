import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const alertVariants = cva(
  "relative w-full rounded-xl border border-l-4 px-4 py-3.5 text-sm shadow-xs [&>svg]:absolute [&>svg]:left-4 [&>svg]:top-4 [&>svg]:size-4 [&>svg~*]:pl-7",
  {
    variants: {
      variant: {
        default: "border-hairline border-l-brand-600 bg-surface text-ink [&>svg]:text-brand-700",
        info: "border-sky-200/90 border-l-sky-600 bg-sky-50/75 text-sky-950 [&>svg]:text-sky-700",
        success:
          "border-emerald-200/90 border-l-emerald-600 bg-emerald-50/75 text-emerald-950 [&>svg]:text-emerald-700",
        warning:
          "border-amber-300/90 border-l-amber-500 bg-amber-50/85 text-amber-950 [&>svg]:text-amber-700",
        destructive:
          "border-red-200/90 border-l-red-600 bg-red-50/85 text-red-950 [&>svg]:text-red-700",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  },
);

const Alert = React.forwardRef<
  HTMLDivElement,
  React.HTMLAttributes<HTMLDivElement> & VariantProps<typeof alertVariants>
>(({ className, variant, ...props }, ref) => (
  <div ref={ref} role="alert" className={cn(alertVariants({ variant }), className)} {...props} />
));
Alert.displayName = "Alert";

const AlertTitle = React.forwardRef<HTMLHeadingElement, React.HTMLAttributes<HTMLHeadingElement>>(
  ({ className, ...props }, ref) => (
    <h5
      ref={ref}
      className={cn("mb-1 font-display font-semibold leading-tight tracking-tight", className)}
      {...props}
    />
  ),
);
AlertTitle.displayName = "AlertTitle";

const AlertDescription = React.forwardRef<HTMLDivElement, React.HTMLAttributes<HTMLDivElement>>(
  ({ className, ...props }, ref) => (
    <div ref={ref} className={cn("text-sm leading-relaxed opacity-90", className)} {...props} />
  ),
);
AlertDescription.displayName = "AlertDescription";

export { Alert, AlertDescription, AlertTitle };
