<template>
    <ListView :columns="columns" :rows="rows" :options="{
        getRowRoute: (row) => ({
            name: 'Lead',
            params: { leadId: row.name },
            query: { view: route.query?.view, viewType: route.params?.viewType },
        }),
        selectable: options.selectable,
        showTooltip: options.showTooltip,
        resizeColumn: options.resizeColumn,
    }" row-key="name" v-bind="$attrs" @update:selections="(selections) => emit('selectionsChanged', selections)">
        <ListHeader class="sm:mx-5 mx-3" @columnWidthUpdated="emit('columnWidthUpdated')">
            <ListHeaderItem v-for="column in columns" :key="column.key" :item="column"
                @columnWidthUpdated="emit('columnWidthUpdated', column)" />
        </ListHeader>
        <ListRows class="mx-3 sm:mx-5" :rows="rows" v-slot="{ idx, column, item, row }" doctype="CRM Lead">
            <ListRowItem :item="item" :align="column.align">
                <template #prefix>
                    <div v-if="column.key === 'lead_name' && item?.label">
                        <Avatar class="flex items-center" :image="item.image" :label="item.image_label || item.label"
                            size="sm" />
                    </div>
                </template>
                <template #default="{ label }">
                    <div v-if="column.key === 'lead_name' && item?.label" class="truncate text-base">
                        {{ item.label }}
                    </div>
                    <div v-else-if="['creation', 'follow_up_date'].includes(column.key) && item"
                        class="truncate text-base" @click="
                            (event) =>
                                emit('applyFilter', {
                                    event,
                                    idx,
                                    column,
                                    item,
                                    firstColumn: columns[0],
                                })
                        ">
                        {{ item.label || label }}
                    </div>
                    <div v-else-if="column.key === 'follow_up_status' && item" class="truncate text-base">
                        <Badge v-if="item.label" variant="subtle" :theme="item.color || 'gray'" size="md"
                            :label="__(item.label)" @click="
                                (event) =>
                                    emit('applyFilter', {
                                        event,
                                        idx,
                                        column,
                                        item,
                                        firstColumn: columns[0],
                                    })
                            " />
                        <span v-else>{{ label }}</span>
                    </div>
                    <div v-else-if="label !== undefined && label !== null" class="truncate text-base" @click="
                        (event) =>
                            emit('applyFilter', {
                                event,
                                idx,
                                column,
                                item,
                                firstColumn: columns[0],
                            })
                    ">
                        {{ label }}
                    </div>
                </template>
            </ListRowItem>
        </ListRows>
        <ListSelectBanner>
            <template #actions="{ selections, unselectAll }">
                <Dropdown :options="listBulkActionsRef.bulkActions(selections, unselectAll)">
                    <Button icon="more-horizontal" variant="ghost" />
                </Dropdown>
            </template>
        </ListSelectBanner>
    </ListView>
    <ListFooter v-if="pageLengthCount" class="border-t sm:px-5 px-3 py-2" v-model="pageLengthCount" :options="{
        rowCount: options.rowCount,
        totalCount: options.totalCount,
    }" @loadMore="emit('loadMore')" />
    <ListBulkActions ref="listBulkActionsRef" v-model="list" doctype="CRM Lead" :options="{
        hideEdit: false,
        hideAssign: false,
    }" />
</template>

<script setup>
import ListBulkActions from '@/components/ListBulkActions.vue'
import ListRows from '@/components/ListViews/ListRows.vue'
import {
    Avatar,
    ListView,
    ListHeader,
    ListHeaderItem,
    ListSelectBanner,
    ListRowItem,
    ListFooter,
    Tooltip,
    Dropdown,
    Button,
    Badge,
} from 'frappe-ui'
import { useRoute } from 'vue-router'
import { ref, watch, computed } from 'vue'

const route = useRoute()

const props = defineProps({
    rows: {
        type: Array,
        required: true,
    },
    columns: {
        type: Array,
        required: true,
    },
    options: {
        type: Object,
        default: () => ({
            selectable: true,
            showTooltip: true,
            resizeColumn: true,
            totalCount: 0,
            rowCount: 0,
        }),
    },
})

const emit = defineEmits([
    'loadMore',
    'updatePageCount',
    'columnWidthUpdated',
    'applyFilter',
    'selectionsChanged',
])

const pageLengthCount = defineModel()
const list = defineModel('list')

watch(pageLengthCount, (val, oldValue) => {
    if (val === oldValue) return
    emit('updatePageCount', val)
})

const listBulkActionsRef = ref(null)

defineExpose({
    customListActions: computed(
        () => listBulkActionsRef.value?.customListActions,
    ),
})
</script>