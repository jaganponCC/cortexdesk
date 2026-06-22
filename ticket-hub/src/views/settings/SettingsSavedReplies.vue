<script setup lang="ts">
import DocTypeCrud from "@/components/DocTypeCrud.vue";
</script>

<template>
  <DocTypeCrud
    doctype="HD Saved Reply"
    title="Broadcast"
    :fields="[
      { key: 'title', label: 'Title', list: true },
      { key: 'scope', label: 'Scope', type: 'select', options: ['Global', 'Team', 'Personal'], list: true },
      { key: 'message', label: 'Message', type: 'textarea' },
    ]"
  />
</template>
