import { createSearchPicker } from "./searchPicker.js";

// "Move to post" in the Gallery. Lists only posts already saved in the library.
export function createMoveDialog({ library, onmove }) {
  let artist = null;
  const artistPicker = createSearchPicker({
    options: () => library.artists.map((a) => ({ value: a.id, label: a.name })),
    onpick: (id) => { artist = id; },
  });
  const postPicker = createSearchPicker({
    options: () =>
      library.posts.filter((p) => p.artistId === artist).map((p) => ({ value: p.id, label: `${p.date} ${p.title}` })),
    onpick: (id) => onmove({ artistId: artist, postId: id }),
  });
  return { artistPicker, postPicker };
}
