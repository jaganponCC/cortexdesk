<script setup lang="ts">
import DocTypeCrud from "@/components/DocTypeCrud.vue";
</script>

<template>
  <DocTypeCrud
    doctype="HD Service Holiday List"
    title="Business holidays"
    :fields="[
      { key: 'holiday_list_name', label: 'Name', list: true },
      { key: 'from_date', label: 'From date', list: true },
      { key: 'to_date', label: 'To date', list: true },
    ]"
  />
</template>
