export const state = {
  user: null,
  themes: [],
  books: [],
  externalBooks: [],
  externalQuery: "",
  groups: [],
  readBooks: [],
  currentGroup: null,
  groupTab: "overview",
  selectionPreview: null,
  drawnBook: null,
  drawnBookIds: new Set(),
  authMode: "login",
  profileFilterThemeId: "",
  catalogQuery: "",
  catalogThemeId: "",
  dashboardFeaturedGroup: null,
};

export function resetPrivateState() {
  state.user = null;
  state.groups = [];
  state.externalBooks = [];
  state.externalQuery = "";
  state.readBooks = [];
  state.currentGroup = null;
  state.groupTab = "overview";
  state.selectionPreview = null;
  state.drawnBook = null;
  state.drawnBookIds.clear();
  state.profileFilterThemeId = "";
  state.catalogQuery = "";
  state.catalogThemeId = "";
  state.dashboardFeaturedGroup = null;
}

