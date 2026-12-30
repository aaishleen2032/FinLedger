import { configureStore, createSlice } from "@reduxjs/toolkit";

const workspace = createSlice({
  name: "workspace",
  initialState: {
    user: null,
    loading: true,
    period: "Month",
    anchor: null,
    customDates: null,
    toast: null,
  },
  reducers: {
    sessionReceived(state, { payload: user }) {
      if (
        state.user?.id !== user?.id ||
        state.user?.dashboard_range !== user?.dashboard_range
      ) {
        state.period = user?.dashboard_range || "Month";
        state.anchor = user?.demo_month || null;
        state.customDates = null;
      }
      state.user = user;
      state.loading = false;
      if (!user || !user.notifications) state.toast = null;
    },
    periodSelected(state, action) {
      state.period = action.payload;
    },
    anchorSelected(state, action) {
      state.anchor = action.payload;
    },
    customDatesSelected(state, action) {
      state.customDates = action.payload;
    },
    notify(state, action) {
      if (state.user?.notifications) state.toast = { text: action.payload };
    },
    dismiss(state) {
      state.toast = null;
    },
  },
});
export const {
  sessionReceived,
  periodSelected,
  anchorSelected,
  customDatesSelected,
  notify,
  dismiss,
} = workspace.actions;
export const store = configureStore({ reducer: workspace.reducer });
