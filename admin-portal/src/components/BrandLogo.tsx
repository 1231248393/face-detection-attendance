import clsx from "clsx";

export const BRAND_LOGO_SRC = "/brand/gne-logo.png";
export const BRAND_NAME = "GNE ATTENDANCE PAGE";

export type BrandLogoProps = {
  /** Visual scale of the mark */
  size?: "sm" | "md" | "lg";
  /** Full lockup vs icon-only (collapsed sidebar / compact header) */
  variant?: "lockup" | "mark";
  /** Stacked (login) vs compact row (header) */
  layout?: "stacked" | "inline";
  /** Horizontal alignment for stacked layout */
  align?: "center" | "start";
  className?: string;
  /** Optional product line under / beside the mark */
  productLabel?: string;
};

const lockupImgClass = {
  sm: "h-12 w-auto sm:h-14",
  md: "h-14 w-auto sm:h-16",
  lg: "h-20 w-auto sm:h-24",
} as const;

const markImgClass = {
  sm: "h-8 w-auto",
  md: "h-9 w-auto",
  lg: "h-11 w-auto",
} as const;

const textClass = {
  sm: "text-sm font-bold tracking-tight sm:text-base",
  md: "text-base font-bold tracking-tight sm:text-lg",
  lg: "text-lg font-bold tracking-tight sm:text-xl",
} as const;

/**
 * GNE ATTENDANCE PAGE brand — college mark + product name.
 */
export function BrandLogo({
  size = "md",
  variant = "lockup",
  layout = "stacked",
  align = "center",
  className,
  productLabel,
}: BrandLogoProps) {
  const isMark = variant === "mark";

  const image = (
    <img
      src={BRAND_LOGO_SRC}
      alt={BRAND_NAME}
      width={143}
      height={200}
      decoding="async"
      className={clsx(
        "shrink-0 object-contain",
        isMark ? markImgClass[size] : lockupImgClass[size],
      )}
    />
  );

  if (isMark) {
    return (
      <div className={clsx("flex shrink-0 items-center justify-center", className)}>
        {image}
      </div>
    );
  }

  if (layout === "inline") {
    return (
      <div className={clsx("flex min-w-0 items-center gap-2 sm:gap-3", className)}>
        {image}
        <div className="min-w-0">
          <p className={clsx("truncate text-text", textClass[size])}>{BRAND_NAME}</p>
          {productLabel ? (
            <p className="truncate text-xs font-medium tracking-wide text-text-muted">
              {productLabel}
            </p>
          ) : null}
        </div>
      </div>
    );
  }

  return (
    <div
      className={clsx(
        "flex min-w-0 flex-col gap-2",
        align === "start" ? "items-start text-left" : "items-center text-center",
        className,
      )}
    >
      {image}
      <p className={clsx("min-w-0 text-text", textClass[size])}>{BRAND_NAME}</p>
      {productLabel ? (
        <p className="text-xs font-medium tracking-wide text-text-muted sm:text-sm">
          {productLabel}
        </p>
      ) : null}
    </div>
  );
}
