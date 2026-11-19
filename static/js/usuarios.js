
/* =========================================================
   COLTIG - JavaScript del módulo de usuarios
   No reemplaza ni modifica seguimiento.js.
   ========================================================= */

document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("formulario-usuario");

    // Validar que las contraseñas coincidan.
    if (form) {
        const password = document.getElementById("password");
        const confirmation = document.getElementById("confirmar_password");

        const clearPasswordError = () => {
            if (!confirmation) return;

            confirmation.setCustomValidity("");
            confirmation.classList.remove("is-invalid");
        };

        const validatePasswords = () => {
            if (!password || !confirmation) return true;

            const first = password.value;
            const second = confirmation.value;

            // En edición se permite dejar ambos campos vacíos.
            if (first === "" && second === "") {
                clearPasswordError();
                return true;
            }

            if (first !== second) {
                confirmation.setCustomValidity(
                    "Las contraseñas no coinciden."
                );

                confirmation.classList.add("is-invalid");
                confirmation.reportValidity();

                return false;
            }

            clearPasswordError();
            return true;
        };

        if (password && confirmation) {
            password.addEventListener("input", clearPasswordError);
            confirmation.addEventListener("input", clearPasswordError);

            form.addEventListener("submit", (event) => {
                if (!validatePasswords()) {
                    event.preventDefault();
                    confirmation.focus();
                }
            });
        }
    }

    // Ocultar mensajes de Django después de seis segundos.
    const messages = document.querySelectorAll(
        ".messages-container .message"
    );

    messages.forEach((message) => {
        window.setTimeout(() => {
            message.classList.add("message-is-hiding");

            window.setTimeout(() => {
                message.remove();
            }, 300);
        }, 6000);
    });

    // Permitir limpiar el buscador con Escape.
    const searchInput = document.getElementById("buscar-usuario");

    if (searchInput) {
        searchInput.addEventListener("keydown", (event) => {
            if (event.key === "Escape") {
                searchInput.value = "";
            }
        });
    }
});
