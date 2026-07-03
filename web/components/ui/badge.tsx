import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium transition-colors",
  {
    variants: {
      tone: {
        gray: "border-border bg-muted text-muted-foreground",
        ok: "border-ok/40 bg-ok/15 text-ok",
        warn: "border-warn/40 bg-warn/15 text-warn",
        bad: "border-bad/40 bg-bad/15 text-bad",
        accent: "border-primary/40 bg-primary/15 text-primary",
      },
    },
    defaultVariants: { tone: "gray" },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, tone, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ tone }), className)} {...props} />;
}
