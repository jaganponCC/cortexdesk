import { createApp } from "vue";
import { createPinia } from "pinia";
import App from "./App.vue";
import router from "./router";
import vuetify from "./plugins/vuetify";
import SearchableDataTable from "./components/SearchableDataTable.vue";
import "./styles/a11y.scss";
import "./styles/theme.scss";
import "./styles/status-badges.css";
import "./styles/gitlab-theme.scss";
import "./styles/adminrevamp-theme.scss";
import "./styles/adminrevamp-gitlab-bridge.scss";

const mountEl = document.getElementById("ticket-app-root");

if (!mountEl) {
  throw new Error("Missing mount node #ticket-app-root");
}

createApp(App)
  .use(createPinia())
  .use(router)
  .use(vuetify)
  .component("SearchableDataTable", SearchableDataTable)
  .mount(mountEl);
