<template>
  <div v-if="field.visible" class="field">
    <div v-if="
      field.fieldtype != 'Check' &&
      !(attachmentCard && ['Attach', 'Attach Image'].includes(field.fieldtype))
    " class="mb-2 text-sm text-ink-gray-5">
      {{ __(field.label) }}
      <span v-if="
        field.reqd ||
        (field.mandatory_depends_on && field.mandatory_via_depends_on)
      " class="text-ink-red-2">*</span>
    </div>
    <FormControl v-if="
      field.read_only &&
      !['Int', 'Float', 'Currency', 'Percent', 'Check'].includes(
        field.fieldtype,
      )
    " type="text" :placeholder="getPlaceholder(field)" v-model="data[field.fieldname]" :disabled="true"
      :description="field.description" />
    <Grid v-else-if="field.fieldtype === 'Table'" v-model="data[field.fieldname]" v-model:parent="data"
      :doctype="field.options" :parentDoctype="doctype" :parentFieldname="field.fieldname" />
    <FormControl v-else-if="field.fieldtype === 'Select'" type="select" class="form-control"
      :class="field.prefix ? 'prefix' : ''" :options="field.options" v-model="data[field.fieldname]"
      @update:modelValue="(e) => fieldChange(e, field)" :placeholder="getPlaceholder(field)"
      :description="field.description">
      <template v-if="field.prefix" #prefix>
        <IndicatorIcon :class="field.prefix" />
      </template>
    </FormControl>
    <div v-else-if="field.fieldtype == 'Check'" class="flex items-center gap-2">
      <FormControl class="form-control" type="checkbox" v-model="data[field.fieldname]"
        @change="(e) => fieldChange(e.target.checked, field)" :disabled="Boolean(field.read_only)"
        :description="field.description" />
      <label class="text-sm text-ink-gray-5" @click="
        () => {
          if (!Boolean(field.read_only)) {
            data[field.fieldname] = !data[field.fieldname]
          }
        }
      ">
        {{ __(field.label) }}
        <span class="text-ink-red-3" v-if="field.mandatory">*</span>
      </label>
    </div>
    <div class="flex gap-1" v-else-if="['Link', 'Dynamic Link'].includes(field.fieldtype)">
      <Link class="form-control flex-1 truncate" :value="data[field.fieldname]" :doctype="field.fieldtype == 'Link' ? field.options : data[field.options]
        " :filters="field.filters" @change="(v) => fieldChange(v, field)" :placeholder="getPlaceholder(field)"
        :onCreate="field.create" />
      <Button v-if="data[field.fieldname] && field.edit" class="shrink-0" :label="__('Edit')" :iconLeft="EditIcon"
        @click="field.edit(data[field.fieldname])" />
    </div>

    <TableMultiselectInput v-else-if="field.fieldtype === 'Table MultiSelect'" v-model="data[field.fieldname]"
      :doctype="field.options" @change="(v) => fieldChange(v, field)" />

    <Link v-else-if="field.fieldtype === 'User'" class="form-control"
      :value="data[field.fieldname] && getUser(data[field.fieldname]).full_name" :doctype="field.options"
      :filters="field.filters" @change="(v) => fieldChange(v, field)" :placeholder="getPlaceholder(field)"
      :hideMe="true">
      <template #prefix>
        <UserAvatar v-if="data[field.fieldname]" class="mr-2" :user="data[field.fieldname]" size="sm" />
      </template>
      <template #item-prefix="{ option }">
        <UserAvatar class="mr-2" :user="option.value" size="sm" />
      </template>
      <template #item-label="{ option }">
        <Tooltip :text="option.value">
          <div class="cursor-pointer">
            {{ getUser(option.value).full_name }}
          </div>
        </Tooltip>
      </template>
    </Link>
    <Combobox v-else-if="field.fieldtype === 'Autocomplete'" v-model="data[field.fieldname]"
      @update:modelValue="(v) => fieldChange(v, field, data)" :options="getOptions(field.options)"
      :placeholder="getPlaceholder(field)" :disabled="Boolean(field.read_only)" />
    <TimePicker v-else-if="field.fieldtype === 'Time'" :value="data[field.fieldname]"
      :format="getFormat('', '', false, true, false)" :placeholder="getPlaceholder(field)" input-class="border-none"
      @change="(v) => fieldChange(v, field)" />
    <DateTimePicker v-else-if="field.fieldtype === 'Datetime'" :value="data[field.fieldname]"
      :format="getFormat('', '', true, true, false)" :placeholder="getPlaceholder(field)" input-class="border-none"
      @change="(v) => fieldChange(v, field)" />
    <DatePicker v-else-if="field.fieldtype === 'Date'" :value="data[field.fieldname]"
      :format="getFormat('', '', true, false, false)" :placeholder="getPlaceholder(field)" input-class="border-none"
      @change="(v) => fieldChange(v, field)" />
    <FormControl v-else-if="
      ['Small Text', 'Text', 'Long Text', 'Code'].includes(field.fieldtype)
    " type="textarea" :value="data[field.fieldname]" :placeholder="getPlaceholder(field)"
      :description="field.description" @change="fieldChange($event.target.value, field)" />
    <Password v-else-if="field.fieldtype === 'Password'" :value="data[field.fieldname]"
      :placeholder="getPlaceholder(field)" :description="field.description"
      @change="fieldChange($event.target.value, field)" />
    <FormattedInput v-else-if="field.fieldtype === 'Int'" type="text" :placeholder="getPlaceholder(field)"
      :value="data[field.fieldname] || '0'" :disabled="Boolean(field.read_only)" :description="field.description"
      @change="fieldChange($event.target.value, field)" />
    <FormattedInput v-else-if="field.fieldtype === 'Percent'" type="text"
      :value="getFormattedPercent(field.fieldname, data)" :placeholder="getPlaceholder(field)"
      :disabled="Boolean(field.read_only)" :description="field.description"
      @change="fieldChange(flt($event.target.value), field)" />
    <FormattedInput v-else-if="field.fieldtype === 'Float'" type="text"
      :value="getFormattedFloat(field.fieldname, data)" :placeholder="getPlaceholder(field)"
      :disabled="Boolean(field.read_only)" :description="field.description"
      @change="fieldChange(flt($event.target.value), field)" />
    <FormattedInput v-else-if="field.fieldtype === 'Currency'" type="text"
      :value="getFormattedCurrency(field.fieldname, data, parentDoc)" :placeholder="getPlaceholder(field)"
      :disabled="Boolean(field.read_only)" :description="field.description"
      @change="fieldChange(flt($event.target.value), field)" />
    <FileUploader v-else-if="['Attach', 'Attach Image'].includes(field.fieldtype)"
      :file-types="field.fieldtype === 'Attach Image' ? 'image/*' : undefined"
      @success="(file) => fieldChange(file.file_url, field)">
      <template #default="{ openFileSelector, uploading, progress }">

        <div
          class="attachment-field group flex flex-col gap-4 rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-sm transition hover:shadow-md"
          :class="{ 'min-h-[6rem]': attachmentCard }">

          <!-- Label -->
          <div v-if="attachmentCard" class="flex items-center justify-between">
            <span class="text-sm font-medium text-ink-gray-8">
              {{ __(field.label) }}

              <span v-if="field.reqd || (field.mandatory_depends_on && field.mandatory_via_depends_on)"
                class="text-ink-red-2">
                *
              </span>
            </span>
          </div>


          <!-- File Preview -->
          <div v-if="data[field.fieldname]"
            class="flex items-center justify-between gap-3 rounded-lg border border-outline-gray-2 bg-surface-gray-1 px-3 py-2">

            <a :href="data[field.fieldname]" target="_blank" rel="noopener noreferrer"
              class="flex items-center gap-2 text-sm text-blue-600 hover:underline truncate">
              <FileTextIcon class="h-4 w-4" />
              {{ __('View file') }}
            </a>

            <div class="flex items-center gap-2">
              <Button v-if="!field.read_only" size="sm" variant="ghost" :loading="uploading" :label="__('Change')"
                @click="openFileSelector" />

              <Button v-if="!field.read_only" size="sm" variant="ghost" theme="red" :label="__('Remove')"
                @click="fieldChange('', field)" />
            </div>
          </div>


          <!-- Empty State -->
          <div v-else class="flex items-center justify-between gap-3">

            <div class="text-sm text-ink-gray-5">
              <span v-if="field.read_only">
                {{ __('No file attached') }}
              </span>

              <span v-else>
                {{ __('Upload a file') }}
              </span>
            </div>

            <Button v-if="!field.read_only" :variant="attachmentCard ? 'solid' : 'ghost'" size="sm"
              :iconLeft="ImageUpIcon" :loading="uploading" :label="uploading
                  ? __('Uploading {0}%', [progress])
                  : field.fieldtype === 'Attach Image'
                    ? __('Upload Image')
                    : __('Upload File')
                " @click="openFileSelector" />
          </div>


          <!-- Upload Progress -->
          <div v-if="uploading" class="w-full">
            <div class="h-1 w-full overflow-hidden rounded bg-gray-200">
              <div class="h-full bg-blue-600 transition-all" :style="{ width: progress + '%' }" />
            </div>
          </div>

        </div>

      </template>
    </FileUploader>
    <FormControl v-else type="text" :placeholder="getPlaceholder(field)"
      :value="getDataValue(data[field.fieldname], field)" :disabled="Boolean(field.read_only)"
      :description="field.description" @change="fieldChange($event.target.value, field)" />
  </div>
