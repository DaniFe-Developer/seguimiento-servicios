# COLTIG – Sistema de Seguimiento Integral de Servicios

**Plataforma web para la gestión, seguimiento y consulta del ciclo de vida de servicios fijos de telecomunicaciones.**

COLTIG es una solución desarrollada para centralizar la información de clientes, sedes y servicios, facilitando el seguimiento de las diferentes etapas del ciclo de vida de los servicios de telecomunicaciones.

El sistema busca mejorar la trazabilidad, organización y consulta de información mediante una plataforma web centralizada y una CMDB dinámica.

## Objetivo del proyecto

Desarrollar una herramienta que permita realizar seguimiento integral a los servicios, centralizando la información que interviene en sus procesos de gestión, instalación, soporte y entrega.

## Funcionalidades principales

- Gestión de clientes, sedes y servicios.
- Consulta general de servicios.
- Seguimiento de viabilidad.
- Gestión de construcción e instalación de último kilómetro.
- Gestión de equipos.
- Seguimiento de migraciones.
- Registro de entregas.
- Consulta y actualización de información.
- CMDB dinámica.
- Consulta y descarga de información.
- Gestión de usuarios y roles.
- Panel de control para seguimiento de servicios.

## Ciclo de vida del servicio

1. Viabilidad.
2. Construcción e instalación de último kilómetro.
3. Equipos.
4. Migración.
5. Entrega.

## Tecnologías utilizadas

| Tecnología | Uso |
|---|---|
| Python | Lenguaje de programación |
| Django | Framework de desarrollo web |
| PostgreSQL | Sistema de gestión de bases de datos |
| HTML5 | Estructura de interfaces |
| CSS3 | Diseño y presentación |
| JavaScript | Interactividad |
| Git y GitHub | Control de versiones |
| Nginx | Servidor web |
| Gunicorn | Servidor de aplicaciones |

## Arquitectura general

COLTIG utiliza una arquitectura web basada en Django y PostgreSQL, desplegada en un servidor Linux.

**Estructura funcional:**

Cliente → Sede → Servicio → Etapas del ciclo de vida.

## Roles del sistema

- **Administrador:** administración general de la plataforma.
- **Project Manager:** gestión y seguimiento de los servicios.
- **Soporte:** consulta de información para apoyar la operación.
- **Cliente:** consulta de la información habilitada para su perfil.

## Despliegue

La aplicación se encuentra desplegada en un entorno Linux mediante Nginx, Gunicorn y PostgreSQL.

## Estado del proyecto

Proyecto desarrollado y desplegado en producción. Se encuentra en etapa de consolidación de información y estabilización.

---

**COLTIG – Seguimiento integral del ciclo de vida de servicios de telecomunicaciones.**
