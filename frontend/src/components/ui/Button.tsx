import { ButtonHTMLAttributes, forwardRef, useState } from "react";

type Variant = "primary" | "secondary" | "ghost" | "danger";
type Size = "sm" | "md" | "lg";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
}

const variantClasses: Record<Variant, string> = {
  primary:
    "btn-primary bg-blue text-white hover:bg-navy shadow-soft disabled:bg-blue/40",
  secondary:
    "btn-secondary bg-white text-blue border border-blue/30 hover:bg-blue-pale",
  ghost: "bg-transparent text-navy hover:bg-blue-pale",
  danger: "bg-rose-600 text-white hover:bg-rose-700",
};

const sizeClasses: Record<Size, string> = {
  sm: "px-4 py-1.5 text-sm",
  md: "px-6 py-2.5 text-sm",
  lg: "px-8 py-3.5 text-base",
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ variant = "primary", size = "md", className = "", children, onClick, ...rest }, ref) => {
    const [pop, setPop] = useState(false);

    return (
      <button
        ref={ref}
        onClick={(e) => {
          setPop(true);
          setTimeout(() => setPop(false), 220);
          onClick?.(e);
        }}
        className={`
          font-body font-semibold rounded-pill transition-all duration-150
          active:scale-90 disabled:cursor-not-allowed disabled:opacity-60
          ${pop ? "animate-btn-pop" : ""}
          ${variantClasses[variant]} ${sizeClasses[size]} ${className}
        `}
        {...rest}
      >
        {children}
      </button>
    );
  }
);
Button.displayName = "Button";
