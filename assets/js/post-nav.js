(function () {
  function getParentContext(referrer) {
    if (!referrer) return null;

    var url;
    try {
      url = new URL(referrer);
    } catch (error) {
      return null;
    }

    if (url.origin !== window.location.origin) return null;

    var path = url.pathname.replace(/\/index\.html$/, "/");
    if (path === "/") {
      return { href: "/", label: "home" };
    }

    if (path === "/tags/") {
      return { href: "/tags/", label: "tags" };
    }

    var tagMatch = path.match(/^\/tags\/([^/]+)\/?$/);
    if (tagMatch) {
      return {
        href: path.endsWith("/") ? path : path + "/",
        label: decodeURIComponent(tagMatch[1]).replace(/\+/g, " ")
      };
    }

    return null;
  }

  function updateParentLink() {
    var link = document.querySelector("[data-parent-link]");
    if (!link) return;

    var context = getParentContext(document.referrer);
    if (!context) return;

    link.href = context.href;
    link.textContent = "↖ " + context.label;
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", updateParentLink);
  } else {
    updateParentLink();
  }
})();
