<script setup lang="ts">
import { computed } from "vue";
import {
  displayPhone,
  findCountryByDialCode,
  flagEmoji,
  formatPhoneDigits,
  phoneCountryItems,
  phonePlaceholderForDialCode,
} from "@/utils/phoneCountries";

const countryCode = defineModel<string>("countryCode", { default: "+64" });
const extension = defineModel<string>("extension", { default: "" });
const number = defineModel<string>("number", { default: "" });

defineProps<{
  label?: string;
  disabled?: boolean;
  showPreview?: boolean;
}>();

const countryItems = phoneCountryItems();

const selectedCountry = computed(() => findCountryByDialCode(countryCode.value));

const placeholder = computed(() =>
  phonePlaceholderForDialCode(countryCode.value || "+64")
);

const formattedNumber = computed({
  get: () => number.value,
  set: (val: string) => {
    number.value = formatPhoneDigits(val);
  },
});

const preview = computed(() => {
  if (!number.value.trim() && !extension.value.trim()) return "";
  return displayPhone(countryCode.value, extension.value, number.value);
});

function countryFilter(_value: string, query: string, item: { raw?: { name?: string; value?: string; iso2?: string } }) {
  const q = query.trim().toLowerCase();
  if (!q) return true;
  const raw = item.raw || {};
  const haystack = [
    raw.name,
    raw.value,
    raw.iso2,
    raw.value?.replace("+", ""),
  ]
    .filter(Boolean)
    .join(" ")
    .toLowerCase();
  return haystack.includes(q);
}
</script>

<template>
  <div class="phone-field">
    <div v-if="label" class="text-caption text-medium-emphasis mb-1">{{ label }}</div>
    <div
      class="phone-field__shell"
      :class="{ 'phone-field__shell--disabled': disabled }"
    >
      <v-autocomplete
        v-model="countryCode"
        :items="countryItems"
        item-title="title"
        item-value="value"
        density="compact"
        variant="plain"
        hide-details
        :disabled="disabled"
        :custom-filter="countryFilter"
        class="phone-field__country"
        aria-label="Country code"
        autocomplete="tel-country-code"
        menu-icon="mdi-chevron-down"
      >
        <template #selection="{ item }">
          <span class="phone-field__flag" aria-hidden="true">{{ flagEmoji(item.raw.iso2) }}</span>
          <span class="phone-field__dial">{{ item.raw.value }}</span>
        </template>
        <template #item="{ props: itemProps, item }">
          <v-list-item
            v-bind="itemProps"
            :title="`${flagEmoji(item.raw.iso2)} ${item.raw.value}`"
            :subtitle="item.raw.name"
          />
        </template>
      </v-autocomplete>

      <div class="phone-field__divider" aria-hidden="true" />

      <v-text-field
        v-model="formattedNumber"
        label="Number"
        density="compact"
        variant="plain"
        hide-details
        class="phone-field__number"
        :disabled="disabled"
        :placeholder="placeholder"
        inputmode="tel"
        autocomplete="tel-national"
        aria-label="Phone number"
      />

      <div class="phone-field__divider phone-field__divider--ext" aria-hidden="true" />

      <v-text-field
        v-model="extension"
        label="Ext."
        density="compact"
        variant="plain"
        hide-details
        class="phone-field__ext"
        :disabled="disabled"
        placeholder="101"
        inputmode="numeric"
        aria-label="Phone extension"
      />
    </div>
    <div
      v-if="showPreview !== false && preview"
      class="phone-field__preview text-caption text-medium-emphasis mt-1"
    >
      {{ preview }}
    </div>
    <div
      v-else-if="showPreview !== false && selectedCountry"
      class="phone-field__preview text-caption text-medium-emphasis mt-1"
    >
      International format · {{ selectedCountry.name }}
    </div>
  </div>
</template>

<style scoped>
.phone-field {
  width: 100%;
}

.phone-field__shell {
  display: flex;
  align-items: stretch;
  border: 1px solid rgba(var(--v-border-color), var(--v-border-opacity));
  border-radius: 8px;
  background: rgb(var(--v-theme-surface));
  overflow: hidden;
  min-height: 40px;
}

.phone-field__shell--disabled {
  opacity: 0.62;
}

.phone-field__country {
  flex: 0 0 108px;
  max-width: 108px;
}

.phone-field__number {
  flex: 1 1 auto;
  min-width: 0;
}

.phone-field__ext {
  flex: 0 0 72px;
  max-width: 72px;
}

.phone-field__divider {
  width: 1px;
  align-self: stretch;
  background: rgba(var(--v-border-color), var(--v-border-opacity));
}

.phone-field__divider--ext {
  display: none;
}

.phone-field__flag {
  font-size: 1.1rem;
  line-height: 1;
  margin-right: 6px;
}

.phone-field__dial {
  font-size: 0.875rem;
  font-weight: 500;
  letter-spacing: 0.01em;
}

.phone-field__preview {
  padding-left: 2px;
}

@media (min-width: 600px) {
  .phone-field__ext {
    flex-basis: 84px;
    max-width: 84px;
  }

  .phone-field__divider--ext {
    display: block;
  }
}

.phone-field__shell :deep(.v-field) {
  border-radius: 0;
}

.phone-field__shell :deep(.v-field__outline) {
  display: none;
}

.phone-field__shell :deep(.v-field__input) {
  min-height: 40px;
  padding-top: 0;
  padding-bottom: 0;
}

.phone-field__country :deep(.v-field__input) {
  padding-inline: 10px 4px;
}

.phone-field__number :deep(.v-field__input) {
  padding-inline: 12px;
}

.phone-field__ext :deep(.v-field__input) {
  padding-inline: 8px;
}

.phone-field__shell :deep(.v-label) {
  font-size: 0.7rem;
}
</style>
