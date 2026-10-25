
/* =========================================================
   COLTIG — Seguimiento y gestión de servicios
   Archivo: static/js/seguimiento.js
   ========================================================= */

document.addEventListener("DOMContentLoaded", () => {
    inicializarMenuPerfil();
    inicializarFiltros();
    inicializarNavegacion();
    inicializarBotonesDetalle();
    inicializarComentarios();
});

/* =========================================================
   MENÚ DE PERFIL
   ========================================================= */

function inicializarMenuPerfil() {
    const boton = document.getElementById("profile-button");
    const menu = document.getElementById("profile-dropdown");
    const contenedor = document.querySelector(".profile-menu-container");

    if (!boton || !menu || !contenedor) return;

    const cerrarMenu = () => {
        menu.hidden = true;
        boton.setAttribute("aria-expanded", "false");
    };

    const alternarMenu = (event) => {
        event.preventDefault();
        event.stopPropagation();

        menu.hidden = !menu.hidden;
        boton.setAttribute("aria-expanded", String(!menu.hidden));
    };

    cerrarMenu();

    boton.addEventListener("click", alternarMenu);

    menu.addEventListener("click", (event) => {
        event.stopPropagation();
    });

    document.addEventListener("click", (event) => {
        if (!contenedor.contains(event.target)) {
            cerrarMenu();
        }
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !menu.hidden) {
            cerrarMenu();
            boton.focus();
        }
    });
}

/* =========================================================
   FILTROS Y BÚSQUEDA DE SERVICIOS
   ========================================================= */

function inicializarFiltros() {
    const filtroEstado = document.getElementById("filtro-estado");
    const campoBusqueda = document.getElementById("buscar-servicio");
    const tabla = document.getElementById("tabla-servicios");

    if (!tabla) return;

    const filas = Array.from(tabla.querySelectorAll("tr")).filter(
        (fila) =>
            fila.id !== "fila-vacia-inicial" &&
            fila.id !== "fila-sin-resultados"
    );

    const filaVacia = document.getElementById("fila-vacia-inicial");
    const totalServicios = document.getElementById("total-servicios");
    const textoResultados = document.getElementById("texto-resultados");

    function aplicarFiltros() {
        const estadoSeleccionado = filtroEstado
            ? filtroEstado.value.trim().toUpperCase()
            : "";

        const busqueda = normalizarTexto(
            campoBusqueda ? campoBusqueda.value : ""
        );

        let cantidadVisible = 0;

        filas.forEach((fila) => {
            const estado = (fila.dataset.estado || "").toUpperCase();
            const circuito = normalizarTexto(fila.dataset.circuito || "");
            const contenido = normalizarTexto(
                fila.dataset.busqueda || fila.textContent
            );

            const coincideEstado =
                !estadoSeleccionado || estado === estadoSeleccionado;

            const coincideBusqueda =
                !busqueda ||
                circuito.includes(busqueda) ||
                contenido.includes(busqueda);

            const mostrar = coincideEstado && coincideBusqueda;

            fila.hidden = !mostrar;

            if (mostrar) cantidadVisible++;
        });

        if (filaVacia) {
            filaVacia.hidden = filas.length > 0;
        }

        actualizarFilaSinResultados(
            tabla,
            cantidadVisible,
            filas.length
        );

        if (totalServicios) {
            totalServicios.textContent = cantidadVisible;
        }

        if (textoResultados) {
            textoResultados.textContent =
                cantidadVisible === 1
                    ? "1 servicio encontrado"
                    : `${cantidadVisible} servicios encontrados`;
        }
    }

    filtroEstado?.addEventListener("change", aplicarFiltros);
    campoBusqueda?.addEventListener("input", aplicarFiltros);

    aplicarFiltros();
}

/* Normaliza el texto para ignorar mayúsculas y tildes. */

function normalizarTexto(texto) {
    return String(texto)
        .toLocaleLowerCase("es")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .trim();
}

/* =========================================================
   FILA SIN RESULTADOS
   ========================================================= */

function actualizarFilaSinResultados(
    tabla,
    cantidadVisible,
    cantidadTotal
) {
    let fila = document.getElementById("fila-sin-resultados");

    if (cantidadTotal === 0 || cantidadVisible > 0) {
        fila?.remove();
        return;
    }

    if (!fila) {
        fila = document.createElement("tr");
        fila.id = "fila-sin-resultados";

        const celda = document.createElement("td");
        celda.colSpan = 7;

        const contenedor = document.createElement("div");
        contenedor.className = "empty-state";

        const titulo = document.createElement("h3");
        titulo.textContent = "No se encontraron resultados";

        const mensaje = document.createElement("p");
        mensaje.textContent =
            "Prueba con otro circuito, cliente o estado.";

        contenedor.append(titulo, mensaje);
        celda.appendChild(contenedor);
        fila.appendChild(celda);
    }

    tabla.appendChild(fila);
}

/* =========================================================
   NAVEGACIÓN DE MÓDULOS PENDIENTES
   ========================================================= */

function inicializarNavegacion() {
    document.querySelectorAll("[data-placeholder]").forEach((enlace) => {
        enlace.addEventListener("click", (event) => {
            event.preventDefault();

            mostrarToast(
                `${enlace.dataset.placeholder}: módulo pendiente de implementación.`
            );
        });
    });
}

/* =========================================================
   BOTONES VER DETALLE
   ========================================================= */

function inicializarBotonesDetalle() {
    document.querySelectorAll(".button-detail").forEach((boton) => {
        boton.addEventListener("click", () => {
            const circuito = boton.dataset.circuito;

            if (!circuito) {
                mostrarToast(
                    "No se encontró el circuito del servicio."
                );
                return;
            }

            mostrarToast(
                `Detalle del circuito ${circuito}: pendiente de implementación.`
            );
        });
    });
}

/* =========================================================
   COMENTARIOS
   ========================================================= */

function inicializarComentarios() {
    const comentarios = document.getElementById("comentarios");
    const botonEditar = document.getElementById("editar-comentario");
    const botonVer = document.getElementById("ver-comentario");

    if (!comentarios) return;

    botonEditar?.addEventListener("click", () => {
        comentarios.focus();

        const posicion = comentarios.value.length;
        comentarios.setSelectionRange(posicion, posicion);
    });

    botonVer?.addEventListener("click", () => {
        const comentario = comentarios.value.trim();

        if (!comentario) {
            mostrarToast("No hay comentarios para mostrar.");
            comentarios.focus();
            return;
        }

        window.alert(comentario);
    });
}

/* =========================================================
   NOTIFICACIONES
   ========================================================= */

let temporizadorToast = null;

function mostrarToast(mensaje) {
    const toast = document.getElementById("toast");

    if (!toast) return;

    toast.textContent = mensaje;
    toast.classList.add("visible");

    if (temporizadorToast !== null) {
        window.clearTimeout(temporizadorToast);
    }

    temporizadorToast = window.setTimeout(() => {
        toast.classList.remove("visible");
        temporizadorToast = null;
    }, 3000);
}
