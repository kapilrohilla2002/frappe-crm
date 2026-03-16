<template>
  <div
    class="column w-full"
    :class="
      isAttachmentGrid
        ? 'grid gap-4 sm:grid-cols-2 lg:grid-cols-3'
        : 'flex flex-col gap-4'
    "
  >
    <div
      v-if="column.label && !column.hideLabel"
      class="text-ink-gray-9 max-w-fit text-base"
      :class="{ 'col-full': isAttachmentGrid }"
    >
      {{ column.label }}
    </div>
    <template v-for="field in column.fields" :key="field.fieldname">
      <Field :field="field" :data-name="field.fieldname" :attachment-card="isAttachmentGrid" />
    </template>
  </div>
</template>
<script setup>
import Field from '@/components/FieldLayout/Field.vue'
import { computed } from 'vue'

const props = defineProps({
  column: Object,
})

const isAttachmentGrid = computed(() => {
  if (!props.column?.fields?.length) return false
  return props.column.fields.every((f) =>
    ['Attach', 'Attach Image'].includes(f.fieldtype),
  )
})
</script>
<style scoped>
.col-full {
  grid-column: 1 / -1;
}
</style>