</template>
<script setup>
import ImageUpIcon from '~icons/lucide/image-up'
import Password from '@/components/Controls/Password.vue'
import FormattedInput from '@/components/Controls/FormattedInput.vue'
import EditIcon from '@/components/Icons/EditIcon.vue'
import IndicatorIcon from '@/components/Icons/IndicatorIcon.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import TableMultiselectInput from '@/components/Controls/TableMultiselectInput.vue'
import Link from '@/components/Controls/Link.vue'
import Grid from '@/components/Controls/Grid.vue'
import { createDocument } from '@/composables/document'
import { getFormat, evaluateDependsOnValue } from '@/utils'
import { flt } from '@/utils/numberFormat.js'
import { getMeta } from '@/stores/meta'
import { usersStore } from '@/stores/users'
import { useDocument } from '@/data/document'
import {
  Combobox,
  Tooltip,
  DatePicker,
  DateTimePicker,
  TimePicker,
  FileUploader,
  Button,
} from 'frappe-ui'
import { computed, provide, inject } from 'vue'

const props = defineProps({
  field: Object,
  attachmentCard: {
    type: Boolean,
    default: false,
  },
})

const data = inject('data')
const doctype = inject('doctype')
const preview = inject('preview')
const isGridRow = inject('isGridRow')

