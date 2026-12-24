// Choosing where an Inbox folder is ingested to. Besides saved posts, this offers
// posts found online that aren't in the library yet (`remotePosts`, no id, only a url).
export function createInboxTarget({ library, remotePosts, suggested }) {
  let artistId = suggested?.artistId ?? null;
  let post = suggested?.post ?? null;

  const option = (value, label, selected) =>
    `<option value="${value}"${selected ? " selected" : ""}>${label}</option>`;
  const posts = () => [
    ...library.posts.filter((p) => p.artistId === artistId),
    ...remotePosts.filter((p) => p.artistId === artistId),
  ];

  return {
    chooseArtist(id) { artistId = id; },
    choosePost(key) { post = posts().find((p) => (p.id ?? p.url) === key) ?? null; },
    target: () => ({ artistId: post?.artistId ?? artistId, post }),
    html: () =>
      `<select name="artist">${library.artists.map((a) => option(a.id, a.name, a.id === artistId)).join("")}</select>` +
      `<select name="post">${posts().map((p) => option(p.id ?? p.url, p.title, p === post)).join("")}</select>`,
  };
}
