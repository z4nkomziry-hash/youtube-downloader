// Small helpers for the website.
document.addEventListener("click", function (e) {
  // Click-to-copy any element with class "key".
  if (e.target && e.target.classList.contains("key")) {
    var text = e.target.innerText.trim();
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () {
        e.target.style.outline = "2px solid var(--ok)";
        setTimeout(function () { e.target.style.outline = "none"; }, 800);
      });
    }
  }
});
