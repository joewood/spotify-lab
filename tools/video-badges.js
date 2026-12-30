// Run in the Spotify web player on Liked Songs, with English labels.
(async () => {
  const rows = () => [...document.querySelectorAll('[data-testid="tracklist-row"]')];
  const first = rows()[0];
  if (!first) throw Error("Open a track list in the Spotify web player first.");
  let pane = first.parentElement;
  while (pane && !(pane.scrollHeight > pane.clientHeight &&
         /auto|scroll/.test(getComputedStyle(pane).overflowY))) {
    pane = pane.parentElement;
  }
  if (!pane) pane = document.scrollingElement;

  const start = pane.scrollTop;
  const url = location.href;
  const seen = new Set(), videos = new Set();
  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
  function collect() {
    for (const row of rows()) {
      const link = row.querySelector('a[href*="/track/"]');
      const id = link?.href.match(/\/track\/([A-Za-z0-9]{22})(?:[/?#]|$)/)?.[1];
      if (!id) continue;
      seen.add(id);
      // Exclude track titles, album names and artist links from badge checks.
      for (const el of row.querySelectorAll('span, div, svg, [aria-label], [title]')) {
        if (el.closest("a") || el.querySelector("a")) continue;
        const labels = [el.getAttribute("aria-label"), el.getAttribute("title")];
        if (!el.childElementCount) labels.push(el.textContent);
        if (labels.some(s => /^(music video|video|music video available|has music video)$/i.test(s?.trim()))) {
          videos.add(id);
          break;
        }
      }
    }
  }

  try {
    pane.scrollTop = 0;
    let idle = 0;
    while (idle < 4) {
      await wait(600);
      if (location.href !== url) throw Error("Page changed. Scan cancelled.");
      collect();
      const before = pane.scrollTop;
      pane.scrollTop += Math.max(1, Math.floor(pane.clientHeight * 0.65));
      idle = pane.scrollTop === before ? idle + 1 : 0;
    }
  } finally {
    pane.scrollTop = start;
  }

  console.log("Spotify video scan:", videos.size, "matches from", seen.size, "unique tracks");
  if (!videos.size) throw Error("No video badges detected. No file created.");
  const blob = new Blob([[...videos].join("\n") + "\n"], {type: "text/plain"});
  const download = document.createElement("a");
  download.href = URL.createObjectURL(blob);
  download.download = "spotify-videos.txt";
  download.click();
  setTimeout(() => URL.revokeObjectURL(download.href), 10000);
})();
