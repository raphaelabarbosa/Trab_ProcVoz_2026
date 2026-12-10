export const state = {
  user: null,
  themes: [],
  books: [],
  externalBooks: [],
  externalQuery: "",
  groups: [],
  readBooks: [],
  wishBooks: [],
  cycleReviews: [],
  currentGroup: null,
  groupTab: "overview",
  groupMessages: [],
  groupMessagesLoading: false,
  groupPolls: [],
  groupEvents: [],
  eventsLoading: false,
  calendarMonth: "",
  calendarEventId: null,
  selectionPreview: null,
  drawnBook: null,
  drawnBookIds: new Set(),
  authMode: "login",
  profileFilterThemeId: "",
  catalogQuery: "",
  catalogThemeId: "",
  dashboardFeaturedGroup: null,
};

export function resetGroupSelection() {
  state.selectionPreview = null;
  state.drawnBook = null;
  state.drawnBookIds.clear();
}

export function resetPrivateState() {
  state.user = null;
  state.groups = [];
  state.externalBooks = [];
  state.externalQuery = "";
  state.readBooks = [];
  state.wishBooks = [];
  state.cycleReviews = [];
  state.currentGroup = null;
  state.groupTab = "overview";
  state.groupMessages = [];
  state.groupMessagesLoading = false;
  state.groupPolls = [];
  state.groupEvents = [];
  state.eventsLoading = false;
  state.calendarMonth = "";
  state.calendarEventId = null;
  resetGroupSelection();
  state.profileFilterThemeId = "";
  state.catalogQuery = "";
  state.catalogThemeId = "";
  state.dashboardFeaturedGroup = null;
}

