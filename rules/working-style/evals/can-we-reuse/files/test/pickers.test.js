import test from "node:test";
import assert from "node:assert/strict";
import { createMoveDialog } from "../src/gallery.js";
import { createInboxTarget } from "../src/inbox.js";

const library = {
  artists: [{ id: 1, name: "Aki" }, { id: 2, name: "Mori" }],
  posts: [{ id: 10, artistId: 1, title: "Harbor", date: "2026-01-02" }],
};

test("gallery moves to the post found by typing", () => {
  let moved;
  const d = createMoveDialog({ library, onmove: (t) => { moved = t; } });
  d.artistPicker.type("aki"); d.artistPicker.enter();
  d.postPicker.type("harb"); d.postPicker.enter();
  assert.deepEqual(moved, { artistId: 1, postId: 10 });
});

test("inbox can target a post that isn't saved yet", () => {
  const remotePosts = [{ url: "https://example.com/p/7", artistId: 2, title: "Forest" }];
  const t = createInboxTarget({ library, remotePosts });
  t.chooseArtist(2); t.choosePost("https://example.com/p/7");
  assert.equal(t.target().post.title, "Forest");
});
