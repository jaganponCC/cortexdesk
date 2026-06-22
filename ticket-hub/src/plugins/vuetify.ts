import "@mdi/font/css/materialdesignicons.css";
import "vuetify/styles";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import * as directives from "vuetify/directives";

const AR_BLUE = "#1A56DB";
const AR_GREEN = "#22C55E";
const AR_GREEN_HOVER = "#16A34A";

export default createVuetify({
  components,
  directives,
  theme: {
    defaultTheme: "hubLight",
    themes: {
      hubLight: {
        dark: false,
        colors: {
          brand: AR_BLUE,
          "on-brand": "#FFFFFF",
          primary: AR_GREEN,
          "on-primary": "#FFFFFF",
          secondary: "#6B7280",
          "on-secondary": "#FFFFFF",
          accent: AR_BLUE,
          "on-accent": "#FFFFFF",
          error: "#EF4444",
          success: AR_GREEN_HOVER,
          "on-success": "#FFFFFF",
          warning: "#D97706",
          info: AR_BLUE,
          "on-info": "#FFFFFF",
          metric: AR_BLUE,
          "on-metric": "#FFFFFF",
          create: AR_BLUE,
          "on-create": "#FFFFFF",
          glLink: AR_BLUE,
          glSidebar: "#FFFFFF",
          background: "#F9FAFB",
          surface: "#FFFFFF",
          "on-surface": "#374151",
        },
      },
      hubDark: {
        dark: true,
        colors: {
          brand: "#3B82F6",
          primary: "#4ADE80",
          accent: "#60A5FA",
          background: "#111827",
          surface: "#1F2937",
          "on-surface": "#F3F4F6",
        },
      },
    },
  },
  defaults: {
    VBtn: { rounded: "md", variant: "flat" },
    VChip: { rounded: "pill", size: "small" },
    VCard: { rounded: "lg", elevation: 0, border: true },
  },
});
