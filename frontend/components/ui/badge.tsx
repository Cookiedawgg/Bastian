import { HTMLAttributes } from "react";

import { cn } from "@/lib/utils";

const palette = {
  GREEN: "bg-success/15 text-success border-success/30",
  YELLOW: "bg-warning/15 text-warning border-warning/30",
  RED: "bg-danger/15 text-danger border-danger/30",
  LOW: "bg-success/15 text-success border-success/30",
  MEDIUM: "bg-warning/15 text-warning border-warning/30",
  HIGH: "bg-danger/15 text-danger border-danger/30",
  ALLOW: "bg-success/15 text-success border-success/30",
  WARN: "bg-warning/15 text-warning border-warning/30",
  BLOCK: "bg-danger/15 text-danger border-danger/30",
} as const;

export function Badge({ className, children, ...props }: HTMLAttributes<HTMLDivElement>) {
  const key = typeof children === "string" ? (children.toUpperCase() as keyof typeof palette) : undefined;
  return (
    <div
      className={cn(
        "inline-flex items-center rounded-full border px-3 py-1 text-xs font-semibold uppercase tracking-wide",
        key ? palette[key] : "border-white/20 bg-white/5 text-foreground",
        className,
      )}
      {...props}
    >
      {children}
    </div>
  );
}
