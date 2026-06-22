<script setup lang="ts">
import { onMounted, ref } from "vue";
import { frappeCall } from "@/api/frappe";

interface ChartWidget {
  chart?: string;
  label?: string;
  data?: unknown;
}

const layout = ref<ChartWidget[]>([]);
const loading = ref(false);

onMounted(async () => {
  loading.value = true;
  try {
    const res = await frappeCall<{ layout?: ChartWidget[] }>(
      "helpdesk.api.agent_home.agent_home.get_dashboard"
    );
    layout.value = res.layout || [];
  } finally {
    loading.value = false;
  }
});
</script>

<template>
  <div>
    <h1 class="text-h6 font-weight-bold mb-4">Home</h1>
    <v-skeleton-loader v-if="loading" type="card" />
    <v-row v-else>
      <v-col v-for="(widget, i) in layout" :key="i" cols="12" sm="6" md="4">
        <v-card variant="outlined">
          <v-card-title class="text-subtitle-2">
            {{ widget.label || widget.chart }}
          </v-card-title>
          <v-card-text>
            <pre class="text-caption" style="white-space: pre-wrap">{{
              JSON.stringify(widget.data, null, 2)
            }}</pre>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>
  </div>
</template>
