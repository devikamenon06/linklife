
document.addEventListener("DOMContentLoaded", function () {

    // Confirm before logging out
    const logoutLinks = document.querySelectorAll('a[href="/logout"]');

    logoutLinks.forEach(function (link) {
        link.addEventListener("click", function (event) {
            const confirmLogout = confirm("Are you sure you want to log out?");

            if (!confirmLogout) {
                event.preventDefault();
            }
        });
    });

    // Automatically hide notification messages
    const messages = document.querySelectorAll(".message");

    messages.forEach(function (message) {
        setTimeout(function () {
            message.style.opacity = "0";
            message.style.transition = "opacity 0.5s";
        }, 4000);
    });

});
