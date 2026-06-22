<script setup lang="ts">
import DocTypeCrud from "@/components/DocTypeCrud.vue";
</script>

<template>
  <DocTypeCrud
    doctype="HD Service Level Agreement"
    title="SLA policies"
    :fields="[
      { key: 'service_level', label: 'Service level', list: true },
      { key: 'enabled', label: 'Enabled', type: 'checkbox', list: true },
      { key: 'default_sla', label: 'Default SLA', type: 'checkbox' },
      { key: 'start_date', label: 'Start date' },
      { key: 'end_date', label: 'End date' },
    ]"
  />
</template>
