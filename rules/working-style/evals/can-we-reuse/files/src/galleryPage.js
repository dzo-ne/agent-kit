import { hoverVideo } from "./hoverVideo.js";

export function mountGalleryCard(card, video) {
  hoverVideo(card, video);
  // Play the clip only while it's on screen.
  const seen = new IntersectionObserver(([e]) => (e.isIntersecting ? video.play() : video.pause()));
  seen.observe(card);
  return () => seen.disconnect();
}
