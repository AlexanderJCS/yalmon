document.getElementById("gcal-fall-2026")
    .addEventListener("click", () => {
        const feed = `webcal://${window.location.host}/calendar-2026-fall.ics`;

        const url = "https://calendar.google.com/calendar/render?cid="
            + encodeURIComponent(feed);

        window.open(url, "_blank");
    });