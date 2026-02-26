<template>
  <Dialog
    v-model="show"
    :options="{ title: __('End Session') }"
    @close="cancel"
  >
    <template #body-content>
      <div class="-mt-3 mb-4 text-p-base text-ink-gray-7">
        {{ __('Are you sure you want to end your session?') }}
      </div>
    </template>
    <template #actions>
      <div class="flex justify-end gap-2">
        <Button :label="__('Cancel')" @click="cancel" />
        <Button
          variant="solid"
          :label="__('End Session')"
          @click="confirm"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { Dialog, Button } from 'frappe-ui'

const show = defineModel()

const emit = defineEmits(['confirm'])

function cancel() {
  show.value = false
}

function confirm() {
  emit('confirm')
  cancel()
}
</script>
