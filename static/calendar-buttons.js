function setupCalendar(name) {
    const path = `/ics_data/${name}.ics`;

    document.getElementById(`gcal-${name}`)
        ?.addEventListener("click", () => {
            const feed = `webcal://${window.location.host}${path}`;

            const url = "https://calendar.google.com/calendar/render?cid="
                + encodeURIComponent(feed) + "?v=2";

            window.open(url, "_blank");
        });

    document.getElementById(`download-${name}`)
        ?.addEventListener("click", () => {
            const a = document.createElement("a");
            a.href = path;
            a.download = `${name}.ics`;
            a.click();
        });
}

setupCalendar("yalmon");