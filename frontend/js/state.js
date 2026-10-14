export const state = {
  user: null,
  themes: [],
  books: [],
  externalBooks: [],
  externalQuery: "",
  groups: [],
  readBooks: [],
  currentGroup: null,
  selectionPreview: null,
  drawnBook: null,
  drawnBookIds: new Set(),
  authMode: "login",
  profileFilterThemeId: "",
};

export function resetPrivateState() {
  state.user = null;
  state.groups = [];
  state.externalBooks = [];
  state.externalQuery = "";
  state.readBooks = [];
  state.currentGroup = null;
  state.selectionPreview = null;
  state.drawnBook = null;
  state.drawnBookIds.clear();
  state.profileFilterThemeId = "";
}

