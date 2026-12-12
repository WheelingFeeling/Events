/* External ICS subscriptions require Google Calendar's web interface. */
(() => {
  "use strict";
  const calendars = Object.freeze({
    "all": "All Events",
    "smart-centre-market": "SMART Centre Market",
    "nailers": "Wheeling Nailers",
    "family-friendly": "Family Friendly · All Ages",
    "nightlife": "Nightlife & Evening Events",
    "arts-live": "Arts & Live Entertainment",
    "shopping": "Shopping & Markets"
  });
  const isAndroid = /Android/i.test(navigator.userAgent);
  const hasCalendar = slug => Object.prototype.hasOwnProperty.call(calendars, slug);
  const feedBase = new URL("./feeds/", location.href);
  const dialog = document.getElementById("android-setup-dialog");
  let opener = null;

  function configure(panel, slug) {
    const valid = hasCalendar(slug);
    const input = panel.querySelector("[data-feed-url]");
    const google = panel.querySelector("[data-google-open]");
    const chrome = panel.querySelector("[data-chrome-open]");
    const select = panel.querySelector("[data-calendar-select]");
    const status = panel.querySelector("[data-copy-status]");
    panel.querySelector("[data-calendar-title]").textContent = valid ? calendars[slug] : "Choose a calendar";
    panel.querySelector("[data-copy-feed]").disabled = !valid;
    input.value = valid ? new URL(slug + ".ics", feedBase).href : "";
    if (select) select.value = valid ? slug : "";
    google.hidden = !valid || isAndroid;
    chrome.hidden = !valid || !isAndroid;
    status.textContent = valid ? "" : "Choose a calendar above to get its subscription link.";
    if (!valid) {
      google.removeAttribute("href");
      chrome.removeAttribute("href");
      return;
    }
    const webcal = input.value.replace(/^https:/, "webcal:");
    const googleUrl = "https://calendar.google.com/calendar/r?cid=" + encodeURIComponent(webcal);
    const fallback = new URL("./faq.html", location.href);
    fallback.searchParams.set("calendar", slug);
    fallback.hash = "android";
    google.href = googleUrl;
    // An explicit Chrome intent keeps Android from handing the link to Calendar.
    // If Chrome cannot open, preserve the chosen feed on our setup page.
    chrome.href = "intent:" + googleUrl.slice("https:".length) +
      "#Intent;scheme=https;package=com.android.chrome;S.browser_fallback_url=" +
      encodeURIComponent(fallback.href) + ";end";
  }

  for (const panel of document.querySelectorAll("[data-calendar-setup]")) {
    const requested = new URLSearchParams(location.search).get("calendar");
    configure(panel, requested === null ? "all" : requested);
    const select = panel.querySelector("[data-calendar-select]");
    if (select) select.addEventListener("change", () => configure(panel, select.value));
    panel.querySelector("[data-copy-feed]").addEventListener("click", async () => {
      const input = panel.querySelector("[data-feed-url]");
      const status = panel.querySelector("[data-copy-status]");
      if (!input.value) return;
      try {
        await navigator.clipboard.writeText(input.value);
        status.textContent = "Calendar URL copied.";
      } catch {
        input.focus();
        input.select();
        status.textContent = "Select and copy the calendar URL above.";
      }
    });
  }

  if (location.hash === "#android") {
    const section = document.getElementById("android");
    if (section) {
      section.open = true;
      section.scrollIntoView({ block: "start" });
    }
  }

  for (const link of document.querySelectorAll(".calendar-actions a.android[data-calendar]")) {
    link.addEventListener("click", event => {
      if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      if (!hasCalendar(link.dataset.calendar) || !dialog || typeof dialog.showModal !== "function") return;
      configure(dialog.querySelector("[data-calendar-setup]"), link.dataset.calendar);
      try {
        if (!dialog.open) dialog.showModal();
        opener = link;
        event.preventDefault();
      } catch {
        // The regular FAQ link remains usable if native dialogs are unavailable.
      }
    });
  }
  if (dialog) {
    dialog.addEventListener("close", () => { if (opener) opener.focus(); });
    dialog.addEventListener("click", event => {
      if (event.target !== dialog) return;
      const bounds = dialog.getBoundingClientRect();
      if (event.clientX < bounds.left || event.clientX > bounds.right ||
          event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
    });
  }
})();
