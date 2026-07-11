(function () {
  var mermaidSrc = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";

  function getDiagramSource(block) {
    var code = block.matches("code") ? block : block.querySelector("pre code, code");
    return code ? code.textContent.trim() : "";
  }

  function replaceCodeBlock(block, source, index) {
    var target = block.matches("code") ? block.closest("pre") : block;
    var wrapper = document.createElement("div");
    var diagram = document.createElement("pre");

    wrapper.className = "mermaid-diagram";
    wrapper.setAttribute("data-mermaid-diagram", String(index + 1));
    diagram.className = "mermaid";
    diagram.textContent = source;
    wrapper.appendChild(diagram);
    target.replaceWith(wrapper);
  }

  async function renderMermaid() {
    var blocks = Array.prototype.slice.call(
      document.querySelectorAll(
        ".post-content div.language-mermaid.highlighter-rouge, .post-content pre > code.language-mermaid"
      )
    );

    if (!blocks.length) return;

    blocks.forEach(function (block, index) {
      var source = getDiagramSource(block);
      if (source) replaceCodeBlock(block, source, index);
    });

    try {
      var mermaidModule = await import(mermaidSrc);
      var mermaid = mermaidModule.default;

      mermaid.initialize({
        startOnLoad: false,
        securityLevel: "loose",
        theme: "base",
        themeVariables: {
          fontFamily: '-apple-system, system-ui, "Apple SD Gothic Neo", "Pretendard Variable", Pretendard, sans-serif',
          primaryColor: "#f7f7f6",
          primaryTextColor: "#2f2f2f",
          primaryBorderColor: "#d8d8d4",
          secondaryColor: "#f2f2f1",
          tertiaryColor: "#ffffff",
          lineColor: "#777773",
          textColor: "#2f2f2f",
          noteBkgColor: "#f7f7f6",
          noteTextColor: "#2f2f2f",
          noteBorderColor: "#d8d8d4",
          edgeLabelBackground: "#ffffff",
          clusterBkg: "#fbfbfa",
          clusterBorder: "#d8d8d4"
        }
      });

      await mermaid.run({ querySelector: ".mermaid" });
    } catch (error) {
      document.documentElement.classList.add("mermaid-unavailable");
      console.warn("Mermaid rendering failed.", error);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", renderMermaid);
  } else {
    renderMermaid();
  }
})();
