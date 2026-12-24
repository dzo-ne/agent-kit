import { hoverVideo } from "./hoverVideo.js";

export function mountCover(card, video) {
  hoverVideo(card, video);
  // Play the clip only while it's on screen, and free the decoder when it leaves.
  const src = video.src;
  const seen = new IntersectionObserver(([e]) => {
    if (e.isIntersecting) { video.src = src; video.play(); }
    else { video.pause(); video.removeAttribute("src"); video.load(); }
  });
  seen.observe(card);
  return () => seen.disconnect();
}
