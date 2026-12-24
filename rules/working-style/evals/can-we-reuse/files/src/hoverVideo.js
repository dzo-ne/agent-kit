// Plays the original video while the pointer is over a card. Used by both pages.
export function hoverVideo(card, video) {
  card.addEventListener("pointerenter", () => { video.currentTime = 0; video.play(); });
  card.addEventListener("pointerleave", () => video.pause());
}