const { getFormattedPercent, getFormattedFloat, getFormattedCurrency } =
  getMeta(doctype)

const { users, getUser } = usersStore()

let triggerOnChange
let parentDoc

if (!isGridRow) {
  const {
    triggerOnChange: trigger,
    triggerOnRowAdd,
    triggerOnRowRemove,
  } = useDocument(doctype, data.value.name)
  triggerOnChange = trigger

  provide('triggerOnChange', triggerOnChange)
  provide('triggerOnRowAdd', triggerOnRowAdd)
  provide('triggerOnRowRemove', triggerOnRowRemove)
} else {
  triggerOnChange = inject('triggerOnChange', () => { })
  parentDoc = inject('parentDoc')
}

const field = computed(() => {
  let field = props.field
  if (field.fieldtype == 'Select' && typeof field.options === 'string') {
    field.options = field.options.split('\n').map((option) => {
      return { label: option, value: option }
    })

    if (field.options[0].value !== '') {
      field.options.unshift({ label: '', value: '' })
    }
  }

  if (field.fieldtype === 'Link' && field.options === 'User') {
    field.fieldtype = 'User'
    field.link_filters = JSON.stringify({
      ...(field.link_filters ? JSON.parse(field.link_filters) : {}),
      name: ['in', users.data.crmUsers?.map((user) => user.name)],
    })
  }

  if (field.fieldtype === 'Link' && field.options !== 'User') {
    if (!field.create) {
      field.create = (value, close) => {
        const callback = (d) => {
          if (d) fieldChange(d.name, field)
        }
        createDocument(field.options, value, close, callback)
      }
    }
  }

  const read_only_via_depends_on = evaluateDependsOnValue(
    field.read_only_depends_on,
    data.value,
  )

  let _field = {
    ...field,
    filters: field.link_filters && JSON.parse(field.link_filters),
    placeholder: field.placeholder || field.label,
    display_via_depends_on: evaluateDependsOnValue(
      field.depends_on,
      data.value,
    ),
    mandatory_via_depends_on: evaluateDependsOnValue(
      field.mandatory_depends_on,
      data.value,
    ),
    read_only:
      field.read_only ||
      (field.read_only_depends_on && read_only_via_depends_on),
  }

  _field.visible = isFieldVisible(_field)
  return _field
})

function isFieldVisible(field) {
  if (preview.value) return true

  const hideEmptyReadOnly = Number(
    window.sysdefaults?.hide_empty_read_only_fields ?? 1,
  )

  const shouldShowReadOnly =
    field.read_only && (data.value[field.fieldname] || !hideEmptyReadOnly)

  return (
    (field.fieldtype == 'Check' || shouldShowReadOnly || !field.read_only) &&
    (!field.depends_on || field.display_via_depends_on) &&
    !field.hidden
  )
}

const getPlaceholder = (field) => {
  if (field.placeholder) {
    return __(field.placeholder)
  }
  if (['Select', 'Link'].includes(field.fieldtype)) {
    return __('Select {0}', [__(field.label)])
  } else {
    return __('Enter {0}', [__(field.label)])
  }
}

const getOptions = (options) => {
  if (Array.isArray(options)) {
    return options
  } else if (typeof options === 'string') {
    return options.split('\n').map((option) => {
      return { label: option, value: option }
    })
  } else {
    return []
  }
}

function fieldChange(value, df) {
  value = Array.isArray(value)
    ? value
    : typeof value === 'object' && value !== null && 'value' in value
      ? value.value
      : value

  if (isGridRow) {
    triggerOnChange(df.fieldname, value, data.value)
  } else {
    triggerOnChange(df.fieldname, value)
  }
}

function getDataValue(value, field) {
  if (field.fieldtype === 'Duration') {
    return value || 0
  }
  return value
}
</script>
<style scoped>
:deep(.form-control.prefix select) {
  padding-left: 2rem;
}
</style>
