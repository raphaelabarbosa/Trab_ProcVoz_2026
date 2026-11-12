import assert from "node:assert/strict";
import test from "node:test";

import { resetGroupSelection, resetPrivateState, state } from "../frontend/js/state.js";

test("resetting a group selection preserves the current club and clears the draw", () => {
  const group = { id: 42 };
  const drawnBookIds = state.drawnBookIds;
  state.currentGroup = group;
  state.selectionPreview = { candidates: [] };
  state.drawnBook = { id: 5 };
  state.drawnBookIds.add(5);

  resetGroupSelection();

  assert.equal(state.currentGroup, group);
  assert.equal(state.selectionPreview, null);
  assert.equal(state.drawnBook, null);
  assert.equal(state.drawnBookIds, drawnBookIds);
  assert.equal(state.drawnBookIds.size, 0);
});

test("resetting private state also clears pending group selections", () => {
  state.currentGroup = { id: 42 };
  state.selectionPreview = { candidates: [] };
  state.drawnBook = { id: 5 };
  state.drawnBookIds.add(5);
  state.groups = [{ id: 42 }];

  resetPrivateState();

  assert.equal(state.currentGroup, null);
  assert.deepEqual(state.groups, []);
  assert.equal(state.selectionPreview, null);
  assert.equal(state.drawnBook, null);
  assert.equal(state.drawnBookIds.size, 0);
});
