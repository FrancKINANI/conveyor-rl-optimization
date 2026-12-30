import type { ApiErrorItem, ValidationIssue } from "../types";

interface ErrorListProps {
  errors: (ApiErrorItem | ValidationIssue)[];
  title?: string;
  variant?: "error" | "warning";
}

export function ErrorList({ errors, title, variant = "error" }: ErrorListProps) {
  if (errors.length === 0) {
    return null;
  }
  return (
    <div className={`notice notice-${variant}`} role={variant === "error" ? "alert" : "status"}>
      {title && <strong>{title}</strong>}
      <ul>
        {errors.map((issue, index) => (
          <li key={`${issue.code}-${issue.champ}-${index}`}>
            <code>{issue.code}</code> {issue.champ ? `[${issue.champ}] ` : ""}
            {issue.message}
          </li>
        ))}
      </ul>
    </div>
  );
}
