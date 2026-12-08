"""Trilingual Localization Catalog (Español default, English, Galego) for CLI, Reports, Mentor, and Studio UI."""

from __future__ import annotations

from typing import Literal

SupportedLang = Literal["es", "en", "gl"]

CATALOGS: dict[SupportedLang, dict[str, str]] = {
    "es": {
        "app.title": "CADFlow Studio OS",
        "app.tagline": "Plataforma universal MCP de CAD, BIM, GIS, 3D y automatización técnica",
        "disclaimer.short": (
            "Ayuda técnica automatizada: la validación final, firma y responsabilidad legal corresponden al técnico competente."
        ),
        "tier.verified": "Verificado E2E",
        "tier.contract-tested": "Contrato probado",
        "tier.experimental": "Experimental",
        "mentor.layer0": "Hay {count} entidades dibujadas en la capa '0'. Clasifícalas según ISO 13567 ({suggestion}).",
        "mentor.open_poly": "Se detectaron {count} polilíneas de contorno abiertas. Usa CERRAR/CLOSE para garantizar áreas exactas.",
        "mentor.text_overlap": "Se detectaron {count} posibles colisiones de texto que dificultan la lectura impresa (ISO 128).",
        "mentor.clean": "Plano conforme a buenas prácticas gráficas sin anomalías estructurales detectadas.",
        "prof.similarity_notice": "AVISO FORENSE: Coincidencia geométrica del {score}%. Constituye un indicio estadístico, nunca un veredicto automático; requiere revisión docente.",
        "ui.nav.onboarding": "Inicio rápido",
        "ui.nav.viewer": "Visor 2D/3D",
        "ui.nav.services": "Matriz de servicios",
        "ui.nav.modes": "Modos por profesión",
        "ui.nav.workflows": "Workflows visuales",
        "ui.nav.approvals": "Bandeja de firmas",
        "ui.nav.projects": "Estudio y facturación",
        "ui.nav.compliance": "Calidad y normativa",
        "ui.nav.classroom": "Aula y corrección",
        "ui.nav.tokens": "Ahorro de tokens",
        "ui.nav.clients": "Configurador MCP",
        "ui.nav.tools": "Catálogo de tools",
        "ui.nav.field": "Modo Obra PWA",
        "ui.nav.help": "Doctor y ayuda",
        "ui.nav.marketplace": "Marketplace local",
    },
    "en": {
        "app.title": "CADFlow Studio OS",
        "app.tagline": "Universal MCP platform for CAD, BIM, GIS, 3D, and technical studio automation",
        "disclaimer.short": (
            "Automated technical aid: final review, professional seal, and legal liability rest solely with the licensed engineer/architect."
        ),
        "tier.verified": "Verified E2E",
        "tier.contract-tested": "Contract-tested",
        "tier.experimental": "Experimental",
        "mentor.layer0": "Found {count} entities on layer '0'. Assign them to ISO 13567 layers ({suggestion}).",
        "mentor.open_poly": "Detected {count} unclosed boundary polylines. Close loops to ensure valid area takeoffs.",
        "mentor.text_overlap": "Detected {count} potential text collisions impacting plot legibility (ISO 128).",
        "mentor.clean": "Drawing complies with technical drafting best practices with zero structural anomalies.",
        "prof.similarity_notice": "FORENSIC NOTICE: {score}% geometric similarity index. Statistical indicator only, not an automated verdict; human review required.",
        "ui.nav.onboarding": "Quick Start",
        "ui.nav.viewer": "2D/3D Viewer",
        "ui.nav.services": "Service Matrix",
        "ui.nav.modes": "Profession Modes",
        "ui.nav.workflows": "Visual Workflows",
        "ui.nav.approvals": "Approval Inbox",
        "ui.nav.projects": "Studio & Billing",
        "ui.nav.compliance": "Quality & Codes",
        "ui.nav.classroom": "Classroom Grader",
        "ui.nav.tokens": "Token Savings",
        "ui.nav.clients": "MCP Configurator",
        "ui.nav.tools": "Tool Explorer",
        "ui.nav.field": "Field Site PWA",
        "ui.nav.help": "Doctor & Help",
        "ui.nav.marketplace": "Local Marketplace",
    },
    "gl": {
        "app.title": "CADFlow Studio OS",
        "app.tagline": "Plataforma universal MCP de CAD, BIM, XIS, 3D e automatización técnica",
        "disclaimer.short": (
            "Axuda técnica automatizada: a revisión final, sinatura e responsabilidade legal corresponden ao técnico competente."
        ),
        "tier.verified": "Verificado E2E",
        "tier.contract-tested": "Contrato probado",
        "tier.experimental": "Experimental",
        "mentor.layer0": "Hai {count} entidades debuxadas na capa '0'. Clasifícaas segundo ISO 13567 ({suggestion}).",
        "mentor.open_poly": "Detectáronse {count} poliliñas de contorno abertas. Péchaas para garantir superficies exactas.",
        "mentor.text_overlap": "Detectáronse {count} posibles solapes de texto que dificultan a lectura impresa (ISO 128).",
        "mentor.clean": "Plano conforme ás boas prácticas gráficas sen anomalías detectadas.",
        "prof.similarity_notice": "AVISO FORENSE: Coincidencia xeométrica do {score}%. Constitúe un indicio estatístico, nunca un veredicto automático; require revisión docente.",
        "ui.nav.onboarding": "Inicio rápido",
        "ui.nav.viewer": "Visor 2D/3D",
        "ui.nav.services": "Matriz de servizos",
        "ui.nav.modes": "Modos por profesión",
        "ui.nav.workflows": "Workflows visuais",
        "ui.nav.approvals": "Bandexa de sinaturas",
        "ui.nav.projects": "Estudio e facturación",
        "ui.nav.compliance": "Calidade e normativa",
        "ui.nav.classroom": "Aula e corrección",
        "ui.nav.tokens": "Aforro de tokens",
        "ui.nav.clients": "Configurador MCP",
        "ui.nav.tools": "Catálogo de tools",
        "ui.nav.field": "Modo Obra PWA",
        "ui.nav.help": "Doctor e axuda",
        "ui.nav.marketplace": "Marketplace local",
    },
}


def t(key: str, lang: str = "es", **kwargs: object) -> str:
    """Translate message key into Spanish ('es', default), English ('en'), or Galician ('gl')."""
    norm_lang: SupportedLang = "en" if lang == "en" else ("gl" if lang == "gl" else "es")
    template = CATALOGS[norm_lang].get(key) or CATALOGS["es"].get(key) or key
    return template.format(**kwargs) if kwargs else template


def get_ui_catalog(lang: str = "es") -> dict[str, str]:
    norm_lang: SupportedLang = "en" if lang == "en" else ("gl" if lang == "gl" else "es")
    return dict(CATALOGS[norm_lang])
