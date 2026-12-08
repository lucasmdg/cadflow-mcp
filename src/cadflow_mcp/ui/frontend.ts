/**
 * CADFlow Studio UI v5.0 — Canonical TypeScript View Model & State Contracts
 * Pre-bundled into static/index.html so end users never need Node.js installed at runtime.
 */

export type StudioViewId =
  | "viewer"
  | "onboarding"
  | "services"
  | "modes"
  | "workflows"
  | "approvals"
  | "projects"
  | "compliance"
  | "classroom"
  | "tokens"
  | "clients"
  | "tools"
  | "field"
  | "help"
  | "marketplace";

export type VerificationTier = "verified" | "contract-tested" | "experimental";
export type ApprovalState = "borrador" | "revision" | "aprobado" | "emitido";
export type StudioLang = "es" | "en" | "gl";

export interface EcosystemService {
  id: string;
  name: string;
  family: string;
  mechanism: string;
  live_status: string;
  verification_tier: VerificationTier;
  capabilities: string[];
  doc_path: string;
}

export interface ProfessionModeCard {
  id: string;
  number: number;
  title_es: string;
  title_en: string;
  group: string;
  max_catalog_tokens: number;
  measured_tokens: number;
  rulepacks: string[];
  tools: string[];
  workflows: string[];
  prompts: string[];
}

export interface StudioAppConfig {
  defaultHost: "127.0.0.1";
  defaultPort: 8765;
  views: readonly StudioViewId[];
}

export const STUDIO_V5_CONFIG: StudioAppConfig = {
  defaultHost: "127.0.0.1",
  defaultPort: 8765,
  views: [
    "viewer",
    "onboarding",
    "services",
    "modes",
    "workflows",
    "approvals",
    "projects",
    "compliance",
    "classroom",
    "tokens",
    "clients",
    "tools",
    "field",
    "help",
    "marketplace",
  ],
};
