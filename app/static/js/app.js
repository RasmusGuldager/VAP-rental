// Show a message when an htmx request fails. htmx ignores error responses and
// network failures by default, so a scan would otherwise just do nothing.

(function () {
  function box() {
    return document.getElementById("request-error");
  }

  function show(text) {
    const element = box();
    element.textContent = text;
    element.hidden = false;
    element.scrollIntoView({ block: "nearest" });
  }

  document.addEventListener("htmx:responseError", (event) => {
    const status = event.detail.xhr.status;
    show(
      status === 400
        ? "This page has expired. Reload the page and try again."
        : "Something went wrong. Reload the page and try again."
    );
  });

  document.addEventListener("htmx:sendError", () => {
    show("No connection to the server. Check your network and try again.");
  });

  document.addEventListener("htmx:afterRequest", (event) => {
    if (event.detail.successful) {
      box().hidden = true;
    }
  });
})();
