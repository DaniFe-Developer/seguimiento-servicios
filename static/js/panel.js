
document.addEventListener("DOMContentLoaded", function () {
    // Aviso de confidencialidad.
    const modal = document.getElementById("confidencialidad-modal");
    const modalExitButton = document.getElementById("modal-exit");
    const continueButton = document.getElementById("modal-continue");

    // Menú del perfil.
    const profileButton = document.getElementById("profile-button");
    const profileDropdown = document.getElementById("profile-dropdown");
    const logoutButton = document.getElementById("logout-button");

    // Mostrar el aviso si Django lo incluyó en la página.
    if (modal) {
        document.body.classList.add("modal-open");
    }

    // Continuar: guardar la aceptación y cerrar el aviso.
    if (modal && continueButton) {
        continueButton.addEventListener("click", async function () {
            continueButton.disabled = true;
            continueButton.textContent = "Guardando...";

            try {
                const response = await fetch("/confirmar-confidencialidad/", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": obtenerCookie("csrftoken")
                    },
                    credentials: "same-origin",
                    body: JSON.stringify({ aceptado: true })
                });

                if (!response.ok) {
                    throw new Error(
                        "No se pudo guardar la aceptación. Código: " +
                        response.status
                    );
                }

                const resultado = await response.json();

                if (resultado.ok !== true) {
                    throw new Error("Django no confirmó la aceptación.");
                }

                // La aceptación quedó guardada en la sesión.
                modal.remove();
                document.body.classList.remove("modal-open");

            } catch (error) {
                console.error("Error al aceptar el aviso:", error);

                continueButton.disabled = false;
                continueButton.textContent = "Continuar";

                alert(
                    "No se pudo guardar la aceptación. " +
                    "Inténtalo nuevamente."
                );
            }
        });
    }

    // Abrir y cerrar el menú del perfil.
    if (profileButton && profileDropdown) {
        profileButton.addEventListener("click", function (event) {
            event.stopPropagation();

            profileDropdown.hidden = !profileDropdown.hidden;

            profileButton.setAttribute(
                "aria-expanded",
                String(!profileDropdown.hidden)
            );
        });

        // Cerrar el menú cuando se pulsa fuera.
        document.addEventListener("click", function (event) {
            if (!event.target.closest(".profile-menu-container")) {
                profileDropdown.hidden = true;

                profileButton.setAttribute("aria-expanded", "false");
            }
        });
    }

    // Salir desde el aviso o desde el menú del perfil.
    if (modalExitButton) {
        modalExitButton.addEventListener("click", cerrarSesion);
    }

    if (logoutButton) {
        logoutButton.addEventListener("click", cerrarSesion);
    }

    // Cerrar la sesión autenticada de Django.
    async function cerrarSesion() {
        const botones = [modalExitButton, logoutButton].filter(Boolean);

        botones.forEach(function (boton) {
            boton.disabled = true;
        });

        try {
            const response = await fetch("/logout/", {
                method: "POST",
                headers: {
                    "X-CSRFToken": obtenerCookie("csrftoken")
                },
                credentials: "same-origin"
            });

            if (!response.ok) {
                throw new Error(
                    "No se pudo cerrar la sesión. Código: " +
                    response.status
                );
            }

            // Volver al login y evitar mostrar la página anterior.
            window.location.replace("/");

        } catch (error) {
            console.error("Error al cerrar sesión:", error);

            botones.forEach(function (boton) {
                boton.disabled = false;
            });

            alert(
                "No se pudo cerrar la sesión. " +
                "Comprueba la conexión e inténtalo nuevamente."
            );
        }
    }

    // Leer la cookie CSRF de Django.
    function obtenerCookie(nombre) {
        const cookies = document.cookie
            ? document.cookie.split(";")
            : [];

        for (const cookie of cookies) {
            const elemento = cookie.trim();

            if (elemento.startsWith(nombre + "=")) {
                return decodeURIComponent(
                    elemento.substring(nombre.length + 1)
                );
            }
        }

        return "";
    }

    // Detectar si algún icono externo no carga.
    document.querySelectorAll(".module-icon img").forEach(function (imagen) {
        imagen.addEventListener("error", function () {
            console.error("No se pudo cargar el icono:", imagen.src);
        });
    });
});
