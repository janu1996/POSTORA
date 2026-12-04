
document.addEventListener("DOMContentLoaded", function () {

    // Mobile navigation
    const menuToggle = document.getElementById("menuToggle");
    const navLinks = document.getElementById("navLinks");

    if (menuToggle && navLinks) {
        menuToggle.addEventListener("click", function () {
            navLinks.classList.toggle("show");

            const icon = menuToggle.querySelector("i");

            if (icon) {
                icon.classList.toggle("fa-bars");
                icon.classList.toggle("fa-xmark");
            }
        });

        navLinks.querySelectorAll("a").forEach(function (link) {
            link.addEventListener("click", function () {
                navLinks.classList.remove("show");
            });
        });
    }

    // Close flash messages
    document.querySelectorAll(".flash-close").forEach(function (button) {
        button.addEventListener("click", function () {
            const message = button.closest(".flash-message");

            if (message) {
                message.remove();
            }
        });
    });

    // Auto-hide flash messages after 5 seconds
    document.querySelectorAll(".flash-message").forEach(function (message) {
        setTimeout(function () {
            message.style.transition = "opacity 0.4s ease";
            message.style.opacity = "0";

            setTimeout(function () {
                message.remove();
            }, 400);

        }, 5000);
    });

    // Password confirmation validation
    const registerForm = document.querySelector(
        'form[action*="register"]'
    );

    if (registerForm) {
        registerForm.addEventListener("submit", function (event) {
            const password = document.getElementById("password");
            const confirmPassword = document.getElementById("confirm_password");

            if (password && confirmPassword &&
                password.value !== confirmPassword.value) {

                event.preventDefault();
                alert("Passwords do not match!");
                confirmPassword.focus();
            }
        });
    }

});
