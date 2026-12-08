# Conectores Cloud: Autodesk Platform Services (APS), Forma, Flow, Catastro y PVGIS

## Seguridad y Consentimiento Explícito

Ningún archivo local abandona tu máquina sin `user_upload_consent=True`. Las credenciales OAuth2 se almacenan en el llavero del sistema operativo (`SecretVault` vía `keyring`) y se redactan automáticamente en todos los logs (`redact_secrets`).

## Variables de Entorno Soportadas

- `CADFLOW_APS_CLIENT_ID` y `CADFLOW_APS_CLIENT_SECRET`: Autenticación OAuth2 2-legged, envío de `WorkItems` a Design Automation (AutoCAD/Revit/Inventor/3ds Max en la nube), Model Derivative y Autodesk Construction Cloud (ACC).
- `CADFLOW_FORMA_TOKEN`: Contexto solar/viento de parcela en Autodesk Forma.
- **Catastro INSPIRE (España) y PVGIS (Comisión Europea):** Conectores públicos listos con caché local y *circuit breaker* resiliente ante cortes de red.
